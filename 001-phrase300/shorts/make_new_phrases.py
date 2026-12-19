#!/usr/bin/env python3
"""ショート用の「300にない新フレーズ」（id 901〜）の台帳と音声を作る。

new_phrases.json（phrase300.json と同じ形）を読み、音声が無ければ TTS で作り、声の範囲(speech)を書き込む。
build_video.py は phrase300.json に加えてこのファイルも読む。※ネイティブチェック推奨。
使い方: python3 001-phrase300/shorts/make_new_phrases.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
P300 = HERE.parent
sys.path.insert(0, str(P300))
from generate_audio import INSTR_JA, INSTR_TH, make  # noqa: E402
from speech_bounds import bounds  # noqa: E402

PATH = HERE / "new_phrases.json"


def main():
    d = json.loads(PATH.read_text(encoding="utf-8"))
    for p in d["phrases"]:
        for lang, instr in (("ja", INSTR_JA), ("th", INSTR_TH)):
            a = p["audio"][lang]
            f = P300 / a["file"]
            made = make(f, a["tts_text"], instr)
            b = bounds(f)
            a["speech"], a["duration"] = [b[0], b[1]], b[2] if len(b) > 2 else b[1]
            print(p["id"], lang, "作った" if made else "あり", a["speech"])
    PATH.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
