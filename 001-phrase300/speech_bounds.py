#!/usr/bin/env python3
"""各フレーズ音声（ja/th）の「声が出ている区間」を調べて台帳（phrase300.json）に書き込む。

TTSの音声は前後に少し無音が入るので、動画モードで文字を声に合わせるために使う。
    phrases[].audio.ja / th の speech = [声の始まり秒, 声の終わり秒]、duration = 全体秒
"""
import re
import subprocess
from pathlib import Path

import db

ROOT = Path(__file__).resolve().parent


def bounds(mp3: Path) -> list[float]:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp3), "-af",
                        "silencedetect=noise=-38dB:d=0.08", "-f", "null", "-"],
                       capture_output=True, text=True)
    err = p.stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    total = int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    lead = ends[0] if starts and starts[0] < 0.02 and ends else 0.0
    tail = total
    if len(starts) > len(ends):           # 最後が無音のまま終わる
        tail = starts[-1]
    elif starts and ends and ends[-1] >= total - 0.02:
        tail = starts[-1]
    return [round(lead, 3), round(max(tail, lead + 0.1), 3), round(total, 3)]


def main() -> None:
    book = db.load()
    cnt = 0
    for p in book["phrases"]:
        for clip in p["audio"].values():
            mp3 = ROOT / clip["file"]
            if mp3.exists():
                s, e, total = bounds(mp3)
                clip["speech"], clip["duration"] = [s, e], total
                cnt += 1
    db.save(book)
    print(f"{cnt}件 → {db.PATH}")


if __name__ == "__main__":
    main()
