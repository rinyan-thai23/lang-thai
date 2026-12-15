#!/usr/bin/env python3
"""コラム用：単語 TOP30 のうち音声がない語だけ TTS して docs/003-thai-letters/audio/col02/ に置く。

python3 003-thai-letters/tools/gen_words.py                # col02（TOP30）
python3 003-thai-letters/tools/gen_words.py col03 語 語 …  # ほかのコラム（build.py が「音声なし:」で教えてくれる語）
- どこかの map.json にもうある語はスキップ。1語=1回の TTS 呼び出し（チェックなし）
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
    folder = sys.argv[1] if len(sys.argv) > 1 else "col02"
    have = set()
    for p in AUD.glob("*/map.json"):
        if p.parent.name != folder:
            have |= set(json.loads(p.read_text(encoding="utf-8")))
    if len(sys.argv) > 2:
        tw = [(w, 0, 0) for w in sys.argv[2:]]
    else:
        tw = json.loads((ROOT / "data" / "coverage.json").read_text(encoding="utf-8"))["top_word"][:n]
    out = AUD / folder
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
    time.sleep(30)
    rec = {"page": folder, "items": len(m), "made": made, "cost": round(t.credits() - c0, 5),
           "sec": round(time.time() - t0)}
    with open(ROOT / "output" / "cost_log.jsonl", "a", encoding="utf-8") as fp:
        fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec)


if __name__ == "__main__":
    main()
