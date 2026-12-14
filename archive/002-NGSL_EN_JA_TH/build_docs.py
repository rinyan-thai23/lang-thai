#!/usr/bin/env python3
"""docs/002-ngsl/words.html（NGSL タイ語学習用ベース 2792語の一覧）を生成する。

目次(index.html)と sw.js は 001-phrase300/build_docs.py が作る。
使い方: python3 archive/002-NGSL_EN_JA_TH/build_docs.py
"""
import csv
import html
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV = HERE / "NGSL_1.2_TH_base_2792.csv"
OUT = HERE / "output" / "words.html"  # docs からは外した（2026-12-14）
STEP = 500


def build() -> str:
    rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
    e = html.escape
    trs = []
    for r in rows:
        ja = "<br>".join(e(s) for s in r["japanese"].split("；"))
        th = "<br>".join(e(s) for s in r["thai"].split("；"))
        trs.append(
            f'<tr data-r="{r["rank"]}"><td>{r["rank"]}</td><td class="en">{e(r["word"])}</td>'
            f'<td class="ja">{ja}</td><td class="th" lang="th">{th}</td></tr>')
    n = len(rows)
    last = max(int(r["rank"]) for r in rows)  # 除外語があるので順位は飛び番。範囲は元の順位で切る
    opts = "".join(
        f'<option value="{a}-{min(a + STEP - 1, last)}">{a}〜{min(a + STEP - 1, last)}</option>'
        for a in range(1, last + 1, STEP))
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NGSL 英日タイ 単語{n}</title>
<link rel="manifest" href="../manifest.webmanifest">
<link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">
<meta name="theme-color" content="#1d4ed8">
<style>
body {{ font-family: system-ui, sans-serif; margin: 0 8px 40px; }}
.bar {{ position: sticky; top: 0; background: #fff; padding: 8px 0; border-bottom: 1px solid #ddd; }}
.bar input[type=search] {{ width: 100%; box-sizing: border-box; font-size: 16px; padding: 6px; }}
.bar .row {{ margin-top: 6px; font-size: 14px; display: flex; flex-wrap: wrap; gap: 4px 12px; align-items: center; }}
h1 {{ font-size: 22px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 15px; table-layout: fixed; }}
col.n {{ width: 2.6em; }} col.e {{ width: 24%; }}
td {{ border-bottom: 1px solid #eee; padding: 6px 4px; vertical-align: top; }}
td:first-child {{ color: #999; font-size: 12px; }}
td.en {{ font-weight: bold; overflow-wrap: anywhere; }}
td.th {{ font-size: 17px; }}
.hide-ja td.ja, .hide-th td.th {{ color: transparent; background: #f3f4f6; }}
.hide-ja td.ja:active, .hide-th td.th:active {{ color: inherit; }}
</style>
</head>
<body>
<p><a href="../index.html">← 目次</a></p>
<h1>NGSL 英日タイ 単語{n}</h1>
<p style="font-size:13px;color:#666">頻度順の英単語{n}語（冠詞など、タイ語学習に不要な17語を除外。番号は元のNGSL順位）。日本語・タイ語はAI作成の初稿（未校閲）。</p>
<div class="bar">
  <input type="search" id="q" placeholder="検索（英・日・タイ）">
  <div class="row">
    <select id="range"><option value="">すべて</option>{opts}</select>
    <label><input type="checkbox" id="hja">日本語を隠す</label>
    <label><input type="checkbox" id="hth">タイ語を隠す</label>
    <span id="count"></span>
  </div>
</div>
<table><colgroup><col class="n"><col class="e"><col><col></colgroup><tbody id="tb">
{chr(10).join(trs)}
</tbody></table>
<p style="font-size:12px;color:#666">出典: New General Service List 1.2 (Browne, Culligan, Phillips) / CC BY-SA 4.0。日本語・タイ語訳を追加した改変版。</p>
<script>
const rows = [...document.querySelectorAll('#tb tr')];
const texts = rows.map(r => r.textContent.toLowerCase());
const q = document.getElementById('q'), range = document.getElementById('range');
function apply() {{
  const s = q.value.trim().toLowerCase();
  const [a, b] = range.value ? range.value.split('-').map(Number) : [1, 1e9];
  let c = 0;
  rows.forEach((r, i) => {{
    const k = +r.dataset.r;
    const ok = k >= a && k <= b && (!s || texts[i].includes(s));
    r.hidden = !ok; if (ok) c++;
  }});
  document.getElementById('count').textContent = c + '語';
}}
q.addEventListener('input', apply);
range.addEventListener('change', apply);
for (const [id, cls] of [['hja', 'hide-ja'], ['hth', 'hide-th']])
  document.getElementById(id).addEventListener('change', e => document.body.classList.toggle(cls, e.target.checked));
apply();
</script>
</body>
</html>
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    print(f"{OUT} を生成しました")


if __name__ == "__main__":
    main()
