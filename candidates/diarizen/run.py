"""DiariZen (BUT-FIT/diarizen-wavlm-large-s80-md-v2, CC BY-NC 4.0). Usage: run.py AUDIO.wav OUT.json"""
import json, sys, time

import torch
from diarizen.pipelines.inference import DiariZenPipeline
from pyannote.audio.core.task import Problem, Resolution, Specifications

# checkpoints pickle these; torch>=2.6 loads weights_only by default
torch.serialization.add_safe_globals([torch.torch_version.TorchVersion, Problem, Resolution, Specifications])

audio, out = sys.argv[1:3]
t0 = time.time()
pipe = DiariZenPipeline.from_pretrained("BUT-FIT/diarizen-wavlm-large-s80-md-v2")
pipe.segmentation_batch_size = pipe.embedding_batch_size = 8  # default 32 peaks ~11.8 GB, over the 8 GB card
ann = pipe(audio)
turns = [(t.start, t.end, f"SPEAKER_{spk}") for t, _, spk in ann.itertracks(yield_label=True)]
meta = {"model": "DiariZen wavlm-large-s80-md-v2", "speakers": len({s for *_, s in turns}),
        "total_sec": time.time() - t0, "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9}
json.dump({"meta": meta, "turns": turns}, open(out, "w", encoding="utf-8"), indent=1)
print(json.dumps(meta))
