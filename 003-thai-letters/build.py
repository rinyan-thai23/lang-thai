#!/usr/bin/env python3
"""003 タイ文字（子音44字）のページを作る。

  lessons/NN.txt  … 子音ごとの単語（LEVEL 8〜13）。手で書く
  letters.py      … 子音の順番・クラス・音・名前
  roman.py        … 読み（自動。lessons で上書き可）

LEVEL 1〜7（母音・声調の練習）と LEVEL 14（眺める復習）は自動で作る。
使い方: python3 003-thai-letters/build.py  → docs/003-thai-letters/ と output/all_items.tsv
その後 python3 site/build_site.py で目次と sw.js を更新。
"""
import html
import json
import shutil
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(HERE))

from common import foot, head  # noqa: E402
from letters import CLASS_JA, LETTERS  # noqa: E402
from freq import FREQ, RANKS, rank  # noqa: E402
import roman  # noqa: E402

OUT = ROOT / "docs" / "003-thai-letters"
E = html.escape

LEVELS = {
    1: ("文字を知る", "形・名前・音・グループを知ります。"),
    2: ("母音を組み合わせる", "長い母音と組み合わせて読んでみます。"),
    3: ("長い母音・短い母音", "同じ母音でも、長い・短いで別の音になります。"),
    4: ("二重母音を読む", "2つの母音がつながった音です。"),
    5: ("特別な母音を読む", "形は特別ですが、よく出てくる母音です。"),
    6: ("声調に慣れる", ""),
    7: ("前の文字と並べて読む", "これまでの文字と同じ母音で並べました。左から順に読んでみましょう。"),
    8: ("習った文字だけで読める単語", "ここまでに習った子音だけでできている単語です。"),
    9: ("末子音のある単語", "最後に子音がついた単語です。"),
    10: ("日常でよく見かける単語", "母音・末子音・声調の組み合わせに慣れていきます。"),
    11: ("少し長い単語", "難しい単語ではなく、ふだん耳にする言葉です。"),
    12: ("同じ単語をくり返す", "覚えた単語に、1つずつ言葉を足していきます。"),
    13: ("文を少しずつ伸ばす", "いきなり文を覚えず、知っている言葉に少しずつ足していきます。"),
    14: ("眺めるだけの復習", "覚えようとしなくてOK。読めるものだけ読んでいきます。前の文字のページで出た言葉もまざっています。"),
}

# 開音節（末子音なし）の母音。X に子音が入る。(形, 読み, 長さ)
LONG = [("Xา", "aa"), ("Xี", "ii"), ("Xือ", "ɯɯ"), ("Xู", "uu"), ("เX", "ee"), ("แX", "ɛɛ"), ("โX", "oo"), ("Xอ", "ɔɔ"), ("เXอ", "əə")]
PAIRS = [("Xะ", "a", "Xา", "aa"), ("Xิ", "i", "Xี", "ii"), ("Xึ", "ɯ", "Xือ", "ɯɯ"), ("Xุ", "u", "Xู", "uu"),
         ("เXะ", "e", "เX", "ee"), ("แXะ", "ɛ", "แX", "ɛɛ"), ("โXะ", "o", "โX", "oo"), ("เXาะ", "ɔ", "Xอ", "ɔɔ")]
DIPH = [("เXีย", "ia"), ("เXือ", "ɯa"), ("Xัว", "ua")]
SPECIAL = [("Xำ", "am"), ("ไX", "ai"), ("ใX", "ai"), ("เXา", "aw")]
TONE_JA = {"M": "平声（ふつう）", "L": "低声（低く平ら）", "F": "下声（上げて下げる）", "H": "高声（高く）", "R": "上声（下げて上げる）"}
MARK = {"M": "", "L": "̀", "F": "̂", "H": "́", "R": "̌"}
CONS = set(chr(c) for c in range(0x0E01, 0x0E2F)) - {"ฤ", "ฦ"}
COMBINING = set("ัิีึืฺุู็่้๊๋์ํ๎")


def rom(init: str, vowel: str, tone: str) -> str:
    init = "" if init == "ʔ" else init
    m = re.search("[aeiouɛɔɯə]", vowel)
    v = vowel[:m.end()] + MARK[tone] + vowel[m.end():]
    return unicodedata.normalize("NFC", init + v)


def base_tone(cls: str, live: bool, short: bool = False) -> str:
    if live:
        return "R" if cls == "high" else "M"
    if cls == "low":
        return "H" if short else "F"
    return "L"


def syl(ch: str, pat: str) -> str:
    return pat.replace("X", ch)


# ── 単語データ ──
def parse(path: Path) -> list:
    """lessons/NN.txt → [{"lv":8, "title":..., "items":[...]}]。L12 は見出し単語ごとに1ブロック。"""
    blocks = []
    if not path.exists():
        return blocks
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("?"):
            blocks[-1]["hint"] = line[1:].strip()
            continue
        m = re.match(r"^L(\d+)\s*(.*)$", line)
        if m:
            lv, rest = int(m.group(1)), m.group(2)
            blk = {"lv": lv, "items": [], "head": None}
            if rest:
                blk["head"] = item(rest)
            blocks.append(blk)
            continue
        blocks[-1]["items"].append(item(line))
    return blocks


def item(line: str) -> dict:
    p = [x.strip() for x in line.split("|")]
    th_sp = p[0]
    return {"th": th_sp.replace(" ", ""), "sp": th_sp, "ja": p[1] if len(p) > 1 else "",
            "rd": p[2] if len(p) > 2 and p[2] else roman.phrase(th_sp)}


# ── 表示 ──
def mark(th: str, learned: set, focus: str) -> str:
    """習った子音は濃く、今の子音は色付き、まだの子音は薄く。母音記号は前の子音とまとめる。"""
    out, i = [], 0
    while i < len(th):
        j = i + 1
        while j < len(th) and th[j] in COMBINING:
            j += 1
        chunk, c = th[i:j], th[i]
        if c == focus:
            out.append(f'<b class="f">{E(chunk)}</b>')
        elif c in CONS and c not in learned and c != "อ":  # อ は母音（ือ ออ）としても出るので薄くしない
            out.append(f'<span class="u">{E(chunk)}</span>')
        else:
            out.append(E(chunk))
        i = j
    return "".join(out)


def known_ratio(texts, learned) -> int:
    cs = [c for t in texts for c in t if c in CONS]
    return round(100 * sum(c in learned for c in cs) / len(cs)) if cs else 100


AMAP = {}  # このページの音声: タイ語 → "audio/NN/xxx.mp3"


def snd(th: str) -> str:
    a = AMAP.get(th)
    return f' data-a="{E(a)}"' if a else ""


def tile(th: str, rd: str, ja: str, learned, focus, big=False) -> str:
    return (f'<div class="tl{" big" if big else ""}{" snd" if th in AMAP else ""}"{snd(th)}><span class="t" lang="th">{mark(th, learned, focus)}</span>'
            f'<span class="rd">{E(rd)}</span>{f"<span class=ja>{E(ja)}</span>" if ja else ""}</div>')


def row(it, learned, focus) -> str:
    return (f'<div class="wr{" snd" if it["th"] in AMAP else ""}"{snd(it["th"])}><span class="t" lang="th">{mark(it["th"], learned, focus)}</span>'
            f'<span class="rd">{E(it["rd"])}</span><span class="ja">{E(it["ja"])}</span></div>')


def level(n: int, body: str, extra: str = "") -> str:
    t, d = LEVELS[n]
    d = extra or d
    return (f'<section class="lvl" id="lv{n}"><h2><span class="no">LEVEL {n}</span>{E(t)}</h2>'
            f'{f"<p class=hint>{d}</p>" if d else ""}{body}</section>')


def drills(idx: int, learned: set) -> list:
    ch, cls, ini, fin, name, name_ja, kind, note = LETTERS[idx]
    focus = ch
    learned = learned | {ch}
    secs = []
    # LEVEL 1
    nm_rd = roman.word(name)
    letter_rd = rom(ini, "ɔɔ", "R" if cls == "high" else "M")
    fin_txt = f"<b>{E(fin)}</b>" if fin else "なし（最後には来ない）"
    cls_txt = {"mid": "中子音：声調記号なしだと、ふつうの高さ（平声）。記号が4つ全部使える。",
               "high": "高子音：声調記号なしだと、下げて上げる音（上声）になりやすい。",
               "low": "低子音：声調記号なしだと、ふつうの高さ（平声）。でも記号の意味が中・高子音と1段ずれる。"}[cls]
    secs.append(level(1, f"""<div class="hero"><div class="big" lang="th">{E(ch)}</div>
<div class="meta"><div class="nm"><span lang="th">{E(syl(ch, "Xอ"))} {E(name)}</span></div>
<div class="rd">{E(letter_rd)} {E(nm_rd)}</div><div class="ja">名前の単語：{E(name_ja)}</div>
<div class="tags"><span class="cls {cls}">{CLASS_JA[cls]}</span><span>頭の音 <b>{E(ini if ini != "ʔ" else "なし")}</b></span><span>最後の音 {fin_txt}</span></div></div></div>
<p class="memo">{E(note)}</p><p class="memo sub">{cls_txt}</p>"""))
    if kind == "old":
        return secs

    def tiles(lst):
        return '<div class="grid">' + "".join(tile(*x, learned, focus) for x in lst) + "</div>"

    # LEVEL 2
    lst = [(syl(ch, p), rom(ini, v, base_tone(cls, True)), "") for p, v in LONG[:7]]
    secs.append(level(2, tiles(lst)))
    if kind == "full":
        # LEVEL 3
        body = '<div class="pairs">'
        for sp, sv, lp, lv in PAIRS:
            body += (f'<div class="pr">{tile(syl(ch, sp), rom(ini, sv, base_tone(cls, False, True)), "短", learned, focus)}'
                     f'{tile(syl(ch, lp), rom(ini, lv, base_tone(cls, True)), "長", learned, focus)}</div>')
        body += "</div>"
        extra = ""
        if cls == "low":
            extra = "短い母音で終わると、低子音は高い音（高声）になります。"
        else:
            extra = "短い母音で終わると、声調は低く（低声）なります。"
        secs.append(level(3, body, LEVELS[3][1] + extra))
        # LEVEL 4, 5
        secs.append(level(4, tiles([(syl(ch, p), rom(ini, v, base_tone(cls, True)), "") for p, v in DIPH])))
        secs.append(level(5, tiles([(syl(ch, p), rom(ini, v, base_tone(cls, True)), "") for p, v in SPECIAL]),
                          "ไ と ใ は同じ音。ำ は「アム」、เ–า は「アウ」。"))
    # LEVEL 6 声調
    if cls == "mid":
        seq = [("", "M"), ("่", "L"), ("้", "F"), ("๊", "H"), ("๋", "R")]
        expl = "中子音は声調記号が4つ全部使えて、5つの声調がそろいます。"
    elif cls == "high":
        seq = [("", "R"), ("่", "L"), ("้", "F")]
        expl = "高子音は記号なしで上声。使う記号は ่ と ้ の2つだけ。"
    else:
        seq = [("", "M"), ("่", "F"), ("้", "H")]
        expl = "低子音は同じ記号でも1段ずれます：่ → 下声、้ → 高声。中子音と比べてみましょう。"
    lst = [(ch + mk + "า", rom(ini, "aa", t), TONE_JA[t]) for mk, t in seq]
    secs.append(level(6, tiles(lst), expl))
    # LEVEL 7 前の文字と並べる
    if kind == "full" and idx > 0:
        prev = LETTERS[max(0, idx - 5):idx + 1]
        body = '<div class="cmp">'
        for p, v in [("Xา", "aa"), ("Xี", "ii"), ("Xู", "uu"), ("โX", "oo"), ("แX", "ɛɛ")]:
            body += '<div class="grid">' + "".join(
                tile(syl(c[0], p), rom(c[2], v, base_tone(c[1], True)), "", learned, focus) for c in prev) + "</div>"
        body += "</div>"
        secs.append(level(7, body))
    return secs


def combo(idx: int) -> str:
    """音声に合わせて「子音 ＋ 母音 ＝ 音節」が合体するアニメ（音声があるページだけ）。"""
    ch, cls, ini, fin, name, name_ja, kind, note = LETTERS[idx]
    seq = []

    def add(lab, c, v, s_, rd):
        seq.append({"lab": lab, "c": c, "v": v, "s": s_, "rd": rd, "a": AMAP.get(s_, "")})
    for p, v in LONG[:7]:
        add("母音（長い）", ch, p.replace("X", "◌"), syl(ch, p), rom(ini, v, base_tone(cls, True)))
    for sp, sv, lp, lv in PAIRS:
        add("短い母音", ch, sp.replace("X", "◌"), syl(ch, sp), rom(ini, sv, base_tone(cls, False, True)))
        add("長い母音", ch, lp.replace("X", "◌"), syl(ch, lp), rom(ini, lv, base_tone(cls, True)))
    for p, v in DIPH:
        add("二重母音", ch, p.replace("X", "◌"), syl(ch, p), rom(ini, v, base_tone(cls, True)))
    for p, v in SPECIAL:
        add("特別な母音", ch, p.replace("X", "◌"), syl(ch, p), rom(ini, v, base_tone(cls, True)))
    marks = {"mid": [("่", "L"), ("้", "F"), ("๊", "H"), ("๋", "R")], "high": [("่", "L"), ("้", "F")],
             "low": [("่", "F"), ("้", "H")]}[cls]
    for mk, t in marks:
        add("声調", ch + "า", "◌" + mk, ch + mk + "า", rom(ini, "aa", t) + "  " + TONE_JA[t].split("（")[0])
    seq = [x for x in seq if x["a"]]
    if not seq:
        return ""
    data = json.dumps(seq, ensure_ascii=False).replace("</", "<\\/")
    return f"""<section class="lvl" id="combo"><h2><span class="no">LISTEN</span>音と文字の合体</h2>
<p class="hint"><b class="kc">子音</b> と <b class="kv">母音</b>（<b class="kt">声調記号</b>）が、音に合わせてくっつきます。▶ を押したら、あとは眺めて聞くだけ。「⛶ 大きく」で画面いっぱいに。</p>
<div class="stage" lang="th"><div class="top"><span class="lab"></span><button class="full" lang="ja">⛶ 大きく</button></div>
<div class="box"><span class="pc c"></span><span class="op">+</span><span class="pc v"></span><span class="s"></span></div>
<div class="rd" lang="ja"></div>
<div class="ctl"><button class="prev" aria-label="前">⏮</button><button class="play" aria-label="再生">▶</button><button class="next" aria-label="次">⏭</button><span class="cnt"></span></div></div>
<script type="application/json" id="combo-data">{data}</script></section>"""


def nav(idx: int) -> str:
    a = f'<a href="{idx:02d}.html">‹ {E(LETTERS[idx - 1][0])}</a>' if idx > 0 else "<span></span>"
    b = f'<a href="{idx + 2:02d}.html">{E(LETTERS[idx + 1][0])} ›</a>' if idx < 43 else "<span></span>"
    return f'<nav class="pn">{a}<a href="index.html">一覧</a>{b}</nav>'


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "letters.js", OUT / "letters.js")
    history = []      # これまでのページの (no, item)
    tsv = ["no\tletter\tlevel\tthai\treading\tjapanese"]
    ratios = []
    for idx, L in enumerate(LETTERS):
        ch, cls, ini, fin, name, name_ja, kind, note = L
        learned = {x[0] for x in LETTERS[:idx + 1]}
        no = idx + 1
        blocks = parse(HERE / "lessons" / f"{no:02d}.txt")
        # 音声: 前のページの音声も使う（LEVEL 14 の復習など）。同じ言葉はこのページのものを優先
        AMAP.clear()
        for n in range(1, no + 1):
            mp = OUT / "audio" / f"{n:02d}" / "map.json"
            if mp.exists():
                AMAP.update({k: f"audio/{n:02d}/{v}" for k, v in json.loads(mp.read_text(encoding="utf-8")).items()})
        secs = drills(idx, learned)
        cb = combo(idx) if (OUT / "audio" / f"{no:02d}" / "map.json").exists() else ""
        if cb:
            secs.insert(1, cb)
        page_items = []
        lv12 = []
        for b in blocks:
            if b["lv"] == 8:
                for it in b["items"]:
                    bad = [c for c in it["th"] if c in CONS and c not in learned and c != "อ"]
                    if bad:
                        print(f"  [{no:02d} {ch}] L8 にまだの文字: {it['th']} {''.join(bad)}")
            if b["lv"] == 12:
                lv12.append(b)
                continue
            if b["lv"] == 13:
                body = '<ol class="steps">' + "".join(
                    f'<li><span class="st">STEP {k + 1}</span>{row(it, learned, ch)}</li>' for k, it in enumerate(b["items"])) + "</ol>"
            else:
                body = '<div class="wlx">' + "".join(row(it, learned, ch) for it in b["items"]) + "</div>"
            secs.append(level(b["lv"], body, b.get("hint", "")))
            page_items += [(b["lv"], it) for it in b["items"]]
        if lv12:
            body = ""
            for b in lv12:
                h = b["head"]
                body += (f'<div class="fam"><div class="fh"><span class="t" lang="th">{mark(h["th"], learned, ch)}</span>'
                         f'<span class="rd">{E(h["rd"])}</span><span class="ja">{E(h["ja"])}</span></div>'
                         + "".join(row(it, learned, ch) for it in b["items"]) + "</div>")
                page_items += [(12, it) for it in b["items"]]
            # LEVEL 13 より前に置く
            pos = next((k for k, s in enumerate(secs) if 'id="lv13"' in s), len(secs))
            secs.insert(pos, level(12, body))
        secs.sort(key=lambda s: int(m.group(1)) if (m := re.search(r'id="lv(\d+)"', s)) else 1)
        # LEVEL 14: このページの単語 ＋ 前のページで出た「今の文字を含む言葉」 ＋ 前の言葉いくつか
        if kind != "old" and (page_items or idx > 0):
            words = [it for lv, it in page_items if lv in (8, 9, 10, 11)]
            phrases = [it for lv, it in page_items if lv == 12]
            seen = {it["th"] for it in words + phrases}
            back_focus = [it for _, it in history if ch in it["th"] and it["th"] not in seen]
            seen |= {it["th"] for it in back_focus}
            back_any = [it for _, it in history if it["th"] not in seen]
            step = max(1, len(back_any) // 24)
            back_any = back_any[::-1][::step][:24]
            pool, s2 = [], set()
            back_any = [it for it in back_any if it["th"] not in {x["th"] for x in back_focus[:14]}]
            for it in words[:8] + phrases[:6] + back_focus[:14] + back_any:
                if it["th"] not in s2:
                    s2.add(it["th"])
                    pool.append(it)
            new_n = len(words[:8]) + len(phrases[:6])
            body = ('<div class="bar"><label><input type="checkbox" class="hide" data-c="hide-rd" checked>読み方をかくす</label>'
                    '<label><input type="checkbox" class="hide" data-c="hide-ja" checked>意味をかくす</label></div>'
                    '<p class="hint">かくれた部分は、タップ（長押し）すると見えます。</p><div class="grid rev">'
                    + "".join(tile(it["th"], it["rd"], it["ja"], learned, ch) for it in pool) + "</div>")
            info = f"このページの言葉 {new_n}個 ＋ 前のページから {len(pool) - new_n}個。" if idx > 0 else ""
            secs.append(level(14, body, LEVELS[14][1] + info))
        for lv, it in page_items:
            tsv.append(f"{no}\t{ch}\t{lv}\t{it['th']}\t{it['rd']}\t{it['ja']}")
        texts = [it["th"] for _, it in page_items]
        ratio = known_ratio(texts, learned)
        ratios.append(ratio)
        history += [(no, it) for lv, it in page_items if lv != 13]

        learned_line = "".join(f'<span class="{"f" if x[0] == ch else ""}">{E(x[0])}</span>' for x in LETTERS[:idx + 1])
        jump = ('<a href="#combo">▶</a>' if cb else "") + "".join(f'<a href="#lv{n}">{n}</a>' for n in sorted(int(x) for x in re.findall(r'id="lv(\d+)"', "".join(secs))))
        stat = f'<p class="stat">このページの単語に出てくる子音のうち <b>{ratio}%</b> はもう習った文字です。</p>' if texts else ""
        page = head(f"{no:02d} {ch}（{syl(ch, 'Xอ')} {name}）") + f"""<p class="back"><a href="index.html">‹ 子音の一覧</a></p>
<div class="lhead"><span class="num">{no} / 44</span><span class="cls {cls}">{CLASS_JA[cls]}</span></div>
<div class="learned" lang="th" aria-label="習った文字">{learned_line}</div>
{stat}
<p class="legend"><b class="f">色つき</b>＝この文字　ふつう＝習った文字　<span class="u">うすい</span>＝まだ習っていない文字</p>
<nav class="jump">{jump}</nav>
{"".join(secs)}
{nav(idx)}
<script>
for (const cb of document.querySelectorAll('input.hide')) {{
  const f = () => document.body.classList.toggle(cb.dataset.c, cb.checked);
  cb.addEventListener('change', f); f();
}}
for (const t of document.querySelectorAll('.rev .tl')) t.addEventListener('click', () => t.classList.toggle('show'));
</script>
<script src="letters.js" defer></script>
<p class="credit">読みは目安です（平声＝記号なし、à 低声、â 下声、á 高声、ǎ 上声。aa のように2文字は長い母音）。</p>
""" + foot()
        (OUT / f"{no:02d}.html").write_text(page, encoding="utf-8")

    SHORT = {"S": "必須", "A": "よく", "B": "たまに", "C": "まれ"}
    # 一覧ページ（並べ替え: 学習順 / コーカイ順〔ก ข ฃ …〕 / 出現率順）
    fr = {c: (k + 1, p) for k, (c, p, _) in enumerate(FREQ)}
    cards = []
    for idx, L in enumerate(LETTERS):
        ch, cls, ini, fin, name, name_ja, kind, note = L
        fk, fp = fr[ch]
        rk = rank(fp)
        kokai = ord(ch) - 0x0E00
        cards.append(f'<a class="lt {cls}{" old" if kind == "old" else ""}" href="{idx + 1:02d}.html" '
                     f'data-o-learn="{idx + 1}" data-o-kokai="{kokai}" data-o-freq="{fk}">'
                     f'<span class="n"></span><span class="rk r{rk[0]}" title="{rk[1]}">{SHORT[rk[0]]}</span>'
                     f'<span class="c" lang="th">{E(ch)}</span><span class="nm" lang="th">{E(name)}</span>'
                     f'<span class="s">{E(ini if ini != "ʔ" else "–")}</span></a>')
    # 出現率の表（ランクごと）
    mx = FREQ[0][1]
    no_of = {L[0]: i + 1 for i, L in enumerate(LETTERS)}
    ftab = ""
    for code, label, low, desc in RANKS:
        rows = [(k + 1, c, p) for k, (c, p, _) in enumerate(FREQ) if rank(p)[0] == code]
        tot = sum(p for _, _, p in rows)
        ftab += (f'<h3 class="rkh"><span class="rk r{code}">{label}</span>{len(rows)}字・合計 {tot:.1f}%'
                 f'<small>{E(desc)}</small></h3>')
        for k, c, p in rows:
            ftab += (f'<a class="fr" href="{no_of[c]:02d}.html"><span class="k">{k}</span><span class="c" lang="th">{E(c)}</span>'
                     f'<span class="fbar"><i class="r{code}" style="width:{max(p / mx * 100, .6):.1f}%"></i></span>'
                     f'<span class="p">{p:.2f}%</span></a>')
    page = head("003 タイ文字 子音44字") + f"""<p class="back"><a href="../index.html">‹ 目次</a></p>
<h1>タイ文字 子音44字</h1>
<p class="lead">暗記しなくてOK。同じ文字に何度も出会ううちに、いつの間にか読めるようになる教材です。<br>
「学習順」は、この教材で学ぶ順番です。進むほど「もう習った文字」が増えて、前の単語も何度も出てきます。</p>
<div class="howto3"><b>1ページの流れ</b>　LEVEL 1〜7 で文字と母音・声調に慣れる → 8〜11 で単語 → 12〜13 で覚えた単語に1つずつ足す → 14 で眺めて復習。<br>
<span class="cls mid">中子音</span> <span class="cls high">高子音</span> <span class="cls low">低子音</span>　グループで声調の決まり方が変わります。</div>
<div class="sortbar" role="group" aria-label="並べ方"><button data-k="learn">学習順</button><button data-k="kokai">コーカイ順</button><button data-k="freq">出現率順</button></div>
<p class="sorthint"></p>
<div class="ltgrid">{"".join(cards)}</div>
<section class="freq" id="freq"><h2>どの文字がよく出る？（出現率）</h2>
<p>タイ語の文章に出てくる子音を数えると、かなりかたよっています。<b>上の6字（必須）だけで約半分</b>、よく出る13字を足すと<b>約9割</b>。残りの25字は合わせても1割もありません。
まずは「必須」と「よく出る」を読めるようにすれば、ふだんの文章のほとんどの子音が読めます。「ほとんど出ない」字は、形と名前を知っていれば十分です。</p>
<p class="src">データ：チュラロンコン大学の Thai National Corpus（タイ語コーパス）でよく使われる上位5000語を集計。よく使う言葉ほど多く数える「使用率」です（อ ย ว は母音の一部として使われる分も含む）。PyThaiNLP の tnc.word_freqs() で集計。</p>
{ftab}</section>
<p class="credit">新しいこと2割・くり返し8割を目安に作っています。</p>
<script>
(() => {{
  const grid = document.querySelector('.ltgrid'), btns = document.querySelectorAll('.sortbar button'), hint = document.querySelector('.sorthint');
  const HINT = {{ learn: 'この教材で学ぶ順番（よく使う字＋教えやすさ）', kokai: 'タイの辞書・学校の順番（ก ข ฃ ค …）', freq: '文章によく出る順（下に説明とデータ）' }};
  function sort(k) {{
    const cards = [...grid.children].sort((a, b) => a.dataset['o' + k[0].toUpperCase() + k.slice(1)] - b.dataset['o' + k[0].toUpperCase() + k.slice(1)]);
    cards.forEach((c, i) => {{ grid.appendChild(c); c.querySelector('.n').textContent = i + 1; }});
    btns.forEach((b) => b.classList.toggle('on', b.dataset.k === k));
    hint.textContent = HINT[k];
    try {{ localStorage.setItem('lt-sort', k); }} catch (_) {{}}
  }}
  btns.forEach((b) => b.addEventListener('click', () => sort(b.dataset.k)));
  sort(localStorage.getItem('lt-sort') || 'learn');
}})();
</script>
""" + foot()
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (HERE / "output").mkdir(exist_ok=True)
    (HERE / "output" / "all_items.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
    print("pages:", len(LETTERS), "items:", len(tsv) - 1, "known%:", ratios)


if __name__ == "__main__":
    build()
