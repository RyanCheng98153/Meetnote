"""Offline meeting transcription: faster-whisper ASR + optional pyannote speaker diarization.

uv run python transcribe.py data/x.m4a --model large-v3 --out out/x.large-v3 [--diarize] [--num-speakers N]
"""
import argparse, gc, json, time
from pathlib import Path

import torch  # imported first so ctranslate2 finds torch's bundled cuBLAS/cuDNN DLLs on Windows
from faster_whisper import WhisperModel, decode_audio

SR = 16000


def transcribe(audio, model, language, compute_type, prompt, words=False):
    m = WhisperModel(model, device="cuda", compute_type=compute_type)
    segs, info = m.transcribe(audio, language=language, vad_filter=True, beam_size=5,
                              initial_prompt=prompt, condition_on_previous_text=False, word_timestamps=words)
    out = []
    for s in segs:
        d = {"start": s.start, "end": s.end, "text": s.text.strip()}
        if words and s.words:
            d["words"] = [{"start": w.start, "end": w.end, "word": w.word} for w in s.words]
        out.append(d)
    del m; gc.collect(); torch.cuda.empty_cache()  # free VRAM before diarization (8GB card)
    return out, info.language


def diarize(audio, num_speakers):
    from pyannote.audio import Pipeline
    from pyannote.audio.core.task import Problem, Resolution, Specifications
    # pyannote 3.x checkpoints pickle these; torch>=2.6 loads weights_only by default
    torch.serialization.add_safe_globals([torch.torch_version.TorchVersion, Problem, Resolution, Specifications])
    pipe = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=True)
    if pipe is None:
        raise SystemExit("pyannote model not available: accept the terms on HuggingFace and run `uv run huggingface-cli login`")
    pipe.to(torch.device("cuda"))
    ann = pipe({"waveform": torch.from_numpy(audio)[None], "sample_rate": SR}, num_speakers=num_speakers)
    return [(t.start, t.end, spk) for t, _, spk in ann.itertracks(yield_label=True)]


def _speaker(start, end, turns):
    """Speaker with the most overlap in [start, end]; if none overlaps, the nearest turn's speaker."""
    best = {}
    for a, b, spk in turns:
        ov = min(b, end) - max(a, start)
        if ov > 0:
            best[spk] = best.get(spk, 0) + ov
    if best:
        return max(best, key=best.get)
    if not turns:
        return "UNKNOWN"
    mid = (start + end) / 2
    return min(turns, key=lambda t: max(t[0] - mid, mid - t[1]))[2]


MIN_RUN_SEC = 0.5  # a speaker run shorter than this inside a segment is treated as diarization jitter


def assign(segments, turns):
    """Label segments with speakers and return a new list.

    Segments with word timestamps ("words") are split where the speaker changes: each word gets the speaker
    it overlaps most, then runs shorter than MIN_RUN_SEC are merged into the neighbouring run.
    Segments without words keep one speaker (max overlap), as before.
    """
    out = []
    for s in segments:
        words = s.get("words")
        if not words:
            out.append({**s, "speaker": _speaker(s["start"], s["end"], turns)})
            continue
        runs = []  # [speaker, [words]]
        for w in words:
            spk = _speaker(w["start"], w["end"], turns)
            if runs and runs[-1][0] == spk:
                runs[-1][1].append(w)
            else:
                runs.append([spk, [w]])
        # absorb short runs into the longer neighbour, shortest first, until all runs are long enough
        dur = lambda r: r[1][-1]["end"] - r[1][0]["start"]
        while len(runs) > 1:
            i = min(range(len(runs)), key=lambda k: dur(runs[k]))
            if dur(runs[i]) >= MIN_RUN_SEC:
                break
            nb = [j for j in (i - 1, i + 1) if 0 <= j < len(runs)]
            j = max(nb, key=lambda k: dur(runs[k]))
            if j < i:
                runs[j][1].extend(runs[i][1])
            else:
                runs[j][1][:0] = runs[i][1]
            del runs[i]
            k = 0  # re-join neighbours that now share a speaker
            while k < len(runs) - 1:
                if runs[k][0] == runs[k + 1][0]:
                    runs[k][1].extend(runs.pop(k + 1)[1])
                else:
                    k += 1
        for spk, ws in runs:
            out.append({"start": ws[0]["start"], "end": ws[-1]["end"],
                        "text": "".join(w["word"] for w in ws).strip(), "speaker": spk, "words": ws})
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("audio")
    p.add_argument("--model", default="large-v3", help="faster-whisper name or local CTranslate2 dir")
    p.add_argument("--out", required=True, help="output path without extension")
    p.add_argument("--language", default=None, help="e.g. zh / en; default auto-detect")
    p.add_argument("--compute-type", default="int8_float16")
    p.add_argument("--prompt", default=None, help="initial prompt, e.g. 繁體中文 to bias the script")
    p.add_argument("--diarize", action="store_true")
    p.add_argument("--num-speakers", type=int, default=None)
    a = p.parse_args()

    audio = decode_audio(a.audio, sampling_rate=SR)  # PyAV, no ffmpeg binary needed
    t0 = time.time()
    segs, lang = transcribe(audio, a.model, a.language, a.compute_type, a.prompt, words=a.diarize)
    t_asr = time.time() - t0
    turns = []
    if a.diarize:
        turns = diarize(audio, a.num_speakers)
        segs = assign(segs, turns)
    t_all = time.time() - t0

    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    meta = {"model": a.model, "language": lang, "audio_sec": len(audio) / SR, "asr_sec": t_asr, "total_sec": t_all}
    out.parent.joinpath(out.name + ".json").write_text(json.dumps({"meta": meta, "segments": segs, "turns": turns}, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(out.parent.joinpath(out.name + ".txt"), "w", encoding="utf-8") as f:
        for s in segs:
            m, sec = divmod(int(s["start"]), 60)
            f.write(f"[{m:02d}:{sec:02d}] {s.get('speaker', '')}: {s['text']}\n" if a.diarize else f"[{m:02d}:{sec:02d}] {s['text']}\n")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
