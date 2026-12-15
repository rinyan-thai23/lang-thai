#!/usr/bin/env python3
"""本番用：1ページ分の音声を作って docs/003-thai-letters/audio/NN/ に置く（AIチェックなし）。

python3 003-thai-letters/tools/gen_audio.py 2      # น
- 1項目=1回の TTS 呼び出し。できたファイルはスキップ（止まっても再開できる）
- 前後の利用額の差をコストとして cost_log.jsonl に記録
- 終わったら build.py を回すとページに反映（タップ再生・合体アニメ）
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_audio as t  # noqa: E402  項目リスト・API呼び出しを共用

INSTR = "タイ語教材。書いてある通りに1回だけ、標準の声調で、はっきり読む。"


def main():
    no = int(sys.argv[1])
    out = t.HERE.parent / "docs" / "003-thai-letters" / "audio" / f"{no:02d}"
    out.mkdir(parents=True, exist_ok=True)
    its = t.items(no)
    c0, t0 = t.credits(), time.time()
    m, made = {}, 0
    for k, (lv, th, rd) in enumerate(its):
        f = out / f"{k:03d}.mp3"
        if not f.exists():
            wav = t.post(f"{t.API}/audio/speech", {"model": t.TTS, "input": th, "voice": t.VOICE,
                                                 "response_format": "wav", "instructions": INSTR}, binary=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "wav", "-i", "pipe:0", "-q:a", "5", str(f)],
                           input=wav, check=True)
            made += 1
        m[th] = f.name
        print(k, th, flush=True)
    (out / "map.json").write_text(json.dumps(m, ensure_ascii=False, indent=0), encoding="utf-8")
    time.sleep(5)  # 利用額の反映待ち
    cost = t.credits() - c0
    rec = {"page": no, "items": len(its), "made": made, "cost": round(cost, 5), "sec": round(time.time() - t0)}
    with open(t.HERE / "output" / "cost_log.jsonl", "a", encoding="utf-8") as fp:
        fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec)


if __name__ == "__main__":
    main()
