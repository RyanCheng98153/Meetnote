"""Score transcripts against a reference with a mixed error rate:
CJK characters count one token each, English words one token each (= WER on English, CER on Chinese).

uv run python compare.py REF HYP [HYP ...]
REF/HYP: .txt (timestamps/speaker labels stripped), .json from transcribe.py, YouTube .json3 captions, or an http(s) URL of an article page.
"""
import json, re, sys
from html import unescape
from pathlib import Path

import jiwer
from opencc import OpenCC

t2s = OpenCC("t2s")  # compare in one script so 繁/简 differences are not counted as errors
TOKEN = re.compile(r"[㐀-鿿]|[a-z0-9']+")


def load(src):
    if src.startswith("http"):
        import requests
        html = requests.get(src, timeout=30, headers={"User-Agent": "Mozilla/5.0"}).text
        body = html.split('class="entry-content', 1)[-1]
        text = " ".join(unescape(re.sub(r"<[^>]+>", " ", p)) for p in re.findall(r"<p[^>]*>(.*?)</p>", body, re.S))
        return re.sub(r"\b[A-Z][A-Z .'-]+:", " ", text)  # drop "SPEAKER NAME:" labels
    p = Path(src)
    if p.suffix == ".json3":
        ev = json.loads(p.read_text(encoding="utf-8"))["events"]
        return " ".join(s.get("utf8", "") for e in ev for s in e.get("segs", []))
    if p.suffix == ".json":
        return " ".join(s["text"] for s in json.loads(p.read_text(encoding="utf-8"))["segments"])
    return re.sub(r"^\[\d+:\d+\][^:]*:\s?|^\[\d+:\d+\]\s?", "", p.read_text(encoding="utf-8"), flags=re.M)


def tokens(text):
    return " ".join(TOKEN.findall(t2s.convert(text).lower().replace("’", "'")))


def main():
    ref = tokens(load(sys.argv[1]))
    print(f"reference tokens: {len(ref.split())}")
    print(f"{'hypothesis':50} {'tokens':>7} {'MER':>7} {'sub':>6} {'del':>6} {'ins':>6}")
    for h in sys.argv[2:]:
        hyp = tokens(load(h))
        o = jiwer.process_words(ref, hyp)
        print(f"{Path(h).name:50} {len(hyp.split()):7} {o.wer:7.2%} {o.substitutions:6} {o.deletions:6} {o.insertions:6}")


if __name__ == "__main__":
    assert tokens("Hello 你好, it's 這個 AI") == "hello 你 好 it's 这 个 ai"
    main()
