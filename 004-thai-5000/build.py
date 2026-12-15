#!/usr/bin/env python3
"""AIの注釈(data/ann/*.json)＋頻度(words_base.csv)＋読み → 単語リスト words.csv と docs/004-thai-5000/ を作る。

python3 004-thai-5000/build.py && python3 site/build_site.py
- keep=false（単語の切れ端・人名）や DROP の語を外し、上位5000語に番号をつけ直す
- 読み: AIが直した読み(read)があればそれ、無ければ tltk の読み
- 音声: docs/004-thai-5000/audio/NNNN.mp3 がある番号だけ再生ボタンが出る
"""
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "docs" / "004-thai-5000"
sys.path.insert(0, str(ROOT / "site"))
from common import foot, head  # noqa: E402

sys.path.insert(0, str(HERE))
from annotate import CATS  # noqa: E402

N = 5000
# 手で外す語（AIが keep=true にしたが単語帳に入れたくないもの）: 語 → 理由
DROP = {
}
# 手で直す訳・読み: 語 → {キー: 値}
FIX = {
    "เป็นต้นไป": {"pos": "副詞"},
    "ชั่วขณะ": {"pos": "名詞"},
}
COLS = ["rank", "thai", "reading", "pos", "ja", "theme", "note", "example_th", "example_ja", "per_million", "orig_rank"]


def load():
    base = list(csv.DictReader(open(HERE / "words_base.csv", encoding="utf-8")))
    reads = json.loads((HERE / "data" / "readings.json").read_text(encoding="utf-8"))
    ann = {}
    for f in sorted((HERE / "data" / "ann").glob("*.json")):
        for a in json.loads(f.read_text(encoding="utf-8")):
            ann[a["th"]] = a
    rows, dropped = [], []
    for b in base:
        w = b["thai"]
        a = ann.get(w)
        if a is None:
            continue
        a = {**a, **FIX.get(w, {})}
        if not a.get("keep") or w in DROP:
            dropped.append((b["rank"], w, DROP.get(w, "AI: 単語でない/人名")))
            continue
        cat = a.get("cat") if a.get("cat") in CATS else "その他"
        rows.append({
            "thai": w, "reading": (a.get("read") or reads.get(w) or "").strip(), "pos": a.get("pos", ""),
            "ja": a.get("ja", ""), "theme": cat, "note": a.get("note", ""),
            "example_th": a.get("ex_th", ""), "example_ja": a.get("ex_ja", ""),
            "per_million": b["tnc_pm"], "orig_rank": b["rank"]})
        if len(rows) == N:
            break
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows, dropped


def main():
    rows, dropped = load()
    with open(HERE / "words.csv", "w", newline="", encoding="utf-8") as fp:
        cw = csv.DictWriter(fp, COLS)
        cw.writeheader()
        cw.writerows(rows)
    with open(HERE / "dropped.csv", "w", newline="", encoding="utf-8") as fp:
        cw = csv.writer(fp)
        cw.writerow(["orig_rank", "thai", "reason"])
        cw.writerows(dropped)
    print(f"words.csv {len(rows)}語（外した語 {len(dropped)}）")

    OUT.mkdir(parents=True, exist_ok=True)
    audio = sorted(int(p.stem) for p in (OUT / "audio").glob("*.mp3")) if (OUT / "audio").exists() else []
    exa = sorted(int(p.stem) for p in (OUT / "audio" / "ex").glob("*.mp3")) if (OUT / "audio" / "ex").exists() else []
    data = {"cats": CATS, "audio": audio, "exaudio": exa,
            "w": [[r["thai"], r["reading"], r["ja"], r["pos"], CATS.index(r["theme"]), r["note"],
                   r["example_th"], r["example_ja"], round(float(r["per_million"]), 2)] for r in rows]}
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (OUT / "words.json").write_text(js, encoding="utf-8")
    for f in ("w4.js", "w4.css"):
        shutil.copyfile(HERE / f, OUT / f)
    v = lambda b: hashlib.sha1(b).hexdigest()[:8]  # 直したら古いキャッシュを使わせない
    vj, vc, vd = v((HERE / "w4.js").read_bytes()), v((HERE / "w4.css").read_bytes()), v(js.encode())
    page = head("004 タイ語 頻出5000語 単語帳").replace(
        "</head>", f'<link rel="stylesheet" href="w4.css?v={vc}">\n<script src="w4.js?v={vj}" defer></script>\n</head>')
    page += f"""<p class="back"><a href="../index.html">‹ 目次</a></p>
<h1>タイ語 頻出5000語</h1>
<p class="lead">よく使われる順に5000語。毎日少しずつ「覚えた」を増やす単語帳です。</p>
<nav class="w4-tabs"><button data-t="today" class="on">今日</button><button data-t="list">単語リスト</button><button data-t="stats">進み具合</button></nav>
<div id="w4" data-src="words.json?v={vd}">
<section class="w4-pane" id="w4-today"><p class="w4-sm">読み込み中…</p></section>
<section class="w4-pane" id="w4-list" hidden></section>
<section class="w4-pane" id="w4-stats" hidden></section>
</div>
<p class="credit">語の順番: Thai National Corpus・OSCAR・Thai Textbook Corpus の単語頻度（PyThaiNLP 収録, CC0）から集計。
参考: チュラロンコン大学 Thai National Corpus 頻出5000語リスト。日本語訳・例文・読みの直しは AI（Gemini）で作成、読みの下書きは TLTK。まちがいがあるかもしれません。</p>
""" + foot()
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print("docs/004-thai-5000/ を作りました（音声", len(audio), "語・例文", len(exa), "）")


if __name__ == "__main__":
    main()
