#!/usr/bin/env python3
"""タイ語 頻出5000語リストを作る（オープンデータだけで）。

python3 004-thai-5000/make_list.py  → words_base.csv (rank,thai,score,tnc_pm,ttc_pm,oscar_pm)

使うデータ（どれも PyThaiNLP 経由、ライセンスは README）
- TNC  : Thai National Corpus の単語頻度（tnc_freq.txt, CC0）… 重み 0.5
- OSCAR: Web文章（OSCAR）の単語頻度（PyThaiNLP corpus oscar_icu, CC0）… 重み 0.3
- TTC  : Thai Textbook Corpus の単語頻度（ttc_freq.txt, CC0）… 重み 0.2
スコア = 各コーパスの「100万語あたり回数」の log を重みづけ平均。
  コーパスごとに単語の区切り方がちがう（OSCAR は ผลงาน を ผล+งาน に切る等）ので、
  その語が無いコーパスは「0回」とせず、計算から外す（ある所だけで平均）。
残す条件: タイ文字だけ／辞書（PyThaiNLP 単語リスト or 王立学術院辞典の見出し）にある／
人名リストだけにある語（辞書に無い名前）は外す／ๆ ฯ を含む語は外す。
"""
import csv
import math
import re
from pathlib import Path

from pythainlp.corpus import oscar, tnc, ttc
from pythainlp.corpus.common import (thai_family_names, thai_female_names, thai_male_names,
                                     thai_orst_words, thai_words)

HERE = Path(__file__).resolve().parent
N = 6000  # 5000より多めに取る。AIが「単語でない・固有名詞」とした語を外して上位5000にする
W = {"tnc": 0.5, "oscar": 0.3, "ttc": 0.2}
FLOOR = 0.01
TH = re.compile(r"[ก-ฮะ-ฺเ-์]+")  # ๆ ฯ ๏ 数字 を除くタイ文字
# 手で外す語（コーパス由来のゴミ・略語の切れ端など）。理由を書いて足す
DROP = {
}


def per_million(pairs):
    pairs = [(w, f) for w, f in pairs if TH.fullmatch(w)]
    tot = sum(f for _, f in pairs)
    d = {}
    for w, f in pairs:
        d[w] = d.get(w, 0) + f * 1e6 / tot
    return d


def main():
    src = {"tnc": per_million(tnc.word_freqs()), "oscar": per_million(oscar.word_freqs()),
           "ttc": per_million(ttc.word_freqs())}
    dic = set(thai_words()) | set(thai_orst_words())
    names = (set(thai_female_names()) | set(thai_male_names()) | set(thai_family_names())) - set(thai_orst_words())
    rows = []
    for w in src["tnc"]:
        if w not in dic or w in names or w in DROP:
            continue
        have = [k for k in W if src[k].get(w, 0) >= FLOOR]
        sc = sum(W[k] * math.log10(src[k][w]) for k in have) / sum(W[k] for k in have)
        rows.append((w, sc, *(src[k].get(w, 0) for k in ("tnc", "ttc", "oscar"))))
    rows.sort(key=lambda r: -r[1])
    with open(HERE / "words_base.csv", "w", newline="", encoding="utf-8") as fp:
        cw = csv.writer(fp)
        cw.writerow(["rank", "thai", "score", "tnc_pm", "ttc_pm", "oscar_pm"])
        for i, (w, sc, a, b, c) in enumerate(rows[:N], 1):
            cw.writerow([i, w, f"{sc:.3f}", f"{a:.2f}", f"{b:.2f}", f"{c:.2f}"])
    print("candidates", len(rows), "→", N)


if __name__ == "__main__":
    main()
