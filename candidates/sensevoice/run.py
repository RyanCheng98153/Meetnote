"""SenseVoice-Small with fsmn-vad segments. Usage: run.py AUDIO.wav OUT.json [zh|en|auto]"""
import json, sys, time

import soundfile as sf
import torch
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

audio, out = sys.argv[1:3]
lang = sys.argv[3] if len(sys.argv) > 3 else "auto"
t0 = time.time()
wav, sr = sf.read(audio, dtype="float32")
vad = AutoModel(model="fsmn-vad", vad_kwargs={"max_single_segment_time": 30000}, device="cuda:0", disable_update=True)
spans = vad.generate(input=audio)[0]["value"]  # [[start_ms, end_ms], ...]
asr = AutoModel(model="FunAudioLLM/SenseVoiceSmall", hub="hf", device="cuda:0", disable_update=True)
clips = [wav[int(a * sr / 1000):int(b * sr / 1000)] for a, b in spans]
res = asr.generate(input=clips, cache={}, language=lang, use_itn=True, batch_size=16)
segs = [{"start": a / 1000, "end": b / 1000, "text": rich_transcription_postprocess(r["text"])} for (a, b), r in zip(spans, res)]
meta = {"model": "SenseVoiceSmall", "total_sec": time.time() - t0, "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9}
json.dump({"meta": meta, "segments": segs}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(meta))
