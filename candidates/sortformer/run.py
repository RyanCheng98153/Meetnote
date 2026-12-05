"""NVIDIA streaming Sortformer 4spk v2.1 (max 4 speakers). Usage: run.py AUDIO.wav OUT.json"""
import json, sys, time

import torch
from nemo.collections.asr.models import SortformerEncLabelModel

audio, out = sys.argv[1:3]
t0 = time.time()
m = SortformerEncLabelModel.from_pretrained("nvidia/diar_streaming_sortformer_4spk-v2.1").eval().to("cuda")
# model-card "high latency" offline-ish setting
m.sortformer_modules.chunk_len = 340; m.sortformer_modules.chunk_right_context = 40
m.sortformer_modules.fifo_len = 40; m.sortformer_modules.spkcache_update_period = 300
segs = m.diarize(audio=[audio], batch_size=1)[0]  # ["start end speaker_N", ...]
turns = [(float(a), float(b), s) for a, b, s in (x.split() for x in segs)]
meta = {"model": "diar_streaming_sortformer_4spk-v2.1", "speakers": len({s for *_, s in turns}),
        "total_sec": time.time() - t0, "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9}
json.dump({"meta": meta, "turns": turns}, open(out, "w", encoding="utf-8"), indent=1)
print(json.dumps(meta))
