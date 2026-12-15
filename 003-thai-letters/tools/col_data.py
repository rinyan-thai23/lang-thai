"""コラム03〜05用のデータ（TNC 上位5000語、使用回数で重みづけ）→ data/col03.json, data/col04.json
python3 003-thai-letters/tools/col_data.py
"""
import json, re, sys, warnings
from collections import Counter, defaultdict
from pathlib import Path
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
sys.argv = sys.argv[:1]
sys.path.insert(0, str(HERE.parent))
import tltk
from pythainlp.corpus import tnc
from letters import LETTERS

ws = [(w, f) for w, f in tnc.word_freqs() if re.fullmatch(r"[฀-๿]+", w)]
ws.sort(key=lambda x: -x[1])
allw, ws = ws, ws[:5000]
CONS = set(chr(c) for c in range(0x0E01, 0x0E2F)) - set("ฤฦ")
CLS = {l[0]: l[1] for l in LETTERS}

# ── 03 まれ字：どの単語で出るか ──
c03 = {}
for ch in "ฉฐฟฝฎฏฒฮฑฆฬฃฅฌ":
    top = [(w, f) for w, f in ws if ch in w]
    full = [(w, f) for w, f in allw if ch in w]
    c03[ch] = {"n5000": len(top), "nall": len(full), "top": [w for w, _ in top[:12]], "topall": [w for w, _ in full[:12]]}

# ── 04 声調記号・声調 ──
MK = {"่": "◌่", "้": "◌้", "๊": "◌๊", "๋": "◌๋"}
mark, tone, tone_unm, mark_ex = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
cls_mark = defaultdict(Counter)
for w, f in ws:
    syls = [x for x in tltk.nlp.syl_segment(w).replace("<s/>", "").split("~") if any(c in CONS for c in x)]
    ipa = tltk.nlp.th2ipa(w).replace("<s/>", "").strip()
    tones = [int(t) for t in re.findall(r"([1-5])(?=\.|\s|$)", ipa)]
    for t in tones:
        tone[t] += f
    for s in syls:
        m = next((MK[c] for c in s if c in MK), "なし")
        mark[m] += f
        mark_ex[m][w] += f
        first = next(c for c in s if c in CONS)
        if first in "หอ" and len([c for c in s if c in CONS]) > 1 and s.index(first) < len(s) - 1:
            nxt = next((c for c in s[s.index(first) + 1:] if c in CONS), None)
            if nxt and CLS.get(nxt) == "low" and nxt in "งญนมยรลว":
                first = first  # ห/อ 先行：高/中として数える
        cls_mark[CLS.get(first, "?")][m] += f
    if len(syls) == len(tones):
        for s, t in zip(syls, tones):
            if not any(c in MK for c in s):
                tone_unm[next(c for c in s if c in CONS) and CLS.get(next(c for c in s if c in CONS), "?")][t] += f
tm = sum(mark.values()); tt = sum(tone.values())
c04 = {
    "mark": [(k, round(v / tm * 100, 2), [w for w, _ in mark_ex[k].most_common(8)]) for k, v in mark.most_common()],
    "tone": [(k, round(v / tt * 100, 1)) for k, v in sorted(tone.items())],
    "cls_mark": {c: [(k, round(v / sum(cm.values()) * 100, 1)) for k, v in cm.most_common()] for c, cm in cls_mark.items()},
    "unmarked_tone": {c: [(k, round(v / sum(cm.values()) * 100, 1)) for k, v in sorted(cm.items())] for c, cm in tone_unm.items()},
}
out = HERE.parent / "data"
json.dump(c03, open(out / "col03.json", "w"), ensure_ascii=False, indent=0)
json.dump(c04, open(out / "col04.json", "w"), ensure_ascii=False, indent=0)
print(json.dumps(c04, ensure_ascii=False)[:3000])
