"""コラム02用: 字（子音・母音の形・声調記号）を1つずつ覚えていくと、何％読めるか。
TNC 上位5000語（使用回数で重み）。音節は tltk、母音の形は vowel_freq.form で判定。→ data/coverage.json
"""
import json, re, sys, warnings
from collections import Counter
from pathlib import Path
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
sys.argv = [sys.argv[0]]
import tltk
from pythainlp.corpus import tnc
src = (HERE / "vowel_freq.py").read_text(encoding="utf-8")
ns = {}
exec(src.split("c=Counter(); ex={}")[0].split("ws=[(w,f)")[0] + "\n" + src[src.index("def form"):src.index("c=Counter(); ex={}")], ns)
form = ns["form"]
CONS = set(chr(c) for c in range(0x0E01, 0x0E2F)) - set("ฤฦ")
MARKS = {"่": "◌่", "้": "◌้", "๊": "◌๊", "๋": "◌๋", "์": "◌์"}

ws = [(w, f) for w, f in tnc.word_freqs() if re.fullmatch(r"[฀-๿]+", w)]
ws.sort(key=lambda x: -x[1]); ws = ws[:5000]


def symbols(syl):
    v = form(syl)
    s = syl
    for ch in "อยว":   # 母音の一部として使われる อ ย ว は子音として数えない
        if ch in v and ch in s[1:]:
            i = s.rindex(ch); s = s[:i] + s[i + 1:]
    out = {v} | {c for c in s if c in CONS} | {MARKS[c] for c in syl if c in MARKS}
    return frozenset(out)


syl_w = Counter(); word_syms = []
for w, f in ws:
    syls = [x for x in tltk.nlp.syl_segment(w).replace("<s/>", "").split("~") if any(c in CONS for c in x)]
    if not syls: continue
    sy = [symbols(x) for x in syls]
    for x, s in zip(syls, sy):
        syl_w[(x, s)] += f
    word_syms.append((w, f, frozenset().union(*sy)))
tot_s = sum(syl_w.values()); tot_w = sum(f for _, f, _ in word_syms)
sym_freq = Counter()
for (x, s), f in syl_w.items():
    for y in s: sym_freq[y] += f
# 覚える順番 = 音節に出てくる回数の多い順（子音・母音の形・声調記号をまぜたランキング）
known = set(); steps = []
syl_items = [(s, f) for (x, s), f in syl_w.items()]
for best, _ in sym_freq.most_common():
    known.add(best)
    cs = sum(f for s, f in syl_items if s <= known) / tot_s * 100
    cw = sum(f for _, f, s in word_syms if s <= known) / tot_w * 100
    steps.append((best, round(cs, 1), round(cw, 1), round(sym_freq[best] / tot_s * 100, 1)))
    print(len(steps), best, round(cs, 1), round(cw, 1), flush=True)
packs = {}
SC = set("นรอกงม"); AC = set("ยวดทลหตคบสปจข")
SV = {"◌า", "◌ั", "◌ี", "（書かれない）", "◌อ", "ไ◌", "◌ะ", "◌ิ", "ใ◌"}
TM = {"◌่", "◌้"}
for name, k in [("必須子音6＋必須母音9", SC | SV), ("＋声調記号2", SC | SV | TM),
                ("＋よく出る子音13", SC | AC | SV | TM)]:
    packs[name] = (len(k), round(sum(f for s, f in syl_items if s <= k) / tot_s * 100, 1),
                   round(sum(f for _, f, s in word_syms if s <= k) / tot_w * 100, 1))
print(packs)
sc = Counter()
for (x, s), f in syl_w.items(): sc[x] += f
top_syl = [(x, round(f / tot_s * 100, 2)) for x, f in sc.most_common(60)]
top_word = [(w, round(f / tot_w * 100, 2), sorted(s)) for w, f, s in sorted(word_syms, key=lambda t: -t[1])[:300]]
json.dump({"steps": steps, "top_syl": top_syl, "top_word": top_word, "packs": packs}, open(HERE.parent / "data" / "coverage.json", "w"), ensure_ascii=False, indent=0)
