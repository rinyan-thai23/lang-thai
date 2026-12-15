"""コラム01用: 母音の形ごとの出現率（TNC 上位5000語・使用回数で重み）→ data/vowel_freq.json。
音節は tltk の syl_segment で区切り、母音の形はつづりから判定（目安）。"""
import re, json, warnings; warnings.filterwarnings("ignore")
from collections import Counter
import tltk
from pythainlp.corpus import tnc
ws=[(w,f) for w,f in tnc.word_freqs() if re.fullmatch(r"[฀-๿]+", w)]
ws.sort(key=lambda x:-x[1]); ws=ws[:5000]
CONS=set(chr(c) for c in range(0x0E01,0x0E2F))-set("ฤฦ")
def form(s):
    s=re.sub(r".์","",s)            # ์ で消える字
    s=re.sub("[่-๋]","",s)    # 声調記号
    has=lambda *cs: all(c in s for c in cs)
    if 'เ' in s:
        if has('ี','ย'): return 'เ◌ีย'
        if 'ื' in s: return 'เ◌ือ'
        if has('า','ะ'): return 'เ◌าะ'
        if 'า' in s: return 'เ◌า'
        if 'ิ' in s or s.endswith('อ') or 'อะ' in s: return 'เ◌อ'
        if '็' in s: return 'เ◌็'
        if 'ะ' in s: return 'เ◌ะ'
        return 'เ◌'
    if 'แ' in s:
        if '็' in s: return 'แ◌็'
        if 'ะ' in s: return 'แ◌ะ'
        return 'แ◌'
    if 'โ' in s: return 'โ◌ะ' if 'ะ' in s else 'โ◌'
    if 'ไ' in s: return 'ไ◌'
    if 'ใ' in s: return 'ใ◌'
    if 'ำ' in s: return '◌ำ'
    if 'ั' in s: return '◌ัว' if 'ว' in s[s.index('ั'):] else '◌ั'
    for v,n in [('า','◌า'),('ี','◌ี'),('ิ','◌ิ'),('ื','◌ือ'),('ึ','◌ึ'),('ุ','◌ุ'),('ู','◌ู'),('ะ','◌ะ'),('ฤ','ฤ'),('็','◌็')]:
        if v in s: return n
    if 'อ' in s[1:]: return '◌อ'
    if len(s)>=3 and 'ว' in s[1:-1]: return '◌ัว'   # ขวด สวย（ัว の閉じた形）
    return '（書かれない）'
c=Counter(); ex={}
for w,f in ws:
    for syl in tltk.nlp.syl_segment(w).replace('<s/>','').split('~'):
        if not any(ch in CONS for ch in syl): continue
        k=form(syl); c[k]+=f
        ex.setdefault(k,Counter())[w]+=f
tot=sum(c.values())
res=[(k,100*v/tot,[w for w,_ in ex[k].most_common(4)]) for k,v in c.most_common()]
for r in res: print(r[0], round(r[1],2), r[2])
json.dump(res,open(__import__('pathlib').Path(__file__).resolve().parent.parent/'data'/'vowel_freq.json','w'),ensure_ascii=False,indent=0)
