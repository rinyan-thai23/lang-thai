#!/usr/bin/env python3
"""コラム用：単語 TOP30 のうち音声がない語だけ TTS して docs/003-thai-letters/audio/col02/ に置く。

python3 003-thai-letters/tools/gen_words.py
- 既存ページ(01〜44)の map.json にある語はスキップ。1語=1回の TTS 呼び出し（チェックなし）
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_audio as t  # noqa: E402
from gen_audio import INSTR  # noqa: E402

ROOT = HERE.parent
AUD = ROOT.parent / "docs" / "003-thai-letters" / "audio"


def main(n=30):
    have = set()
    for p in AUD.glob("[0-9][0-9]/map.json"):
        have |= set(json.loads(p.read_text(encoding="utf-8")))
    tw = json.loads((ROOT / "data" / "coverage.json").read_text(encoding="utf-8"))["top_word"][:n]
    out = AUD / "col02"
    out.mkdir(parents=True, exist_ok=True)
    mp = out / "map.json"
    m = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    c0, t0, made = t.credits(), time.time(), 0
    for w, _, _ in tw:
        if w in have:
            continue
        f = out / f"{len(m):03d}.mp3" if w not in m else out / m[w]
        if not f.exists():
            wav = t.post(f"{t.API}/audio/speech", {"model": t.TTS, "input": w, "voice": t.VOICE,
                                                 "response_format": "wav", "instructions": INSTR}, binary=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "wav", "-i", "pipe:0", "-q:a", "5", str(f)],
                           input=wav, check=True)
            made += 1
        m[w] = f.name
        print(w, f.name, flush=True)
    mp.write_text(json.dumps(m, ensure_ascii=False, indent=0), encoding="utf-8")
    time.sleep(8)
    rec = {"page": "col02", "items": len(m), "made": made, "cost": round(t.credits() - c0, 5),
           "sec": round(time.time() - t0)}
    with open(ROOT / "output" / "cost_log.jsonl", "a", encoding="utf-8") as fp:
        fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec)


if __name__ == "__main__":
    main()
