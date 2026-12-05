"""pyannote speaker-diarization-community-1 (pyannote.audio 4.x). Usage: run.py AUDIO.wav OUT.json [NUM_SPEAKERS]"""
import json, sys, time

import soundfile as sf
import torch
from pyannote.audio import Pipeline

audio, out = sys.argv[1:3]
n = int(sys.argv[3]) if len(sys.argv) > 3 else None
t0 = time.time()
pipe = Pipeline.from_pretrained("pyannote/speaker-diarization-community-1", token=True).to(torch.device("cuda"))
wav, sr = sf.read(audio, dtype="float32")
res = pipe({"waveform": torch.from_numpy(wav)[None], "sample_rate": sr}, num_speakers=n)
ann = getattr(res, "speaker_diarization", res)  # 4.x returns DiarizeOutput
turns = [(t.start, t.end, spk) for t, _, spk in ann.itertracks(yield_label=True)]
meta = {"model": "pyannote/speaker-diarization-community-1", "speakers": len({s for *_, s in turns}),
        "total_sec": time.time() - t0, "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9}
json.dump({"meta": meta, "turns": turns}, open(out, "w", encoding="utf-8"), indent=1)
print(json.dumps(meta))
