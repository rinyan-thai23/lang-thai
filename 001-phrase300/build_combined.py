#!/usr/bin/env python3
"""フレーズごとに「効果音 + 日本語1回 + タイ語5回」を1本のmp3に結合する。

タイ語の順番: ノーマル1回 → 1.5倍速2回 → 1.7倍速2回（音程は変えず速さだけ変える）
使い方:
    python3 001-phrase300/build_combined.py --start 1 --end 3   # 001〜003を1ファイルに
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "output" / "audio"
OUT = ROOT / "output" / "combined"
SR = 44100

# 間（秒）
GAP_AFTER_SE = 0.6
GAP_AFTER_JA = 1.0
GAP_BETWEEN_TH = 0.8
GAP_BETWEEN_PHRASES = 1.5

# タイ語の再生パターン（倍速）
TH_SPEEDS = [1.0, 1.5, 1.5, 1.7, 1.7]


def ff(*args: str) -> None:
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode(errors="replace"))


def to_wav(src: Path, dst: Path, speed: float = 1.0) -> None:
    af = [f"atempo={speed}"] if speed != 1.0 else []
    af.append("aresample=%d" % SR)
    ff("-i", str(src), "-ac", "1", "-ar", str(SR), "-af", ",".join(af), str(dst))


def make_chime(dst: Path) -> None:
    """やさしい2音のチャイム（ド→ソ）。"""
    expr = ("sin(2*PI*784*t)*exp(-6*t)*0.5+sin(2*PI*1568*t)*exp(-9*t)*0.15")
    ff("-f", "lavfi", "-i", f"aevalsrc={expr}:s={SR}:d=0.7", "-ac", "1", str(dst))


def make_silence(dst: Path, sec: float) -> None:
    ff("-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono", "-t", str(sec), str(dst))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=3)
    ap.add_argument("--name", default=None, help="出力ファイル名（拡張子なし）")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    name = args.name or f"combined_{args.start:03d}-{args.end:03d}"

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        chime = td / "chime.wav"
        make_chime(chime)
        sil = {}
        for key, sec in [("se", GAP_AFTER_SE), ("ja", GAP_AFTER_JA),
                         ("th", GAP_BETWEEN_TH), ("ph", GAP_BETWEEN_PHRASES)]:
            sil[key] = td / f"sil_{key}.wav"
            make_silence(sil[key], sec)

        parts: list[Path] = []
        for n in range(args.start, args.end + 1):
            num = f"{n:03d}"
            ja, th = AUDIO / f"{num}_ja.mp3", AUDIO / f"{num}_th.mp3"
            ja_w = td / f"{num}_ja.wav"
            to_wav(ja, ja_w)
            parts += [chime, sil["se"], ja_w, sil["ja"]]
            for i, sp in enumerate(TH_SPEEDS):
                w = td / f"{num}_th_{i}.wav"
                to_wav(th, w, sp)
                parts.append(w)
                if i < len(TH_SPEEDS) - 1:
                    parts.append(sil["th"])
            parts.append(sil["ph"])

        lst = td / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        dest = OUT / f"{name}.mp3"
        ff("-f", "concat", "-safe", "0", "-i", str(lst),
           "-codec:a", "libmp3lame", "-q:a", "4", str(dest))

    dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dest)],
        capture_output=True, text=True).stdout.strip()
    print(f"{dest}  {float(dur):.1f}秒  {dest.stat().st_size/1024:.0f}KB")


if __name__ == "__main__":
    main()
