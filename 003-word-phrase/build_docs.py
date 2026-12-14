#!/usr/bin/env python3
"""docs/003-word-phrase/ の単語集ページとドラマ台本ページを生成する。

- beginner.html / drama.html … 初級100・初級ドラマ「忘れ物の携帯」
- intermediateN.html / drama_mN.html … 中級N 100語・中級ドラマN（N=1〜7）

目次(index.html)と sw.js は 001-phrase300/build_docs.py が作る。
使い方: python3 003-word-phrase/build_docs.py
"""
import csv
import html
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs" / "003-word-phrase"

# (単語CSV, 出力, 単語集タイトル)
WORDS = [
    ("beginner_100.csv", "beginner.html", "単語フレーズ 初級100"),
    ("intermediate1_100.csv", "intermediate1.html", "中級① 100語（ドラマ「盗まれた歌」）"),
    ("intermediate2_100.csv", "intermediate2.html", "中級② 100語（ドラマ「北へ向かう列車」）"),
    ("intermediate3_100.csv", "intermediate3.html", "中級③ 100語（ドラマ「一か月の就活」）"),
    ("intermediate4_100.csv", "intermediate4.html", "中級④ 100語（ドラマ「雨の夜の事故」）"),
    ("intermediate5_100.csv", "intermediate5.html", "中級⑤ 100語（ドラマ「空っぽの部屋」）"),
    ("intermediate6_100.csv", "intermediate6.html", "中級⑥ 100語（ドラマ「ミュウの屋台」）"),
    ("intermediate7_100.csv", "intermediate7.html", "中級⑦ 100語（ドラマ「最後のステージ」）"),
]
# (台本TSV, 出力, 音声ファイルの頭, タイトル, 説明, 単語集ページ)
DRAMAS = [
    ("drama_beginner.tsv", "drama.html", "ch", "初級ドラマ「忘れ物の携帯」",
     "バンコクに住む日本人ケンが、コーヒー屋で知らない女性の携帯を拾ったことから始まる話。初級100語が全部、2回以上出てきます。",
     "beginner.html"),
    ("drama_intermediate1.tsv", "drama_m1.html", "m1_ch", "中級ドラマ①「盗まれた歌」",
     "「忘れ物の携帯」の続き。マンションの前の黒い車、プレーの過去、そして盗まれた歌の秘密。中級①の100語が全部2回以上出てきます（初級の単語もたくさん出ます）。",
     "intermediate1.html"),
    ("drama_intermediate2.tsv", "drama_m2.html", "m2_ch", "中級ドラマ②「北へ向かう列車」",
     "①の続き。ケンはプレーとチェンマイの実家へ。夜行列車、山の朝、ランタン祭り、そして橋の上の告白。中級②の100語が全部2回以上出てきます。",
     "intermediate2.html"),
    ("drama_intermediate3.tsv", "drama_m3.html", "m3_ch", "中級ドラマ③「一か月の就活」",
     "タイに残ると決めたケン。ビザが切れるまで1か月。面接、失敗、特訓、そして新しい職場の秘密。中級③の100語が全部2回以上出てきます。",
     "intermediate3.html"),
    ("drama_intermediate4.tsv", "drama_m4.html", "m4_ch", "中級ドラマ④「雨の夜の事故」",
     "雨の夜、ボスが黒い車にぶつけられる。病院、目撃者、そして事故ではなかった証拠。中級④の100語が全部2回以上出てきます。",
     "intermediate4.html"),
    ("drama_intermediate5.tsv", "drama_m5.html", "m5_ch", "中級ドラマ⑤「空っぽの部屋」",
     "荒らされた部屋。ケンは古いアパートへ引っ越す。新しい近所の人たちと、夜中に門の前に立つ女。中級⑤の100語が全部2回以上出てきます。",
     "intermediate5.html"),
    ("drama_intermediate6.tsv", "drama_m6.html", "m6_ch", "中級ドラマ⑥「ミュウの屋台」",
     "ミュウがお母さんのカオソーイで屋台を始める。行列、SNS、料理大会、そしてミュウの告白。中級⑥の100語が全部2回以上出てきます。",
     "intermediate6.html"),
    ("drama_intermediate7.tsv", "drama_m7.html", "m7_ch", "中級ドラマ⑦「最後のステージ」",
     "中級の最終章。トンの裁判、証人たち、プレーの大きなコンサート、そしてケンの気持ち。中級⑦の100語が全部2回以上出てきます。",
     "intermediate7.html"),
]


def build(csv_name: str, page_title: str) -> str:
    rows = list(csv.DictReader((HERE / csv_name).open(encoding="utf-8", newline="")))
    e = html.escape
    cats = list(dict.fromkeys(r["category"] for r in rows))
    parts = []
    for i, cat in enumerate(cats):
        parts.append(f'<h2 id="c{i}">{e(cat)}</h2>')
        for r in (r for r in rows if r["category"] == cat):
            note = f'<div class="note">{e(r["note"])}</div>' if r["note"] else ""
            parts.append(
                f'<div class="card"><div class="w"><span class="n">{r["no"]}</span>'
                f'<span class="th" lang="th">{e(r["thai"])}</span> '
                f'<span class="rd">{e(r["reading"])}</span> '
                f'<span class="ja">{e(r["japanese"])}</span></div>'
                f'<div class="ex th" lang="th">{e(r["example_th"])}</div>'
                f'<div class="rd">{e(r["example_reading"])}</div>'
                f'<div class="ja">{e(r["example_ja"])}</div>{note}</div>')
    toc = " / ".join(f'<a href="#c{i}">{e(c)}</a>' for i, c in enumerate(cats))
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<link rel="manifest" href="../manifest.webmanifest">
<link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">
<meta name="theme-color" content="#1d4ed8">
<style>
body {{ font-family: system-ui, sans-serif; margin: 0 10px 40px; }}
h1 {{ font-size: 22px; }} h2 {{ font-size: 17px; margin-top: 24px; border-bottom: 2px solid #1d4ed8; }}
.bar {{ position: sticky; top: 0; background: #fff; padding: 8px 0; border-bottom: 1px solid #ddd; font-size: 14px; display: flex; flex-wrap: wrap; gap: 4px 12px; }}
.card {{ border-bottom: 1px solid #eee; padding: 8px 0; }}
.w {{ font-size: 15px; }}
.w .th {{ font-size: 22px; font-weight: bold; }}
.n {{ color: #999; font-size: 12px; margin-right: 6px; }}
.ex {{ font-size: 19px; margin-top: 4px; }}
.rd {{ color: #2563eb; font-size: 13px; }}
.note {{ color: #888; font-size: 12px; margin-top: 2px; }}
.hide-ja .ja, .hide-th .th, .hide-rd .rd {{ color: transparent !important; background: #f3f4f6; }}
.hide-ja .ja:active, .hide-th .th:active, .hide-rd .rd:active {{ color: inherit !important; }}
</style>
</head>
<body>
<p><a href="../index.html">← 目次</a></p>
<h1>{page_title}</h1>
<p style="font-size:13px;color:#666">1単語＝1フレーズ。覚えるのは下の例文です。バンコクで今日使う言葉を優先し、辞書の硬い訳は会話の形に直しています。読みは目安。</p>
<p style="font-size:14px">{toc}</p>
<div class="bar">
  <label><input type="checkbox" id="hja">日本語を隠す</label>
  <label><input type="checkbox" id="hth">タイ語を隠す</label>
  <label><input type="checkbox" id="hrd">読みを隠す</label>
</div>
{chr(10).join(parts)}
<p style="font-size:12px;color:#666">単語の選定元: New General Service List 1.2 (Browne, Culligan, Phillips) / CC BY-SA 4.0。</p>
<script>
for (const [id, cls] of [['hja', 'hide-ja'], ['hth', 'hide-th'], ['hrd', 'hide-rd']])
  document.getElementById(id).addEventListener('change', e => document.body.classList.toggle(cls, e.target.checked));
</script>
</body>
</html>
"""


def build_drama(tsv: str, prefix: str, drama_title: str, desc: str, words_page: str) -> str:
    rows = list(csv.DictReader((HERE / tsv).open(encoding="utf-8", newline=""), delimiter="\t"))
    e = html.escape
    chs = sorted({int(r["chapter"]) for r in rows})
    parts = []
    for c in chs:
        rs = [r for r in rows if int(r["chapter"]) == c]
        title, lines = rs[0], rs[1:]
        ja = "".join(
            f'<p>{"" if r["speaker"] == "ナレーション" else e(r["speaker"]) + "「"}{e(r["japanese"])}'
            f'{"" if r["speaker"] == "ナレーション" else "」"}</p>' for r in lines)
        th = "".join(
            f'<div class="ln{" nar" if r["speaker"] == "ナレーション" else ""}">'
            f'<span class="sp">{"" if r["speaker"] == "ナレーション" else e(r["speaker"])}</span>'
            f'<span lang="th">{e(r["thai"])}</span></div>' for r in lines)
        parts.append(
            f'<h2 id="ch{c}">第{c}話 {e(title["japanese"])}<br><span lang="th" class="tt">{e(title["thai"])}</span></h2>'
            + (f'<audio controls preload="none" src="{prefix}{c}.mp3" style="width:100%"></audio>'
               if (DOCS / f"{prefix}{c}.mp3").exists() else "")
            + f'<details><summary>日本語訳を読む</summary><div class="ja">{ja}</div></details>'
            f'<div class="script">{th}</div>')
    toc = " / ".join(f'<a href="#ch{c}">第{c}話</a>' for c in chs)
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{drama_title}</title>
<link rel="manifest" href="../manifest.webmanifest">
<link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">
<meta name="theme-color" content="#1d4ed8">
<style>
body {{ font-family: system-ui, sans-serif; margin: 0 12px 40px; line-height: 1.6; }}
h1 {{ font-size: 22px; }} h2 {{ font-size: 18px; margin-top: 32px; border-bottom: 2px solid #1d4ed8; }}
.tt {{ font-size: 15px; color: #555; font-weight: normal; }}
details {{ background: #f8fafc; border-radius: 6px; padding: 6px 10px; margin: 8px 0; }}
summary {{ cursor: pointer; color: #1d4ed8; }}
.ja p {{ margin: 4px 0; font-size: 14px; }}
.ln {{ font-size: 19px; padding: 4px 0; display: flex; }}
.ln.nar {{ color: #444; }}
.sp {{ flex: none; width: 4.5em; font-size: 12px; color: #2563eb; vertical-align: top; padding-top: 5px; }}
</style>
</head>
<body>
<p><a href="../index.html">← 目次</a></p>
<h1>{drama_title}</h1>
<p style="font-size:13px;color:#666">{desc}<br>使い方：日本語訳をサラッと読む → タイ語を聞く。わからない単語は<a href="{words_page}">単語集</a>で。</p>
<p>{toc}</p>
{chr(10).join(parts)}
</body>
</html>
"""


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    for csv_name, out, title in WORDS:
        (DOCS / out).write_text(build(csv_name, title), encoding="utf-8")
        print("生成:", DOCS / out)
    for tsv, out, prefix, title, desc, words_page in DRAMAS:
        (DOCS / out).write_text(build_drama(tsv, prefix, title, desc, words_page), encoding="utf-8")
        print("生成:", DOCS / out)


if __name__ == "__main__":
    main()
