"""単語の「合体アニメ」用データ：単語を 子音・母音・声調記号 のカードに分け、色分け用の mask を作る。

cards: [{"t": 表示, "k": c|v|t|x}]  （c=子音 金 / v=母音 藍 / t=声調記号 ピンク / x=読まない字 灰）
mask : 単語の1文字ずつの種類（letters.js が合体後の単語を色分けするのに使う）
"""
import re
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
_src = (HERE / "tools" / "vowel_freq.py").read_text(encoding="utf-8")
_ns = {"re": re}
exec(_src[_src.index("def form"):_src.index("c=Counter(); ex={}")], _ns)
form = _ns["form"]

CONS = set(chr(c) for c in range(0x0E01, 0x0E2F)) - set("ฤฦ")
LEAD = set("เแโไใ")
VOW = set("ะัาำิีึืุูๅ็")
TONE = set("่้๊๋")
COMB = set("ัิีึืุู็่้๊๋์ํ")
CL2 = {"ร", "ล", "ว"}
CL1 = set("กขคปพผตบ")


def syllables(w):
    sys.argv = sys.argv[:1]
    import tltk
    return [x for x in tltk.nlp.syl_segment(w).replace("<s/>", "").split("~") if any(c in CONS for c in x)]


def syl_parts(s):
    n = len(s)
    k = ["c"] * n
    for i, ch in enumerate(s):
        if ch in LEAD or ch in VOW:
            k[i] = "v"
        elif ch in TONE:
            k[i] = "t"
        elif ch == "์":
            k[i] = "x"
            if i > 0:
                k[i - 1] = "x"
    v = form(s)
    for ch in "อยว":   # 母音の一部の อ ย ว
        if ch in v and ch in s[1:]:
            k[s.rindex(ch)] = "v"
    # カード：はじめの子音 → 母音 → 声調記号 → 終わりの子音 → 読まない字
    cons_i = [i for i in range(n) if k[i] == "c"]
    post = [i for i in range(n) if k[i] == "v" and s[i] not in LEAD]
    if post:
        ini = [i for i in cons_i if i < post[0]]
    else:
        ini = cons_i[:1]
        if len(cons_i) > 1 and ((s[cons_i[0]] in CL1 and s[cons_i[1]] in CL2) or
                                (s[cons_i[0]] in "หอ" and cons_i[1] == cons_i[0] + 1 and len(cons_i) > 2)):
            ini = cons_i[:2]
    fin = [i for i in cons_i if i not in ini]
    cards = [{"t": s[i], "k": "c"} for i in ini]
    vi = [i for i in range(n) if k[i] == "v"]
    if vi:
        lead = "".join(s[i] for i in vi if s[i] in LEAD)
        rest = "".join(s[i] for i in vi if s[i] not in LEAD)
        cards.append({"t": lead + "◌" + rest, "k": "v"})
    cards += [{"t": "◌" + s[i], "k": "t"} for i in range(n) if k[i] == "t"]
    cards += [{"t": s[i], "k": "c"} for i in fin]
    xs = "".join(s[i] for i in range(n) if k[i] == "x")
    if xs:
        cards.append({"t": xs if xs[0] != "์" else "◌" + xs, "k": "x"})
    return cards, "".join(k)


def word_cards(w):
    cards, mask = [], ""
    syls = syllables(w)
    if "".join(syls) != w:
        syls = [w]
    for j, s in enumerate(syls):
        c, m = syl_parts(s)
        if j:
            cards.append({"t": "|", "k": "sep"})
        cards += c
        mask += m
    return cards, mask


if __name__ == "__main__":
    import json
    for w in sys.argv[1:] or ["ที่", "การ", "เป็น", "ของ", "และ", "คน", "แล้ว", "อยู่", "หรือ", "อย่าง", "ต้อง",
                              "ด้วย", "ขึ้น", "เขา", "ความ", "ก็", "สวัสดี", "จันทร์"]:
        c, m = word_cards(w)
        print(w, m, " + ".join(x["t"] for x in c))
