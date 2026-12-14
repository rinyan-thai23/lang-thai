#!/usr/bin/env python3
"""phrase300.tsv から日本語・タイ語の音声(mp3)を生成する。

APIキーはネットワークシークレットでプロキシが付与するため、ダミー値で送る。
使い方:
    python3 001-phrase300/generate_audio.py --limit 3   # テスト（001〜003）
    python3 001-phrase300/generate_audio.py             # 全件
"""
import argparse
import csv
import re
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
TSV = ROOT / "phrase300.tsv"
OUT = ROOT / "output" / "audio"
URL = "https://openrouter.ai/api/v1/audio/speech"
MODEL = "google/gemini-3.8-flash-lite-tts"
VOICE = "Kore"
HEADERS = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}
WAIT = 0.5
MAX_RETRY = 5

INSTR_JA = "自然で聞き取りやすい標準語の日本語会話調。落ち着いたスピードでクリアに発音する。"
INSTR_TH = "自然なタイ語ネイティブの日常会話調。シャドーイング練習用なので、早口すぎず明瞭に発音する。"


def clean_ja(text: str) -> str:
    text = re.sub(r"（[^）]*）|\([^)]*\)", "", text)
    text = text.split("・")[0]
    return text.strip()


def clean_th(text: str) -> str:
    return text.replace("...", "").replace("…", "").strip()


def synth(text: str, instructions: str) -> bytes:
    body = {
        "model": MODEL,
        "input": text,
        "voice": VOICE,
        "response_format": "wav",
        "instructions": instructions,
    }
    delay = 2
    last = ""
    for attempt in range(1, MAX_RETRY + 1):
        try:
            r = requests.post(URL, headers=HEADERS, json=body, timeout=120)
            if r.status_code == 200 and r.content:
                return r.content
            last = f"HTTP {r.status_code}: {r.text[:200]}"
            if r.status_code != 429 and r.status_code < 500:
                raise RuntimeError(last)  # リトライ不要のエラー
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
        if attempt < MAX_RETRY:
            time.sleep(delay)
            delay *= 2
    raise RuntimeError(f"リトライ上限: {last}")


def wav_to_mp3(wav: bytes, dest: Path) -> None:
    tmp = dest.with_suffix(".tmp.mp3")
    p = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "wav", "-i", "pipe:0",
         "-codec:a", "libmp3lame", "-q:a", "4", "-f", "mp3", str(tmp)],
        input=wav, capture_output=True,
    )
    if p.returncode != 0 or not tmp.exists() or tmp.stat().st_size == 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg失敗: {p.stderr.decode(errors='replace')[:200]}")
    tmp.replace(dest)


def make(path: Path, text: str, instructions: str) -> bool:
    """生成したらTrue、スキップならFalse。"""
    if path.exists() and path.stat().st_size > 0:
        return False
    wav_to_mp3(synth(text, instructions), path)
    time.sleep(WAIT)
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="先頭からN行だけ処理")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    with TSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if args.limit:
        rows = rows[: args.limit]

    total = len(rows)
    ok_files = fail_files = 0
    failed = []
    for i, row in enumerate(rows, 1):
        num = f"{int(row['番号']):03d}"
        jobs = [
            (f"{num}_ja.mp3", clean_ja(row["日本語訳"]), INSTR_JA),
            (f"{num}_th.mp3", clean_th(row["タイ語"]), INSTR_TH),
        ]
        done, bad = [], []
        for name, text, instr in jobs:
            try:
                make(OUT / name, text, instr)
                done.append(name)
                ok_files += 1
            except Exception as e:  # noqa: BLE001
                bad.append(f"{name}({e})")
                fail_files += 1
        if bad:
            failed.append(num)
            print(f"[{i}/{total}] {num} 失敗: {'; '.join(bad)}", flush=True)
        else:
            print(f"[{i}/{total}] {', '.join(done)} 完了", flush=True)

    print(f"\n成功: {ok_files}  失敗: {fail_files}")
    if failed:
        print("エラー番号:", ", ".join(failed))
    return 1 if fail_files else 0


if __name__ == "__main__":
    sys.exit(main())
