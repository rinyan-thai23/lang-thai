#!/usr/bin/env python3
"""words_base.csv の各語に tltk で読みをつける → data/readings.json（003 の roman.py を共用）"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "003-thai-letters"))
import roman  # noqa: E402

out = {}
for r in csv.DictReader(open(HERE / "words_base.csv", encoding="utf-8")):
    try:
        out[r["thai"]] = roman.word(r["thai"])
    except Exception as e:  # tltk が読めない語
        out[r["thai"]] = ""
        print("NG", r["thai"], e)
(HERE / "data").mkdir(exist_ok=True)
(HERE / "data" / "readings.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(out))
