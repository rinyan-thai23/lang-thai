#!/usr/bin/env python3
"""フレーズ300の台帳（phrase300.json）を読み書きする。

台帳 = このフレーズ集の「正本」。テキスト・単語・音声ファイル・タイミングを全部ここに持つ。
ページ・動画・音声づくりのスクリプトは、すべてこの台帳から読む（TSV や words.jsonl はもう使わない）。

言語ごとに変わる項目は {"ja": ..., "en": ...} のように言語コードで持つ。
（例: 日本語を学ぶタイ人向けを作る時は、reading に "th"（タイ文字でのよみ）を足すだけ）

    import db
    data = db.load()
    for p in data["phrases"]: ...
    db.save(data)
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATH = HERE / "phrase300.json"


def load(path: Path = PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def phrases(data: dict | None = None) -> list[dict]:
    return (data or load())["phrases"]


def level_of(data: dict, n: int) -> dict:
    return next(lv for lv in data["levels"] if lv["first"] <= n <= lv["last"])


def _fold(text: str) -> str:
    """中に入れ子のない {..} / [..] は1行にたたむ（人が読みやすく、差分も小さく）。"""
    pat = re.compile(r'([\[{])\n\s*([^\[\]{}]*?)\n\s*([\]}])')
    while True:
        new = pat.sub(lambda m: m[1] + re.sub(r",\n\s*", ", ", m[2]) + m[3], text)
        if new == text:
            return text
        text = new


def save(data: dict, path: Path = PATH) -> None:
    text = _fold(json.dumps(data, ensure_ascii=False, indent=2))
    path.write_text(text + "\n", encoding="utf-8")
