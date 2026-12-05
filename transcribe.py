"""Offline meeting transcription: faster-whisper ASR + optional pyannote speaker diarization.

uv run python transcribe.py data/x.m4a --model large-v3 --out out/x.large-v3 [--diarize] [--num-speakers N]
"""
import argparse, gc, json, time
from pathlib import Path

import torch  # imported first so ctranslate2 finds torch's bundled cuBLAS/cuDNN DLLs on Windows
from faster_whisper import WhisperModel, decode_audio

SR = 16000


def transcribe(audio, model, language, compute_type, prompt):
    m = WhisperModel(model, device="cuda", compute_type=compute_type)
    segs, info = m.transcribe(audio, language=language, vad_filter=True, beam_size=5,
                              initial_prompt=prompt, condition_on_previous_text=False)
    out = [{"start": s.start, "end": s.end, "text": s.text.strip()} for s in segs]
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


def assign(segments, turns):
    # shortcut: one speaker per ASR segment (max overlap); a segment spanning a speaker change keeps one label
    for s in segments:
        best = {}
        for a, b, spk in turns:
            ov = min(b, s["end"]) - max(a, s["start"])
            if ov > 0:
                best[spk] = best.get(spk, 0) + ov
        s["speaker"] = max(best, key=best.get) if best else "UNKNOWN"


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
    segs, lang = transcribe(audio, a.model, a.language, a.compute_type, a.prompt)
    t_asr = time.time() - t0
    turns = []
    if a.diarize:
        turns = diarize(audio, a.num_speakers)
        assign(segs, turns)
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
