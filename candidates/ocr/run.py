"""OCR burned-in subtitles into a reference transcript. Usage: run.py VIDEO.mp4 OUT.json [STEP_SEC]

The video has bilingual subtitles: an English line means English was spoken (the Chinese line is a translation),
so we keep the English line; with no English line we keep the Chinese line.
"""
import json, re, sys

import av
import numpy as np
from rapidocr_onnxruntime import RapidOCR

video, out = sys.argv[1:3]
step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
ocr = RapidOCR()
CJK = re.compile(r"[㐀-鿿]")


def pick(lines):
    en = [t for t in lines if not CJK.search(t) and len(re.findall(r"[A-Za-z]+", t)) >= 1]
    zh = [t for t in lines if CJK.search(t)]
    return " ".join(en) if en else "".join(zh)


def dedupe(segs):
    """Merge neighbours that are OCR variants of one subtitle (e.g. 真正的！學術 vs 真正的「學術」)."""
    # exact match after stripping punctuation only: fuzzy matching merged real lines like "...that I/you don't know"
    norm = lambda t: re.sub(r"[^\w]", "", t.lower())
    out = []
    for s in segs:
        if out and norm(out[-1]["text"]) == norm(s["text"]):
            out[-1]["end"] = s["end"]
        else:
            out.append(s)
    return out


assert [s["text"] for s in dedupe([{"start": 0, "end": 1, "text": "看看谁才是真正的！学术抽象王"},
                                   {"start": 1, "end": 2, "text": "看看谁才是真正的「学术抽象王」"},
                                   {"start": 2, "end": 3, "text": "Tell me something that I don't know"},
                                   {"start": 3, "end": 4, "text": "Tell me something that you don't know"}])] == [
    "看看谁才是真正的！学术抽象王", "Tell me something that I don't know", "Tell me something that you don't know"]
assert pick(["说一件你不知道的事", "Tell me something"]) == "Tell me something"
assert pick(["今天我们准备随机摇几个教授"]) == "今天我们准备随机摇几个教授"

segs, nxt = [], 0.0
with av.open(video) as c:
    for f in c.decode(video=0):
        if f.time < nxt:
            continue
        nxt = f.time + step
        img = f.to_ndarray(format="rgb24")
        h = img.shape[0]
        crop = img[int(h * 0.78):, :]  # subtitles sit in the bottom ~22%; HUD at top-left is excluded
        res, _ = ocr(crop)
        # keep confident, roughly centred text lines, top to bottom
        lines = [t for box, t, s in sorted(res or [], key=lambda r: r[0][0][1])
                 if s > 0.8 and abs((box[0][0] + box[1][0]) / 2 - img.shape[1] / 2) < img.shape[1] * 0.25]
        text = pick(lines)
        if segs and text == segs[-1]["text"]:
            segs[-1]["end"] = f.time + step
        elif text:
            segs.append({"start": f.time, "end": f.time + step, "text": text})
segs = dedupe(segs)
json.dump({"meta": {"source": "OCR burned-in subtitles", "step_sec": step}, "segments": segs},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(segs)} subtitle lines")
