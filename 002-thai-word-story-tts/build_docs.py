#!/usr/bin/env python3
"""docs/002-thai-word-story-tts/ のドラマページを生成する（1巻＝1ページ）。

各ページ: 各話（音声・日本語訳・台本）をトグルで開閉 → その巻の単語集（トグル）。
- drama.html … 初級「忘れ物の携帯」＋初級100語
- drama_mN.html … 中級ドラマN＋中級N 100語（N=1〜7）
- drama_aN.html … 上級ドラマN＋上級N 約200語（N=1〜10）

目次(index.html)と sw.js は 001-phrase300/build_docs.py が作る。
使い方: python3 002-thai-word-story-tts/build_docs.py
"""
import csv
import html
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs" / "002-thai-word-story-tts"

# (台本TSV, 出力, 音声ファイルの頭, タイトル, 説明, 単語CSV)
DRAMAS = [
    ("drama_beginner.tsv", "drama.html", "ch", "初級ドラマ「忘れ物の携帯」",
     "バンコクに住む日本人ケンが、コーヒー屋で知らない女性の携帯を拾ったことから始まる話。初級100語が全部、2回以上出てきます。",
     "beginner_100.csv"),
    ("drama_intermediate1.tsv", "drama_m1.html", "m1_ch", "中級ドラマ①「盗まれた歌」",
     "「忘れ物の携帯」の続き。マンションの前の黒い車、プレーの過去、そして盗まれた歌の秘密。中級①の100語が全部2回以上出てきます（初級の単語もたくさん出ます）。",
     "intermediate1_100.csv"),
    ("drama_intermediate2.tsv", "drama_m2.html", "m2_ch", "中級ドラマ②「北へ向かう列車」",
     "①の続き。ケンはプレーとチェンマイの実家へ。夜行列車、山の朝、ランタン祭り、そして橋の上の告白。中級②の100語が全部2回以上出てきます。",
     "intermediate2_100.csv"),
    ("drama_intermediate3.tsv", "drama_m3.html", "m3_ch", "中級ドラマ③「一か月の就活」",
     "タイに残ると決めたケン。ビザが切れるまで1か月。面接、失敗、特訓、そして新しい職場の秘密。中級③の100語が全部2回以上出てきます。",
     "intermediate3_100.csv"),
    ("drama_intermediate4.tsv", "drama_m4.html", "m4_ch", "中級ドラマ④「雨の夜の事故」",
     "雨の夜、ボスが黒い車にぶつけられる。病院、目撃者、そして事故ではなかった証拠。中級④の100語が全部2回以上出てきます。",
     "intermediate4_100.csv"),
    ("drama_intermediate5.tsv", "drama_m5.html", "m5_ch", "中級ドラマ⑤「空っぽの部屋」",
     "荒らされた部屋。ケンは古いアパートへ引っ越す。新しい近所の人たちと、夜中に門の前に立つ女。中級⑤の100語が全部2回以上出てきます。",
     "intermediate5_100.csv"),
    ("drama_intermediate6.tsv", "drama_m6.html", "m6_ch", "中級ドラマ⑥「ミュウの屋台」",
     "ミュウがお母さんのカオソーイで屋台を始める。行列、SNS、料理大会、そしてミュウの告白。中級⑥の100語が全部2回以上出てきます。",
     "intermediate6_100.csv"),
    ("drama_intermediate7.tsv", "drama_m7.html", "m7_ch", "中級ドラマ⑦「最後のステージ」",
     "中級の最終章。トンの裁判、証人たち、プレーの大きなコンサート、そしてケンの気持ち。中級⑦の100語が全部2回以上出てきます。",
     "intermediate7_100.csv"),
    ("drama_advanced1.tsv", "drama_a1.html", "a1_ch", "上級ドラマ①「東京の雪」",
     "中級⑦の続き。ケンとプレーは雪の東京へ。ケンの家族、ユキの東京案内、そして佐藤の契約書の47ページ。上級①の約200語が全部2回以上出てきます。",
     "advanced1.csv"),
    ("drama_advanced2.tsv", "drama_a2.html", "a2_ch", "上級ドラマ②「契約の罠」",
     "自作曲の権利をめぐる交渉。弁護士メイ、ニッド社長、投資家。そして佐藤の机にあったトンの名前。上級②の約200語が全部2回以上出てきます。",
     "advanced2.csv"),
    ("drama_advanced3.tsv", "drama_a3.html", "a3_ch", "上級ドラマ③「ステージの裏側」",
     "東京・横浜ツアー開幕。リハーサル、ラジオ、テレビ、ファン。成功の夜に出た「盗作」の記事。上級③の約200語が全部2回以上出てきます。",
     "advanced3.csv"),
    ("drama_advanced4.tsv", "drama_a4.html", "a4_ch", "上級ドラマ④「炎上」",
     "ネットで炎上。スポンサー離れ、偽アカウント、データ分析、記者会見。作曲者「K」を探して京都へ。上級④の約200語が全部2回以上出てきます。",
     "advanced4.csv"),
    ("drama_advanced5.tsv", "drama_a5.html", "a5_ch", "上級ドラマ⑤「京都の手紙」",
     "京都・大原・神戸。歴史家、老作曲家の木村、同じ子守歌。そして届かなかった手紙と一枚の写真。上級⑤の約200語が全部2回以上出てきます。",
     "advanced5.csv"),
    ("drama_advanced6.tsv", "drama_a6.html", "a6_ch", "上級ドラマ⑥「おばあちゃんの若い頃」",
     "1960年代のチェンマイ。おばあちゃんと木村の恋と40通の手紙。50年ぶりの再会。その夜の知らせ。上級⑥の約200語が全部2回以上出てきます。",
     "advanced6.csv"),
    ("drama_advanced7.tsv", "drama_a7.html", "a7_ch", "上級ドラマ⑦「父の病院」",
     "東京の病院と父の町工場。手術、工場の危機、ユキの提案、父と息子の初めての本音。上級⑦の約200語が全部2回以上出てきます。",
     "advanced7.csv"),
    ("drama_advanced8.tsv", "drama_a8.html", "a8_ch", "上級ドラマ⑧「水の中の村」",
     "チェンマイの大洪水。救助、避難所、政治の現実、チャリティーコンサート、佐藤の寄付の裏。上級⑧の約200語が全部2回以上出てきます。",
     "advanced8.csv"),
    ("drama_advanced9.tsv", "drama_a9.html", "a9_ch", "上級ドラマ⑨「真実の記事」",
     "偽アカウントの資金を追う。証言、罠、空港での逮捕。歌は二人の名前で。そして指輪。上級⑨の約200語が全部2回以上出てきます。",
     "advanced9.csv"),
    ("drama_advanced10.tsv", "drama_a10.html", "a10_ch", "上級ドラマ⑩「ただいま」",
     "最終章。思い出の橋でのプロポーズ、試験、結婚式、「歌の家学校」の開校。ただいま。上級⑩の約200語が全部2回以上出てきます。",
     "advanced10.csv"),
]



def words_html(csv_name: str) -> str:
    rows = list(csv.DictReader((HERE / csv_name).open(encoding="utf-8", newline="")))
    e = html.escape
    cats = list(dict.fromkeys(r["category"] for r in rows))
    parts = []
    for cat in cats:
        parts.append(f'<h3>{e(cat)}</h3>')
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
    return (f'<details class="ep words" id="words"><summary>単語集（{len(rows)}語）</summary>'
            '<p class="hint">1単語＝1フレーズ。覚えるのは例文です。読みは目安。</p>'
            '<div class="bar">'
            '<label><input type="checkbox" class="hide" data-c="hide-ja">日本語を隠す</label>'
            '<label><input type="checkbox" class="hide" data-c="hide-th">タイ語を隠す</label>'
            '<label><input type="checkbox" class="hide" data-c="hide-rd">読みを隠す</label></div>'
            f'<div class="wl">{"".join(parts)}</div></details>')


def build_drama(tsv: str, prefix: str, drama_title: str, desc: str, words_csv: str) -> str:
    rows = list(csv.DictReader((HERE / tsv).open(encoding="utf-8", newline=""), delimiter="\t"))
    e = html.escape
    chs = sorted({int(r["chapter"]) for r in rows})
    parts = []
    for c in chs:
        rs = [r for r in rows if int(r["chapter"]) == c]
        title, lines = rs[0], rs[1:]
        nar = lambda r: r["speaker"] == "ナレーション"
        ja = "".join(
            f'<p>{"" if nar(r) else e(r["speaker"]) + "「"}{e(r["japanese"])}{"" if nar(r) else "」"}</p>'
            for r in lines)
        th = "".join(
            f'<div class="ln{" nar" if nar(r) else ""}"><span class="sp">{"" if nar(r) else e(r["speaker"])}</span>'
            f'<span lang="th">{e(r["thai"])}</span></div>' for r in lines)
        audio = (f'<audio controls preload="none" src="{prefix}{c}.mp3"></audio>'
                 if (DOCS / f"{prefix}{c}.mp3").exists() else "")
        parts.append(
            f'<details class="ep" id="ch{c}"><summary>第{c}話 {e(title["japanese"])}'
            f'<span lang="th" class="tt">{e(title["thai"])}</span></summary>{audio}'
            f'<details class="tr"><summary>日本語訳を読む</summary><div class="ja">{ja}</div></details>'
            f'<div class="script">{th}</div></details>')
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
h1 {{ font-size: 22px; }} h3 {{ font-size: 16px; margin: 18px 0 4px; border-bottom: 2px solid #1d4ed8; }}
details.ep {{ border: 1px solid #dbe3f0; border-radius: 8px; margin: 10px 0; padding: 0 10px; }}
details.ep > summary {{ cursor: pointer; font-size: 17px; font-weight: bold; padding: 10px 0; }}
details.ep[open] > summary {{ border-bottom: 1px solid #dbe3f0; margin-bottom: 8px; }}
details.words > summary {{ color: #1d4ed8; }}
.tt {{ display: block; font-size: 14px; color: #555; font-weight: normal; }}
audio {{ width: 100%; margin: 4px 0; }}
details.tr {{ background: #f8fafc; border-radius: 6px; padding: 6px 10px; margin: 8px 0; }}
details.tr summary {{ cursor: pointer; color: #1d4ed8; }}
.ja p {{ margin: 4px 0; font-size: 14px; }}
.ln {{ font-size: 19px; padding: 4px 0; display: flex; }}
.ln.nar {{ color: #444; }}
.sp {{ flex: none; width: 4.5em; font-size: 12px; color: #2563eb; padding-top: 5px; }}
.hint {{ font-size: 13px; color: #666; }}
.bar {{ position: sticky; top: 0; background: #fff; padding: 8px 0; border-bottom: 1px solid #ddd; font-size: 14px; display: flex; flex-wrap: wrap; gap: 4px 12px; z-index: 1; }}
.card {{ border-bottom: 1px solid #eee; padding: 8px 0; }}
.w {{ font-size: 15px; }} .w .th {{ font-size: 22px; font-weight: bold; }}
.n {{ color: #999; font-size: 12px; margin-right: 6px; }}
.ex {{ font-size: 19px; margin-top: 4px; }}
.rd {{ color: #2563eb; font-size: 13px; }}
.note {{ color: #888; font-size: 12px; margin-top: 2px; }}
.hide-ja .wl .ja, .hide-th .wl .th, .hide-rd .wl .rd {{ color: transparent !important; background: #f3f4f6; }}
.hide-ja .wl .ja:active, .hide-th .wl .th:active, .hide-rd .wl .rd:active {{ color: inherit !important; }}
</style>
</head>
<body>
<p><a href="../index.html">← 目次</a></p>
<h1>{drama_title}</h1>
<p style="font-size:13px;color:#666">{desc}<br>使い方：話をタップして開く → 日本語訳をサラッと読む → タイ語を聞く。わからない単語はいちばん下の単語集で。</p>
{chr(10).join(parts)}
{words_html(words_csv)}
<p style="font-size:12px;color:#666">単語の選定元: New General Service List 1.2 (Browne, Culligan, Phillips) / CC BY-SA 4.0。</p>
<script>
for (const cb of document.querySelectorAll('input.hide'))
  cb.addEventListener('change', e => document.body.classList.toggle(e.target.dataset.c, e.target.checked));
// 1つの話を再生したら、ほかの話の音声は止める
document.addEventListener('play', e => {{
  for (const a of document.querySelectorAll('audio')) if (a !== e.target) a.pause();
}}, true);
</script>
</body>
</html>
"""


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    for tsv, out, prefix, title, desc, words_csv in DRAMAS:
        (DOCS / out).write_text(build_drama(tsv, prefix, title, desc, words_csv), encoding="utf-8")
        print("生成:", DOCS / out)


if __name__ == "__main__":
    main()
