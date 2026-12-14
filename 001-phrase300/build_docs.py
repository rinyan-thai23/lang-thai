#!/usr/bin/env python3
"""docs/001-phrase300/ を生成する。

    phrases.html      テキスト（300フレーズ）＋音声プレーヤー
    combined_all.mp3  全300フレーズをつないだ音声

目次・manifest・sw.js・アイコンは site/build_site.py が作る。
使い方: python3 001-phrase300/build_docs.py && python3 site/build_site.py
"""
import csv
import html
import shutil
import sys
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))
from common import audio_tag, foot, head  # noqa: E402

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
SECTION = DOCS / "001-phrase300"
TSV = HERE / "phrase300.tsv"
MP3 = HERE / "output" / "combined" / "combined_all.mp3"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_phrases_html() -> str:
    rows = list(csv.DictReader(TSV.open(encoding="utf-8", newline=""), delimiter="\t"))
    e = html.escape
    body = []
    for level, grp in groupby(rows, key=lambda r: r["レベル"]):
        grp = list(grp)
        body.append(f'<h2 class="lv" id="lv{grp[0]["番号"]}">{e(level)}（{grp[0]["番号"]}〜{grp[-1]["番号"]}）</h2>')
        body.append('<div class="phr">')
        for r in grp:
            body.append(
                f'<div class="row"><span class="n">{e(r["番号"])}</span><div>'
                f'<div class="t" lang="th">{e(r["タイ語"])}</div>'
                f'<div class="r">{e(r["読み目安"])}</div><div class="j">{e(r["日本語訳"])}</div></div></div>')
        body.append("</div>")
    return head("フレーズ300") + f"""<p class="back"><a href="../index.html">‹ 目次</a></p>
<h1>フレーズ300</h1>
<p class="lead">全300フレーズを日本語→タイ語の順に収録。止めた場所から続きを聞けます。</p>
{audio_tag(MP3, "combined_all.mp3", "全300フレーズ（約73分）")}
<p class="jump">{"".join(f'<a href="#lv{n}">{l}</a>' for n, l in [("1", "初級"), ("101", "中級"), ("201", "上級")])}</p>
{chr(10).join(body)}
""" + foot()




def main() -> None:
    write(SECTION / "phrases.html", build_phrases_html())
    if MP3.exists():
        shutil.copyfile(MP3, SECTION / "combined_all.mp3")
    print("docs/001-phrase300/ を生成しました")


if __name__ == "__main__":
    main()
