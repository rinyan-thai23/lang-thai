#!/usr/bin/env python3
"""全フレーズを1本のmp3につなぐ。

1フレーズ: 効果音 → 日本語1回 → タイ語（ノーマル1回 + 1.5倍速4回）
100フレーズごとの先頭に「初級/中級/上級 100フレーズ」の案内音声（1.5倍速）を入れる。
倍速は音程を変えず速さだけ変える。

使い方:
    python3 001-phrase300/build_combined.py --start 1 --end 3      # テスト
    python3 001-phrase300/build_combined.py --start 1 --end 100 --name lv1   # レベル別（台帳の timeline も更新）
    python3 001-phrase300/build_combined.py --start 1 --end 100 --name th_lv1 --edition th
        # タイ人向け（日本語を学ぶ人）: チャイム → タイ語1回 → 日本語×5。台帳の levels[].th_edition を更新

音声ファイルの場所は台帳（phrase300.json）の audio.file から取る。
--name lv1〜3 の時は、区間の秒（タイムライン）を台帳の levels[].timeline に書き込む。
それ以外（テスト）は output/combined/<name>.json に書くだけ。
"""
import argparse
import json
import wave
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import generate_audio as ga  # noqa: E402  (案内音声のTTSに再利用)
import db  # noqa: E402

AUDIO = ROOT / "output" / "audio"
OUT = ROOT / "output" / "combined"
SR = 44100

# 間（秒）
GAP_AFTER_SE = 0.6
GAP_AFTER_JA = 1.0
GAP_BETWEEN_TH = 0.8
GAP_BETWEEN_PHRASES = 1.5
GAP_AFTER_ANNOUNCE = 1.2

# タイ語の再生パターン（倍速）
TH_SPEEDS = [1.0, 1.5, 1.5, 1.5, 1.5]
# タイ人向け（--edition th）: タイ語1回 → 日本語（ふつう2回 + 1.25倍3回）
JA_SPEEDS_FOR_TH = [1.0, 1.0, 1.25, 1.25, 1.25]
ANNOUNCE_SPEED = 1.5

# 案内音声（そのレベルの先頭フレーズ番号 → ファイル名, 読み上げ文）
ANNOUNCE = {
    1: ("announce_beginner", "初級100フレーズ"),
    101: ("announce_intermediate", "中級100フレーズ"),
    201: ("announce_advanced", "上級100フレーズ"),
}


def wav_sec(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def ff(*args: str) -> None:
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode(errors="replace"))


def to_wav(src: Path, dst: Path, speed: float = 1.0) -> None:
    af = [f"atempo={speed}"] if speed != 1.0 else []
    af.append("aresample=%d" % SR)
    ff("-i", str(src), "-ac", "1", "-ar", str(SR), "-af", ",".join(af), str(dst))


def make_chime(dst: Path) -> None:
    """やさしい2音のチャイム。"""
    expr = "sin(2*PI*784*t)*exp(-6*t)*0.5+sin(2*PI*1568*t)*exp(-9*t)*0.15"
    ff("-f", "lavfi", "-i", f"aevalsrc={expr}:s={SR}:d=0.7", "-ac", "1", str(dst))


def make_silence(dst: Path, sec: float) -> None:
    ff("-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono", "-t", str(sec), str(dst))


def ensure_announce(name: str, text: str) -> Path:
    """案内音声（日本語）を生成。あれば再利用。"""
    path = AUDIO / f"{name}.mp3"
    ga.make(path, text, ga.INSTR_JA)
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=300)
    ap.add_argument("--name", default=None, help="出力ファイル名（拡張子なし）")
    ap.add_argument("--edition", choices=["ja", "th"], default="ja",
                    help="ja=日本人向け（日本語→タイ語×5）/ th=タイ人向け（タイ語→日本語×5）")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    book = db.load()
    clips = {p["id"]: p["audio"] for p in book["phrases"]}
    name = args.name or ("combined_all" if (args.start, args.end) == (1, 300)
                         else f"combined_{args.start:03d}-{args.end:03d}")

    # 先頭の案内を入れる番号（範囲内の1/101/201。範囲の先頭が途中でも案内は入れない）
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        chime = td / "chime.wav"
        make_chime(chime)
        sil = {}
        for key, sec in [("se", GAP_AFTER_SE), ("ja", GAP_AFTER_JA), ("th", GAP_BETWEEN_TH),
                         ("ph", GAP_BETWEEN_PHRASES), ("an", GAP_AFTER_ANNOUNCE)]:
            sil[key] = td / f"sil_{key}.wav"
            make_silence(sil[key], sec)

        parts: list[Path] = []
        marks: list[tuple[int, dict]] = []  # (parts の位置, 区間の情報) → 後で秒に直してタイムラインにする
        for n in range(args.start, args.end + 1):
            num = f"{n:03d}"
            if n in ANNOUNCE:
                an_name, an_text = ANNOUNCE[n]
                an_w = td / f"{an_name}.wav"
                to_wav(ensure_announce(an_name, an_text), an_w, ANNOUNCE_SPEED)
                marks.append((len(parts), {"k": "an", "text": an_text}))
                parts += [chime, sil["se"], an_w, sil["an"]]

            # 先に1回だけ聞く言語（意味）と、5回くり返す言語（覚える方）
            first, rep, speeds = ("ja", "th", TH_SPEEDS) if args.edition == "ja" else ("th", "ja", JA_SPEEDS_FOR_TH)
            first_w = td / f"{num}_{first}.wav"
            to_wav(ROOT / clips[n][first]["file"], first_w)
            rep_w = {sp: td / f"{num}_{rep}_{sp}.wav" for sp in set(speeds)}
            for sp, w in rep_w.items():
                to_wav(ROOT / clips[n][rep]["file"], w, sp)

            marks.append((len(parts), {"k": "se", "n": n}))
            parts += [chime, sil["se"]]
            marks.append((len(parts), {"k": first, "n": n}))
            parts += [first_w, sil["ja"]]
            for i, sp in enumerate(speeds):
                marks.append((len(parts), {"k": rep, "n": n, "i": i + 1, "sp": sp}))
                parts.append(rep_w[sp])
                if i < len(speeds) - 1:
                    parts.append(sil["th"])
            parts.append(sil["ph"])

            # 作業中のwavを増やしすぎないよう、使い終わった中間ファイルは残す（最後に一括削除）
            if n % 50 == 0:
                print(f"  {n}フレーズ分を準備", flush=True)

        # タイムライン（各区間の開始秒・終了秒）。動画モードの文字合わせに使う
        secs = {}
        starts, t = [], 0.0
        for p in parts:
            if p not in secs:
                secs[p] = wav_sec(p)
            starts.append(t)
            t += secs[p]
        timeline = []
        for idx, info in marks:
            # 音のある部分の終わり = 次の区間の頭（無音を含まない）
            end = starts[idx] + secs[parts[idx]]
            if info["k"] in ("an", "se"):
                end = starts[idx] + secs[parts[idx]] + (secs[parts[idx + 1]] if info["k"] == "se" else 0)
            if info["k"] == "an":
                end = starts[idx + 2] + secs[parts[idx + 2]]
            timeline.append({**info, "s": round(starts[idx], 3), "e": round(end, 3)})
        prefix = "lv" if args.edition == "ja" else "th_lv"
        lv = next((lv for lv in book["levels"] if f"{prefix}{lv['id']}" == name
                   and (lv["first"], lv["last"]) == (args.start, args.end)), None)
        if lv and args.edition == "th":
            lv["th_edition"] = {"audio": f"output/combined/{name}.mp3", "total": round(t, 3), "timeline": timeline}
            db.save(book)
            print(f"台帳の {name}（タイ人向け）のタイムラインを更新")
        elif lv:
            lv["total"], lv["timeline"] = round(t, 3), timeline
            db.save(book)
            print(f"台帳の {name} のタイムラインを更新")
        else:
            (OUT / f"{name}.json").write_text(
                json.dumps({"total": round(t, 3), "items": timeline}, ensure_ascii=False), encoding="utf-8")

        lst = td / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        dest = OUT / f"{name}.mp3"
        ff("-f", "concat", "-safe", "0", "-i", str(lst),
           "-codec:a", "libmp3lame", "-q:a", "4", str(dest))

    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dest)],
        capture_output=True, text=True).stdout.strip())
    print(f"{dest}  {int(dur//60)}分{int(dur%60)}秒  {dest.stat().st_size/1024/1024:.1f}MB")


if __name__ == "__main__":
    main()
