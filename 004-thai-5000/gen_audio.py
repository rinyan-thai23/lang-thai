#!/usr/bin/env python3
"""単語の音声 → docs/004-thai-5000/audio/NNNN.mp3（NNNN = words.csv の rank）。003 と同じ最小コスト版（1語1回・チェックなし）。

python3 004-thai-5000/gen_audio.py [最初の番号] [最後の番号]   例: 1 100
python3 004-thai-5000/gen_audio.py 1 2000 ex [上限ドル]  → 例文の音声 audio/ex/NNNN.mp3（上限に近づいたら止まる）
- できたファイルはスキップ（止まっても再開OK）。4本同時
- 前後の利用額の差を output/cost_log.jsonl に記録 → 終わったら build.py を回すとアプリで鳴る
"""
import csv
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "docs" / "004-thai-5000" / "audio"
API = "https://openrouter.ai/api/v1"
H = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}
TTS, VOICE = "google/gemini-3.8-flash-lite-tts", "Kore"
INSTR = "タイ語教材。書いてある通りに1回だけ、標準の声調で、はっきり読む。"


def credits():
    return float(requests.get(f"{API}/credits", headers=H, timeout=30).json()["data"]["total_usage"])


EX = False
STOP = {"now": False}


def one(r):
    f = (OUT / "ex" if EX else OUT) / f"{int(r['rank']):04d}.mp3"
    text = r["example_th"] if EX else r["thai"]
    if f.exists() or not text or STOP["now"]:
        return 0
    err = ""
    for k in range(5):
        try:
            res = requests.post(f"{API}/audio/speech", headers=H, timeout=120, json={
                "model": TTS, "input": text, "voice": VOICE, "response_format": "wav", "instructions": INSTR})
            if res.status_code == 200:
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "wav", "-i", "pipe:0", "-q:a", "5", str(f)],
                               input=res.content, check=True)
                return 1
            err = f"{res.status_code} {res.text[:200]}"
        except requests.RequestException as e:
            err = str(e)
        time.sleep(2 * 2 ** k)
    print("NG", r["rank"], r["thai"], err, flush=True)
    return 0


def main():
    global EX
    a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1, 5000)
    EX = len(sys.argv) > 3 and sys.argv[3] == "ex"
    cap = float(sys.argv[4]) if len(sys.argv) > 4 else 99
    rows = [r for r in csv.DictReader(open(HERE / "words.csv", encoding="utf-8")) if a <= int(r["rank"]) <= b]
    (OUT / "ex").mkdir(parents=True, exist_ok=True)
    c0, t0, made = credits(), time.time(), 0
    with ThreadPoolExecutor(4) as ex:
        for i, n in enumerate(ex.map(one, rows), 1):
            made += n
            if i % 50 == 0:
                spent = credits() - c0
                print(f"{i}/{len(rows)}  {round(time.time() - t0)}s  ${spent:.3f}", flush=True)
                if spent > cap:
                    STOP["now"] = True
    time.sleep(5)
    rec = {"step": "audio", "range": [a, b], "ex": EX, "made": made, "cost": round(credits() - c0, 5), "sec": round(time.time() - t0)}
    with open(HERE / "output" / "cost_log.jsonl", "a", encoding="utf-8") as fp:
        fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec)


if __name__ == "__main__":
    main()
