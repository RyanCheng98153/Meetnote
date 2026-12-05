"""FireRedASR2-AED system (FireRedVAD + LID + AED + Punc). Run from this folder. Usage: run.py AUDIO.wav OUT.json"""
import json, sys, time

import torch
from fireredasr2s import FireRedAsr2System, FireRedAsr2SystemConfig

audio, out = sys.argv[1:3]
t0 = time.time()
cfg = FireRedAsr2SystemConfig()
cfg.vad_config.use_gpu = True
cfg.asr_config.use_half = True  # fp32 peaked at 9.2 GB and spilled past the 8 GB card (52 min for 9 min audio)
system = FireRedAsr2System(cfg)
r = system.process(audio)
segs = [{"start": s["start_ms"] / 1000, "end": s["end_ms"] / 1000, "text": s["text"]} for s in r["sentences"]]
meta = {"model": "FireRedASR2-AED", "total_sec": time.time() - t0, "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9}
json.dump({"meta": meta, "text": r["text"], "segments": segs}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(meta))
