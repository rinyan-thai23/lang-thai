#!/usr/bin/env python3
"""各フレーズ音声（ja/th）の「声が出ている区間」を調べて output/speech_bounds.json に保存。

TTSの音声は前後に少し無音が入るので、動画モードで文字を声に合わせるために使う。
    {"001_th": [声の始まり秒, 声の終わり秒, 全体秒], ...}
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "output" / "audio"
OUT = ROOT / "output" / "speech_bounds.json"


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
    res = {}
    for mp3 in sorted(AUDIO.glob("[0-9][0-9][0-9]_*.mp3")):
        res[mp3.stem] = bounds(mp3)
    OUT.write_text(json.dumps(res), encoding="utf-8")
    print(f"{len(res)}件 → {OUT}")


if __name__ == "__main__":
    main()
