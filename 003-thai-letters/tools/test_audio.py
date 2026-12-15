#!/usr/bin/env python3
"""テスト: 1ページ分（例: 01=ก）を1項目ずつ TTS → 文字起こしで聞き取りチェック。

python3 003-thai-letters/tools/test_audio.py 01
出力: 003-thai-letters/output/audio_test/01/NNN.mp3, check.tsv, all.mp3
"""
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402

API = "https://openrouter.ai/api/v1"
H = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}
TTS = "google/gemini-3.8-flash-lite-tts"
STT = "google/gemini-3.8-flash"
VOICE = "Kore"
INSTR = ("タイ語の文字学習教材。与えられたタイ語をそのまま1回だけ、標準タイ語の正しい声調で、"
         "はっきり少しゆっくり読む。意味のない音節でも書いてある通りに読む。説明や繰り返しは入れない。")


def items(no: int):
    i = no - 1
    ch, cls, ini, fin, name, name_ja, kind, note = build.LETTERS[i]
    R, B, s = build.rom, build.base_tone, build.syl
    out = [("L1", f"{s(ch, 'Xอ')} {name}", f"{R(ini, 'ɔɔ', 'R' if cls == 'high' else 'M')} {build.roman.word(name)}")]
    out += [("L2", s(ch, p), R(ini, v, B(cls, True))) for p, v in build.LONG[:7]]
    for sp, sv, lp, lv in build.PAIRS:
        out += [("L3", s(ch, sp), R(ini, sv, B(cls, False, True))), ("L3", s(ch, lp), R(ini, lv, B(cls, True)))]
    out += [("L4", s(ch, p), R(ini, v, B(cls, True))) for p, v in build.DIPH]
    out += [("L5", s(ch, p), R(ini, v, B(cls, True))) for p, v in build.SPECIAL]
    seq = {"mid": [("", "M"), ("่", "L"), ("้", "F"), ("๊", "H"), ("๋", "R")],
           "high": [("", "R"), ("่", "L"), ("้", "F")], "low": [("", "M"), ("่", "F"), ("้", "H")]}[cls]
    out += [("L6", ch + mk + "า", R(ini, "aa", t)) for mk, t in seq]
    for b in build.parse(HERE / "lessons" / f"{no:02d}.txt"):
        if b["head"]:
            out.append((f"L{b['lv']}", b["head"]["th"], b["head"]["rd"]))
        out += [(f"L{b['lv']}", it["th"], it["rd"]) for it in b["items"]]
    seen, res = set(), []
    for x in out:
        if x[1] not in seen:
            seen.add(x[1]); res.append(x)
    return res


def post(url, body, binary=False):
    for k in range(5):
        try:
            r = requests.post(url, headers=H, json=body, timeout=120)
            if r.status_code == 200:
                return r.content if binary else r.json()
            err = f"{r.status_code} {r.text[:200]}"
        except requests.RequestException as e:
            err = str(e)
        time.sleep(2 * 2 ** k)
    raise RuntimeError(err)


def credits():
    return float(requests.get(f"{API}/credits", headers=H, timeout=30).json()["data"]["total_usage"])


def main():
    no = int(sys.argv[1])
    out = HERE / "output" / "audio_test" / f"{no:02d}"
    out.mkdir(parents=True, exist_ok=True)
    its = items(no)
    c0 = credits()
    rows = ["no\tlevel\tthai\texpected\theard_thai\theard_tones\tsec"]
    for k, (lv, th, rd) in enumerate(its):
        mp3 = out / f"{k:03d}.mp3"
        if not mp3.exists():
            wav = post(f"{API}/audio/speech", {"model": TTS, "input": th, "voice": VOICE,
                                               "response_format": "wav", "instructions": INSTR}, binary=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "wav", "-i", "pipe:0", "-q:a", "4", str(mp3)],
                           input=wav, check=True)
        sec = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)],
                                   capture_output=True, text=True).stdout)
        b64 = base64.b64encode(mp3.read_bytes()).decode()
        prompt = ("This is a short Thai audio clip (may be a single meaningless syllable). Transcribe EXACTLY what is "
                  "pronounced, in Thai script spelled the way it sounds (include tone marks as heard), and give the tone "
                  "of each syllable (mid/low/falling/high/rising) and vowel length. Do not guess from meaning. "
                  'Answer JSON only: {"thai":"...","tones":"..."}')
        j = post(f"{API}/chat/completions", {"model": STT, "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt}, {"type": "input_audio", "input_audio": {"data": b64, "format": "mp3"}}]}],
            "response_format": {"type": "json_object"}})
        try:
            a = json.loads(j["choices"][0]["message"]["content"])
        except Exception:  # noqa: BLE001
            a = {"thai": j["choices"][0]["message"]["content"][:80], "tones": ""}
        rows.append(f"{k}\t{lv}\t{th}\t{rd}\t{a.get('thai','')}\t{a.get('tones','')}\t{sec:.1f}")
        print(rows[-1], flush=True)
    (out / "check.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    # 全部つなぐ（間に0.8秒）
    lst = out / "list.txt"
    gap = out / "gap.mp3"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.8", "-q:a", "4", str(gap)], check=True)
    lst.write_text("".join(f"file '{out / f'{k:03d}.mp3'}'\nfile '{gap}'\n" for k in range(len(its))))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-ar", "24000", "-ac", "1", "-q:a", "4", str(out / "all.mp3")], check=True)
    print(f"cost ${credits() - c0:.4f}  items {len(its)}")


if __name__ == "__main__":
    main()
