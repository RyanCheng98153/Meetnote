"""Merge any ASR output with any diarization output (both JSON, produced by transcribe.py or candidates/*/run.py).

uv run python combine.py ASR.json DIAR.json OUT.txt
ASR.json needs "segments": [{start, end, text, words?}] (with "words", a segment is split where the speaker changes); DIAR.json needs "turns": [[start, end, speaker]].
"""
import json, sys
from pathlib import Path

from transcribe import assign

asr, diar, out = sys.argv[1:4]
segs = json.loads(Path(asr).read_text(encoding="utf-8"))["segments"]
turns = json.loads(Path(diar).read_text(encoding="utf-8"))["turns"]
segs = assign(segs, turns)
with open(out, "w", encoding="utf-8") as f:
    for s in segs:
        m, sec = divmod(int(s["start"]), 60)
        f.write(f"[{m:02d}:{sec:02d}] {s['speaker']}: {s['text']}\n")
spk = {s["speaker"] for s in segs}
print(f"{out}: {len(segs)} segments, {len(spk)} speakers")
