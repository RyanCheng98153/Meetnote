"""Qwen3-ASR-1.7B + Qwen3-ForcedAligner (for timestamps). Usage: run.py AUDIO.wav OUT.json [Chinese|English]"""
import json, sys, time

import torch
from qwen_asr import Qwen3ASRModel

audio, out = sys.argv[1:3]
lang = sys.argv[3] if len(sys.argv) > 3 else None
t0 = time.time()
model = Qwen3ASRModel.from_pretrained(
    "Qwen/Qwen3-ASR-1.7B", dtype=torch.bfloat16, device_map="cuda:0",
    # batch 4 peaked at 9 GB (spills past the 8 GB card); 512 default tokens truncates fast English in 180 s chunks
    max_inference_batch_size=1, max_new_tokens=1024,
    forced_aligner="Qwen/Qwen3-ForcedAligner-0.6B",
    forced_aligner_kwargs=dict(dtype=torch.bfloat16, device_map="cuda:0"),
)
r = model.transcribe(audio=audio, language=lang, return_time_stamps=True)[0]
items = r.time_stamps.items if hasattr(r.time_stamps, "items") and not callable(r.time_stamps.items) else r.time_stamps

# group aligned tokens into segments: new segment on a >0.8 s pause or after 15 s
segs, cur = [], None
for it in items:
    if cur and (it.start_time - cur["end"] > 0.8 or it.end_time - cur["start"] > 15):
        segs.append(cur); cur = None
    if cur is None:
        cur = {"start": it.start_time, "end": it.end_time, "text": it.text}
    else:
        sep = " " if it.text[:1].isascii() and cur["text"][-1:].isascii() else ""
        cur["end"] = it.end_time; cur["text"] += sep + it.text
if cur:
    segs.append(cur)
meta = {"model": "Qwen3-ASR-1.7B", "language": r.language, "total_sec": time.time() - t0,
        "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9}
json.dump({"meta": meta, "text": r.text, "segments": segs}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(meta))
