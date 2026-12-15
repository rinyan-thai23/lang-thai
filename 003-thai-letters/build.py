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
import hashlib  # noqa: E402
JSV = hashlib.sha1((HERE / "letters.js").read_bytes()).hexdigest()[:8]   # JSを直したら古いキャッシュを使わせない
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
<script src="letters.js?v={JSV}" defer></script>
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
<section class="cols" id="columns"><h2>コラム</h2>
{"".join(f'<a class="vol" href="column/{fn}"><b><span class="colno">{E(no_)}</span>{E(t)}</b><span class="sub">{E(d)}</span></a>' for fn, no_, t, d in COLUMNS)}
</section>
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
    (OUT / "column").mkdir(exist_ok=True)
    for fn, *_ in COLUMNS:
        n = fn[:2]
        (OUT / "column" / fn).write_text(globals()[f"build_column_{n}"](), encoding="utf-8")
    if MISSING:
        print("音声なし:", " ".join(sorted(MISSING)))
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (HERE / "output").mkdir(exist_ok=True)
    (HERE / "output" / "all_items.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
    print("pages:", len(LETTERS), "items:", len(tsv) - 1, "known%:", ratios)


# ── コラム（003 一覧のいちばん下から開く別ページ）。増やすときは COLUMNS に1行＋build_column_NN を書く ──
COLUMNS = [
    ("01-vowels.html", "コラム01", "母音の出現率ランキング", "◌า だけで5音節に1回。上位5つで約半分。"),
    ("02-read-first.html", "コラム02", "これだけは読めるようになっとけ！", "字を1つ覚えるごとに何％読める？ 30語で文章の3割。"),
    ("03-rare.html", "コラム03", "まれ14字の正体", "ほとんど出ない字は、インドから来た「偉い言葉」専用。"),
    ("04-tones.html", "コラム04", "声調記号の出現率", "記号なしが7割。◌่ と ◌้ だけで記号の99.9%。"),
    ("05-lookalike.html", "コラム05", "似てる字の事故ランキング", "本当に気をつけるペアと、見分けの3つのルール。"),
]
VREAD = {"◌า": "aa", "◌ั": "a（後ろに子音）", "◌ี": "ii", "（書かれない）": "o / a", "◌อ": "ɔɔ", "ไ◌": "ai", "◌ะ": "a",
         "◌ิ": "i", "ใ◌": "ai", "แ◌": "ɛɛ", "◌ู": "uu", "◌ัว": "ua", "◌ุ": "u", "◌ำ": "am", "เ◌": "ee", "เ◌็": "e（後ろに子音）",
         "เ◌ือ": "ɯa", "◌ึ": "ɯ", "เ◌า": "aw", "◌ือ": "ɯɯ", "เ◌อ": "əə", "เ◌ีย": "ia", "โ◌": "oo", "แ◌ะ": "ɛ",
         "◌็": "ɔ（ก็ だけ）", "เ◌าะ": "ɔ", "ฤ": "rɯ / ri", "แ◌็": "ɛ（後ろに子音）", "โ◌ะ": "o", "เ◌ะ": "e"}
VRANKS = [("S", "必須", 4.0, "この9つで母音の約3分の2"), ("A", "よく出る", 1.5, "看板や文章でふつうに見る"),
          ("B", "たまに", 0.3, "決まった単語で出てくる"), ("C", "まれ", 0.0, "形だけ知っていればOK")]


def vform(f: str) -> str:
    return E(f)  # ◌ を別の span にすると上下の記号が離れてしまうので、そのまま


def build_column_01() -> str:
    data = json.loads((HERE / "data" / "vowel_freq.json").read_text(encoding="utf-8"))
    mx = data[0][1]
    top5 = sum(x[1] for x in data[:5])
    e_sum = sum(x[1] for x in data if x[0].startswith("เ"))
    e_n = len([x for x in data if x[0].startswith("เ")])
    body = ""
    k = 0
    for code, label, low, desc in VRANKS:
        rows = [x for x in data if next(r for r in VRANKS if x[1] >= r[2])[0] == code]
        body += (f'<h3 class="rkh"><span class="rk r{code}">{label}</span>{len(rows)}種類・合計 {sum(x[1] for x in rows):.1f}%'
                 f'<small>{E(desc)}</small></h3>')
        for f, pct, ex in rows:
            k += 1
            body += (f'<div class="vr"><span class="k">{k}</span><span class="vf" lang="th">{vform(f)}</span>'
                     f'<span class="vrd">{E(VREAD.get(f, ""))}<span class="ex" lang="th">{E("・".join(ex[:3]))}</span></span><span class="fbar"><i class="r{code}" style="width:{max(pct / mx * 100, .6):.1f}%"></i></span>'
                     f'<span class="p">{pct:.{1 if pct >= 1 else 2}f}%</span></div>')
    return head("コラム01 母音の出現率ランキング", root="../../") + f"""<p class="back"><a href="../index.html#columns">‹ タイ文字 子音44字</a></p>
<p class="colno">コラム01</p>
<h1>母音の出現率ランキング</h1>
<p class="lead">子音のつぎは母音。タイ語の文章で、どの母音の形がよく出るのかを数えてみました。</p>
<div class="facts">
<div><b lang="th">{vform("◌า")}</b><span>だけで<br><em>{data[0][1]:.0f}%</em>（5音節に1回）</span></div>
<div><b>上位5つ</b><span>で<br><em>{top5:.0f}%</em>（約半分）</span></div>
<div><b lang="th">เ{vform("◌")}…</b><span>の仲間{e_n}種類で<br><em>{e_sum:.0f}%</em></span></div>
</div>
<section class="freq"><h2>わかったこと</h2>
<p><b>1. ◌า が圧倒的。</b>การ・ว่า・มา・ความ … 看板でもいちばん目にする形です。まず「◌า＝アー」を一瞬で読めるように。</p>
<p><b>2. ◌ั と ◌ี が続く。</b>◌ั は「ア（後ろに子音がくる）」、◌ี は「イー」。上の3つだけで約37%。</p>
<p><b>3. 母音が書かれない音節が6%。</b>คน（khon）、ผม（phǒm）のように、子音だけ並んでいたら間に「o」（ときどき「a」）をはさんで読みます。</p>
<p><b>4. เ は「前につく目印」。</b>เ のあとに何がつくかで音が8通りに変わります（เ◌ เ◌็ เ◌ือ เ◌า เ◌อ เ◌ีย …）。เ を見たら、子音の上や後ろまでセットで見るのがコツ。</p>
<p><b>5. ไ と ใ は同じ「アイ」。</b>合わせると約9%。ใ はよく使う20語ぐらいだけ（ใน ให้ ใช้ …）、あとは全部 ไ。</p>
</section>
<section class="freq"><h2>ランキング（全{len(data)}種類）</h2>
<p class="src">◌ は子音が入る場所。読みは目安。右は例の単語。</p>
{body}</section>
<p class="src">データ：チュラロンコン大学の Thai National Corpus（タイ語コーパス）でよく使われる上位5000語（子音のランキングと同じ）。よく使う言葉ほど多く数える「使用率」です。音節は tltk で区切り、母音の形はつづりから判定しました（目安。ขวด・สวย の ว は ◌ัว の仲間として数えています）。</p>
""" + foot()

WMEAN = {"ที่": "〜で・場所・〜するところの", "การ": "〜すること（名詞を作る）", "เป็น": "〜である", "ใน": "〜の中", "ของ": "〜の・もの",
         "มี": "ある・持っている", "จะ": "〜するつもり（未来）", "และ": "そして・〜と", "ไม่": "〜ない", "ได้": "できる・得る",
         "ให้": "あげる・〜させる", "ว่า": "〜と（言う・思う）", "ไป": "行く", "มา": "来る", "ก็": "〜も・それなら",
         "ความ": "〜さ（名詞を作る）", "คน": "人", "กับ": "〜と（いっしょに）", "แล้ว": "もう〜した・それから", "อยู่": "いる・ある",
         "หรือ": "または", "จาก": "〜から", "กัน": "おたがい・いっしょに", "นี้": "この", "แต่": "でも",
         "อย่าง": "〜のような・種類", "ต้อง": "〜しなければ", "ด้วย": "〜も・〜で", "ขึ้น": "上がる・乗る", "เขา": "彼・彼女",
         "นั้น": "その・あの", "มาก": "とても", "อีก": "また・もっと", "ออก": "出る", "มัน": "それ", "อะไร": "何",
         "ก่อน": "先に・前に", "งาน": "仕事", "นะ": "〜ね", "นี่": "これ", "มอง": "見る", "อัน": "〜個・もの", "น่า": "〜したくなる",
         "กิน": "食べる", "นัก": "〜する人（専門家）", "รัก": "愛する"}


def build_column_02() -> str:
    d = json.loads((HERE / "data" / "coverage.json").read_text(encoding="utf-8"))
    steps, tw = d["steps"], d["top_word"]
    amap = {}
    for n in range(1, 45):
        mp = OUT / "audio" / f"{n:02d}" / "map.json"
        if mp.exists():
            for k, v in json.loads(mp.read_text(encoding="utf-8")).items():
                amap.setdefault(k, f"../audio/{n:02d}/{v}")
    mp = OUT / "audio" / "col02" / "map.json"     # TOP30 で足りなかった語（tools/gen_words.py）
    if mp.exists():
        for k, v in json.loads(mp.read_text(encoding="utf-8")).items():
            amap.setdefault(k, f"../audio/col02/{v}")

    def wrow(k, w, extra):
        a = amap.get(w)
        return (f'<div class="wr2{" snd" if a else ""}"{f' data-a="{E(a)}"' if a else ""}><span class="k">{k}</span>'
                f'<span class="t" lang="th">{E(w)}</span><span class="m"><span class="rd">{E(roman.word(w))}</span>'
                f'<span class="ja">{E(WMEAN.get(w, ""))}</span></span><span class="p">{extra}</span></div>')
    # レベル上げ（何字で何％）
    lv = ""
    marks = [10, 20, 28, 30, 39, 40, 50, 60, len(steps)]
    for n in sorted(set(marks)):
        sym, cs, cw, _ = steps[n - 1]
        lv += (f'<div class="lvrow"><span class="lvn">{n}字</span><span class="fbar"><i class="rS" style="width:{cs:.0f}%"></i></span>'
               f'<span class="p">{cs:.0f}%</span></div>')
    order = " ".join(f'<span lang="th">{E(x[0])}</span>' for x in steps[:30])
    # 上位30語
    cum, rows = 0.0, ""
    for i, (w, p, _) in enumerate(tw[:30]):
        cum += p
        rows += wrow(i + 1, w, f"{cum:.0f}%")
    c100 = sum(p for _, p, _ in tw[:100])
    from words_combo import word_cards
    wseq = []
    for i, (w, p, _) in enumerate(tw[:30]):
        cards, mask = word_cards(w)
        wseq.append({"lab": f"TOP {i + 1}", "cards": cards, "mask": mask, "s": w,
                     "rd": roman.word(w) + "  " + WMEAN.get(w, ""), "a": amap.get(w, "")})
    wdata = json.dumps(wseq, ensure_ascii=False).replace("</", "<\\/")
    stage = f"""<p class="hint"><b class="kc">子音</b>・<b class="kv">母音</b>・<b class="kt">声調記号</b> が、音に合わせて1つの単語にくっつきます。▶ で TOP1 から30まで自動で流れます。「⛶ 大きく」で画面いっぱいに。</p>
<div class="stage" lang="th"><div class="top"><span class="lab"></span><button class="full" lang="ja">⛶ 大きく</button></div>
<div class="box"><span class="pc c"></span><span class="op">+</span><span class="pc v"></span><span class="s"></span></div>
<div class="rd" lang="ja"></div>
<div class="ctl"><button class="prev" aria-label="前">⏮</button><button class="play" aria-label="再生">▶</button><button class="next" aria-label="次">⏭</button><span class="cnt"></span></div></div>
<script type="application/json" id="combo-data">{wdata}</script>"""
    SC, SV = set("นรอกงม"), {"◌า", "◌ั", "◌ี", "（書かれない）", "◌อ", "ไ◌", "◌ะ", "◌ิ", "ใ◌", "◌่", "◌้"}
    starter = [w for w, p, s in tw if set(s) <= SC | SV][:20]
    srows = "".join(wrow(i + 1, w, "") for i, w in enumerate(starter))
    pk = d["packs"]
    return head("コラム02 これだけは読めるようになっとけ！", root="../../") + f"""<p class="back"><a href="../index.html#columns">‹ タイ文字 子音44字</a></p>
<p class="colno">コラム02</p>
<h1>これだけは読めるようになっとけ！</h1>
<p class="lead">子音と母音のランキングを組み合わせて、「どの字から覚えると、どれだけ読めるようになるか」を計算しました。ゲームでいうと、レベル上げの最短ルートです。</p>
<div class="facts">
<div><b>{steps[27][0] and 28}字</b><span>で<br><em>50%</em>の音節</span></div>
<div><b>50字</b><span>で<br><em>{steps[49][1]:.0f}%</em>の音節</span></div>
<div><b>30語</b><span>で文章の<br><em>{sum(p for _, p, _ in tw[:30]):.0f}%</em></span></div>
</div>
<section class="freq"><h2>① 字を覚えるほど、読める音節が増える</h2>
<p>子音・母音の形・声調記号をまぜて「よく出る順」に1つずつ覚えていくと、読める音節（文字のかたまり）がこう増えます。<b>最初の10字ではほとんど読めない</b>のに、<b>20字をこえたあたりから一気に</b>増えるのがポイント。子音と母音がそろって、はじめて読めるからです。</p>
{lv}
<p class="src">覚える順（最初の30字）：{order} …</p>
</section>
<section class="freq"><h2>② 必須だけで、どこまで読める？</h2>
<p>必須の子音6字（น ร อ ก ง ม）＋必須の母音9つだけだと、読める音節は <b>{pk["必須子音6＋必須母音9"][1]:.0f}%</b>。声調記号 ◌่ ◌้ を足すと <b>{pk["＋声調記号2"][1]:.0f}%</b>、さらに「よく出る」子音13字を足すと <b>{pk["＋よく出る子音13"][1]:.0f}%</b>。<br>子音は<b>必須6字だけでは足りない</b>。ท ด ย ล ห … の「よく出る」組まで行くと、半分読めるようになります。</p>
<p class="hint">必須だけで読める単語（よく出る順）</p>
<div class="wl2">{srows}</div>
</section>
<section class="freq"><h2>③ これだけは読めるようになっとけ！単語 TOP30</h2>
{stage}
<p>タイ語の文章に出てくる単語の数で数えると、<b>上の10語で{sum(p for _, p, _ in tw[:10]):.0f}%、30語で{sum(p for _, p, _ in tw[:30]):.0f}%、100語で{c100:.0f}%</b>。看板や文章の3分の1は、この30語です。形で覚えてしまうのが近道。右の％は「ここまで読めると文章の何％か」。🔊 はタップで音声。</p>
<div class="wl2">{rows}</div>
</section>
<p class="src">データ：チュラロンコン大学の Thai National Corpus（タイ語コーパス）の上位5000語。よく使う言葉ほど多く数える「使用率」です。音節は tltk で区切り、母音の形はつづりから判定（目安）。อ ย ว が母音の一部のときは子音として数えていません。</p>
<script src="../letters.js?v={JSV}" defer></script>
""" + foot()



# ── コラム03〜05 の共通部品 ──
MISSING = set()     # 音声がない語（build のあと tools/gen_words.py で作る）


def lexicon() -> dict:
    """lessons/*.txt の「タイ語 | 日本語」を辞書に（単語の意味に使う）。"""
    lex = {}
    for f in sorted((HERE / "lessons").glob("*.txt")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if "|" in ln and not ln.startswith("?"):
                p = [x.strip() for x in ln.split("|")]
                lex.setdefault(re.sub(r"^L\d+\s*", "", p[0]).replace(" ", ""), p[1])
    return lex


def amap_all() -> dict:
    """全ページ＋コラム用の音声（column/ から見たパス）。"""
    m = {}
    dirs = [f"{n:02d}" for n in range(1, 45)] + sorted(p.name for p in (OUT / "audio").glob("col*"))
    for d in dirs:
        mp = OUT / "audio" / d / "map.json"
        if mp.exists():
            for k, v in json.loads(mp.read_text(encoding="utf-8")).items():
                m.setdefault(k, f"../audio/{d}/{v}")
    return m


def wrow3(amap, k, w, ja, extra="", rd=None):
    a = amap.get(w)
    if not a:
        MISSING.add(w)
    return (f'<div class="wr2{" snd" if a else ""}"{f' data-a="{E(a)}"' if a else ""}><span class="k">{k}</span>'
            f'<span class="t" lang="th">{E(w)}</span><span class="m"><span class="rd">{E(rd if rd is not None else roman.word(w))}</span>'
            f'<span class="ja">{E(ja)}</span></span><span class="p">{extra}</span></div>')


def stage_html(seq, hint) -> str:
    for x in seq:
        if not x.get("a"):
            MISSING.add(x["s"])
    seq = [x for x in seq if x.get("a")]
    data = json.dumps(seq, ensure_ascii=False).replace("</", "<\\/")
    return f"""<p class="hint">{hint}</p>
<div class="stage" lang="th"><div class="top"><span class="lab"></span><button class="full" lang="ja">⛶ 大きく</button></div>
<div class="box"><span class="pc c"></span><span class="op">+</span><span class="pc v"></span><span class="s"></span></div>
<div class="rd" lang="ja"></div>
<div class="ctl"><button class="prev" aria-label="前">⏮</button><button class="play" aria-label="再生">▶</button><button class="next" aria-label="次">⏭</button><span class="cnt"></span></div></div>
<script type="application/json" id="combo-data">{data}</script>"""


def word_item(amap, lab, w, ja, hi=""):
    from words_combo import word_cards
    cards, mask = word_cards(w)
    if hi:      # 目立たせたい字（まれ字）は赤カード
        cards = [dict(c, k="r") if c["t"] in hi else c for c in cards]
        mask = "".join("r" if ch in hi else m for ch, m in zip(w, mask))
    return {"lab": lab, "cards": cards, "mask": mask, "s": w, "rd": roman.word(w) + "  " + ja, "a": amap.get(w, "")}


def col_page(no, title, lead, body) -> str:
    return head(f"{no} {title}", root="../../") + f"""<p class="back"><a href="../index.html#columns">‹ タイ文字 子音44字</a></p>
<p class="colno">{no}</p>
<h1>{title}</h1>
<p class="lead">{lead}</p>
{body}
<p class="src">データ：チュラロンコン大学の Thai National Corpus（タイ語コーパス）の上位5000語。よく使う言葉ほど多く数える「使用率」です。音節は tltk で区切り、声調も tltk で判定（目安）。🔊 はタップで音声。</p>
<script src="../letters.js?v={JSV}" defer></script>
""" + foot()


# ── コラム03 まれ14字の正体 ──
RARE = [
    # 字, 同じ音の字, グループ, 例 [(単語, 意味)]
    ("ฐ", "ถ", "india", [("รัฐบาล", "政府"), ("เศรษฐกิจ", "経済"), ("มาตรฐาน", "基準・スタンダード"), ("ฐาน", "土台")]),
    ("ฎ", "ด", "india", [("กฎหมาย", "法律"), ("กฎ", "ルール"), ("กรกฎาคม", "7月")]),
    ("ฏ", "ต", "india", [("ปฏิบัติ", "実行する"), ("ปรากฏ", "現れる"), ("ปฏิทิน", "カレンダー")]),
    ("ฒ", "ท", "india", [("พัฒนา", "発展する"), ("วัฒนธรรม", "文化"), ("ผู้เฒ่า", "お年寄り")]),
    ("ฑ", "ท（ときどき ด）", "india", [("ผลิตภัณฑ์", "製品"), ("พิพิธภัณฑ์", "博物館"), ("บัณฑิต", "大学卒業生（d の音）")]),
    ("ฆ", "ค", "india", [("ฆ่า", "殺す"), ("โฆษณา", "広告・CM"), ("เมฆ", "雲"), ("พระสงฆ์", "お坊さん")]),
    ("ฬ", "ล", "india", [("กีฬา", "スポーツ"), ("นาฬิกา", "時計"), ("จุฬาลงกรณ์", "チュラロンコン（王様・大学の名前）"), ("ปลาวาฬ", "クジラ")]),
    ("ฌ", "ช", "india", [("ฌาปนกิจ", "火葬・お葬式"), ("ฌาน", "瞑想（の深い状態）")]),
    ("ฉ", "ช（高い組）", "thai", [("ฉัน", "わたし"), ("เฉพาะ", "〜だけ・特に"), ("ฉบับ", "〜号・〜通"), ("ฉลาด", "かしこい")]),
    ("ฝ", "ฟ（高い組）", "thai", [("ฝ่าย", "〜側・部門"), ("ฝน", "雨"), ("ฝัน", "夢"), ("ฝรั่ง", "西洋人・グァバ")]),
    ("ฟ", "ฝ（低い組）", "thai", [("ฟัง", "聞く"), ("ไฟ", "火・電気"), ("กาแฟ", "コーヒー"), ("ฟรี", "無料")]),
    ("ฮ", "ห（低い組）", "thai", [("ฮ่องกง", "香港"), ("ฮา", "笑える"), ("เฮ้อ", "はぁ（ため息）"), ("ฮิต", "はやっている")]),
    ("ฃ", "ข", "dead", [("ขวด", "びん（昔は ฃวด と書いた）")]),
    ("ฅ", "ค", "dead", [("คน", "人（昔は ฅน と書いた）")]),
]
RGROUP = {
    "india": ("インドから来た「偉い言葉」専用", "パーリ語・サンスクリット語（お経やインドの古い言葉）から来た単語にだけ使う字。法律・政治・経済・お寺・王室・大学の名前…つまり<b>ニュースや看板の「かたい言葉」</b>に出てきます。音はふつうの字と同じなので、「同じ音」の字に置きかえて読めばOK。"),
    "thai": ("ふだんの言葉だけど、出番が少ない", "インド由来ではなく、ふつうのタイ語の字。ただ、使う単語の数が少ないだけ。ฉัน（わたし）や ฝน（雨）のように、<b>出る単語は毎日使うもの</b>なので、むしろ早めに覚えたい組です。ฟ と ฮ は กาแฟ・ฮ่องกง のように外国語の f・h の音を書くときにも使います。"),
    "dead": ("もう使わない（引退した字）", "辞書の順番（ก ข ฃ ค ฅ …）に名前だけ残っている字。今の単語には出てきません。昔の本で見かけたら、ฃ→ข、ฅ→ค と読みかえればOK。"),
}


def build_column_03() -> str:
    d = json.loads((HERE / "data" / "col03.json").read_text(encoding="utf-8"))
    amap = amap_all()
    fq = {c: (u, l) for c, u, l in FREQ}
    tot = sum(fq[c][0] for c, *_ in RARE)
    india = sum(fq[c][0] for c, _, g, _ in RARE if g == "india")
    mx = max(fq[c][0] for c, *_ in RARE)
    body = ""
    k = 0
    for g in ("india", "thai", "dead"):
        t, desc = RGROUP[g]
        rows = [r for r in RARE if r[2] == g]
        body += f'<section class="freq"><h2>{E(t)}（{len(rows)}字）</h2><p>{desc}</p>'
        for ch, same, _, ex in rows:
            u = fq[ch][0]
            n = d[ch]["n5000"]
            lt = next(L for L in LETTERS if L[0] == ch)
            no = LETTERS.index(lt) + 1
            body += (f'<div class="rr"><a class="rc" href="../{no:02d}.html" lang="th">{E(ch)}</a>'
                     f'<div class="ri"><div class="rh"><span lang="th">{E(lt[4])}</span> <small>{E(lt[5])}</small>'
                     f'<span class="same">音は <b lang="th">{E(same)}</b> と同じ</span></div>'
                     f'<div class="vr0"><span class="fbar"><i class="rC" style="width:{max(u / mx * 100, 1):.0f}%"></i></span>'
                     f'<span class="p">{u:.2f}%</span></div>'
                     f'<div class="rn">よく使う5000語のうち <b>{n}語</b> に出てくる</div></div></div>')
            body += '<div class="wl2">' + "".join(wrow3(amap, "", w, ja) for w, ja in ex) + "</div>"
        body += "</section>"
    big = [("รัฐบาล", "政府"), ("เศรษฐกิจ", "経済"), ("กฎหมาย", "法律"), ("ปฏิบัติ", "実行する"), ("พัฒนา", "発展する"),
           ("วัฒนธรรม", "文化"), ("ผลิตภัณฑ์", "製品"), ("โฆษณา", "広告・CM"), ("กีฬา", "スポーツ"), ("นาฬิกา", "時計")]
    hi = "".join(c for c, *_ in RARE)
    seq = [word_item(amap, "偉い言葉", w, ja, hi) for w, ja in big]
    stg = stage_html(seq, '<b class="kr">まれ字</b> が入った「偉い言葉」が、音に合わせて組み立てられます。ニュースや看板で毎日見る言葉ばかり。')
    facts = f"""<div class="facts">
<div><b>14字</b><span>ぜんぶ足しても<br><em>{tot:.1f}%</em></span></div>
<div><b>8字</b><span>はインド由来の<br><em>偉い言葉</em>専用</span></div>
<div><b>2字</b><span>は<br><em>引退</em>ずみ</span></div>
</div>"""
    tips = """<section class="freq"><h2>まとめ：まれ字を見たら</h2>
<p><b>1. 「偉い言葉」のサイン。</b>ฐ ฎ ฏ ฒ ฑ ฆ ฬ ฌ が入っていたら、法律・政治・お寺・王室・人の名前などのかたい言葉。タイ人の名前（ณัฐ・วัฒนา など）にもよく使われます。日本語でいう「難しい漢字」のような字です。</p>
<p><b>2. 音はふつうの字と同じ。</b>ฐ＝ถ、ฎ＝ด、ฏ＝ต、ฒ・ฑ＝ท、ฆ＝ค、ฬ＝ล、ฌ＝ช。新しい音はひとつもありません。声調の組（高・中・低）も、同じ音の字と同じです。</p>
<p><b>3. ฉ ฝ ฟ ฮ は別あつかい。</b>まれでも ฉัน・ฝน・ฟัง・ไฟ は毎日使う言葉。ここだけは先に覚えておくと得です。</p>
<p><b>4. 「たまに」組にもインド由来がいる。</b>ณ ธ ศ ษ ภ ญ もインドから来た字ですが、คุณ（あなた）・ประเทศ（国）・ภาษา（言葉）のように、よく使う単語に入っているので出番が多いのです。</p>
</section>"""
    return col_page("コラム03", "まれ14字の正体", f"文章にほとんど出てこない14字（使用率 0.3% 未満）。ぜんぶ合わせても子音100字のうち約{tot:.0f}字です。じゃあ、なぜあるの？ 正体は3つのグループに分かれます。", facts + '<section class="freq"><h2>まれ字入りの言葉を見てみよう</h2>' + stg + "</section>" + body + tips)


# ── コラム04 声調記号の出現率 ──
TONE5 = {1: "平声（まっすぐ）", 2: "低声（ひくく）", 3: "下声（上がって下がる）", 4: "高声（高く）", 5: "上声（下がって上がる）"}
MARKJA = {"なし": "記号なし", "◌่": "マイエーク", "◌้": "マイトー", "◌๊": "マイトリー", "◌๋": "マイチャッタワー"}
MARKEX = {"なし": [("การ", "〜すること"), ("มี", "ある"), ("ไป", "行く")], "◌่": [("ที่", "〜で・場所"), ("ไม่", "〜ない"), ("แต่", "でも")],
          "◌้": [("ได้", "できる"), ("ให้", "あげる"), ("นี้", "この")], "◌๊": [("โต๊ะ", "机"), ("ตุ๊กตา", "人形"), ("จ๊ะ", "〜ね（やさしい語尾）")],
          "◌๋": [("ก๋วยเตี๋ยว", "米の麺（クイッティアオ）"), ("เดี๋ยว", "ちょっと待って"), ("กระเป๋า", "かばん")]}


def build_column_04() -> str:
    d = json.loads((HERE / "data" / "col04.json").read_text(encoding="utf-8"))
    amap = amap_all()
    lex = lexicon()
    marks = {m: p for m, p, _ in d["mark"]}
    mx = max(marks.values())
    rows = ""
    for i, m in enumerate(["なし", "◌่", "◌้", "◌๊", "◌๋"]):
        p = marks.get(m, 0)
        rk = "S" if p > 20 else ("A" if p > 1 else "C")
        rows += (f'<div class="vr"><span class="k">{i + 1}</span><span class="vf" lang="th">{E("—" if m == "なし" else m)}</span>'
                 f'<span class="vrd">{E(MARKJA[m])}</span><span class="fbar"><i class="r{rk}" style="width:{max(p / mx * 100, .8):.1f}%"></i></span>'
                 f'<span class="p">{p:.{1 if p >= 1 else 2}f}%</span></div>')
        rows += '<div class="wl2">' + "".join(wrow3(amap, "", w, ja) for w, ja in MARKEX[m]) + "</div>"
    tone = dict((int(t), p) for t, p in d["tone"])
    tmx = max(tone.values())
    trows = "".join(f'<div class="lvrow t5"><span class="lvn">{TONE5[t].split("（")[0]}</span><span class="fbar"><i style="width:{tone[t] / tmx * 100:.0f}%"></i></span>'
                    f'<span class="p">{tone[t]:.0f}%</span></div>' for t in range(1, 6))
    un = {c: dict((int(t), p) for t, p in v) for c, v in d["unmarked_tone"].items()}

    def top2(c):
        xs = sorted(un[c].items(), key=lambda x: -x[1])[:2]
        return "・".join(f"{TONE5[t].split('（')[0]} {p:.0f}%" for t, p in xs)
    seq = []
    for c, v, s_, lab in [("ป", "◌า", "ปา", "記号なし"), ("ปา", "◌่", "ป่า", "声調"), ("ปา", "◌้", "ป้า", "声調"), ("ปา", "◌๊", "ป๊า", "声調"), ("ปา", "◌๋", "ป๋า", "声調")]:
        seq.append({"lab": lab, "c": c, "v": v, "s": s_, "rd": roman.word(s_) + "  " + TONE5[{"ปา": 1, "ป่า": 2, "ป้า": 3, "ป๊า": 4, "ป๋า": 5}[s_]].split("（")[0], "a": amap.get(s_, "")})
    for w in ["ไม่", "ได้", "ที่", "ให้", "แต่", "นี้", "ต้อง", "อยู่"]:
        seq.append(word_item(amap, "よく出る順", w, WMEAN.get(w, lex.get(w, ""))))
    stg = stage_html(seq, 'まず ปา に記号をつけて5つの声調。つぎに、記号つきでよく出る単語。<b class="kt">ピンク</b>が声調記号です。')
    body = f"""<div class="facts">
<div><b>記号なし</b><span>が<br><em>{marks["なし"]:.0f}%</em></span></div>
<div><b lang="th">◌่ ◌้</b><span>の2つで<br><em>{marks["◌่"] + marks["◌้"]:.0f}%</em></span></div>
<div><b lang="th">◌๊ ◌๋</b><span>は合わせて<br><em>{marks.get("◌๊", 0) + marks.get("◌๋", 0):.1f}%</em></span></div>
</div>
<section class="freq"><h2>5つの声調を聞いてみよう</h2>{stg}</section>
<section class="freq"><h2>① 声調記号のランキング</h2>
<p>音節（文字のかたまり）ごとに、どの記号がついているかを数えました。<b>10音節のうち7つは記号なし</b>。記号があるときは、ほぼ ◌่ か ◌้ です。</p>
{rows}
<p><b>まずこれだけ：</b>◌่（マイエーク）と ◌้（マイトー）の2つ。◌๊ ◌๋ は、โต๊ะ（机）・ก๋วยเตี๋ยว（麺）のような中国語や外国語から来た言葉、「จ๊ะ」のような話し言葉だけ。見たら「お、めずらしい」でOK。</p>
</section>
<section class="freq"><h2>② 実際に聞こえる声調の割合</h2>
<p>記号ではなく、<b>耳に聞こえる声調</b>で数えるとこうなります。平声がいちばん多いけれど3分の1だけ。5つともちゃんと出てきます。</p>
{trows}
</section>
<section class="freq"><h2>③ 記号なし ≠ 平らな声</h2>
<p>ここが大事。記号がなくても、<b>子音の組と音節の形</b>で声調が変わります。記号なしの音節を組ごとに数えると：</p>
<div class="tg"><div><b class="g-m">中の組</b><span>{top2("mid")}</span><small>กับ・จะ のように つまる音 は低声</small></div>
<div><b class="g-l">低い組</b><span>{top2("low")}</span><small>รัก・นะ のように つまる音 は高声</small></div>
<div><b class="g-h">高い組</b><span>{top2("high")}</span><small>ขา・สอง は上声、ผัก は低声</small></div></div>
<p>つまり「記号を覚える」より先に、<b>子音の組（高・中・低）を覚えるほうが効く</b>ということ。各ページの「声調」のLEVELで練習できます。</p>
</section>"""
    return col_page("コラム04", "声調記号の出現率", "タイ語の声調は5つ。記号は4つ。でも実際の文章では、どれくらい記号が出てくるの？ 数えてみたら、意外とシンプルでした。", body)


# ── コラム05 似てる字の事故ランキング ──
LOOK = [
    # (字A, 字B, ルール, 見分けポイント, [(単語, 意味), (単語, 意味)])
    ("ด", "ต", "giza", "ต は頭にギザ（切れこみ）。ด は頭がつるん。", [("ดี", "良い"), ("ตี", "たたく")]),
    ("น", "ม", "other", "น は右上がピョンと上に出る。ม は左下に丸。", [("นา", "田んぼ"), ("มา", "来る")]),
    ("บ", "ป", "tail", "ป は右の線が上に長くのびる。", [("บ้าน", "家"), ("ป้า", "おばさん")]),
    ("ค", "ด", "other", "ค は頭の左上にギザ。ด は左がくるんと内側に巻く。", [("คำ", "言葉"), ("ดำ", "黒い")]),
    ("ล", "ส", "tail", "ส は右上にくるっとしっぽ。", [("ลอง", "ためす"), ("สอง", "2")]),
    ("ข", "ช", "tail", "ช は右上にちょこんと出っぱり。ข は出っぱりなし。", [("ขาย", "売る"), ("ชาย", "男")]),
    ("ถ", "ภ", "other", "ภ は右足の先がくるっと内側。ถ はまっすぐ。", [("ถาม", "たずねる"), ("ภาพ", "絵・画像")]),
    ("พ", "ผ", "other", "まん中の山：พ は上まで届く（W）。ผ は低い。", [("พี่", "年上のきょうだい"), ("ผ้า", "布")]),
    ("ช", "ซ", "giza", "ซ は頭にギザ。", [("ชื่อ", "名前"), ("ซื้อ", "買う")]),
    ("ร", "ธ", "giza", "ธ は頭にギザ。ร は頭がつるん。", [("รถ", "車"), ("ธง", "旗")]),
    ("ม", "ฆ", "giza", "ฆ は左上にギザ。", [("มา", "来る"), ("ฆ่า", "殺す")]),
    ("พ", "ฟ", "tail", "ฟ は右の線が上に長くのびる。", [("พัน", "千"), ("ฟัน", "歯")]),
    ("ผ", "ฝ", "tail", "ฝ は右の線が上に長くのびる。", [("ผ้า", "布"), ("ฝา", "ふた")]),
    ("อ", "ฮ", "giza", "ฮ は頭にギザ。", [("อา", "おじ・おば"), ("ฮา", "笑える")]),
    ("ญ", "ณ", "foot", "ญ は下に足がある。ณ は足なし。", [("ญี่ปุ่น", "日本"), ("คุณ", "あなた")]),
    ("ศ", "ส", "other", "ศ は ค にしっぽ、ส は ล にしっぽ。", [("ประเทศ", "国"), ("สาม", "3")]),
    ("ฎ", "ฏ", "foot", "ฎ＝ด に足、ฏ＝ต に足（頭にギザ）。", [("กฎ", "ルール"), ("ปรากฏ", "現れる")]),
    ("ท", "ฑ", "giza", "ฑ は左上がギザ。", [("ทอง", "金（きん）"), ("บัณฑิต", "大学卒業生")]),
]
LRULE = {"giza": ("ギザがつくと別の字", "ด→ต　ช→ซ　ร→ธ　ม→ฆ　อ→ฮ　ท→ฑ"),
         "tail": ("しっぽが上にのびると別の字", "บ→ป　ผ→ฝ　พ→ฟ　ล→ส"),
         "foot": ("下に足がつくと別の字", "ด→ฎ　ต→ฏ")}


def build_column_05() -> str:
    amap = amap_all()
    fq = {c: u for c, u, _ in FREQ}
    rows = sorted(LOOK, key=lambda r: -min(fq[r[0]], fq[r[1]]))
    mx = min(fq[rows[0][0]], fq[rows[0][1]])
    body = ""
    for i, (a, b, rule, tip, ex) in enumerate(rows):
        sc = min(fq[a], fq[b])
        rk = "S" if sc >= 3 else ("A" if sc >= 1 else ("B" if sc >= .3 else "C"))
        lab = {"S": "大事故", "A": "事故注意", "B": "たまに", "C": "ほぼ平気"}[rk]
        body += (f'<div class="lk"><span class="k">{i + 1}</span><div class="pair" lang="th"><b>{E(a)}</b><b>{E(b)}</b></div>'
                 f'<div class="pair lp" lang="th"><b>{E(a)}</b><b>{E(b)}</b></div>'
                 f'<div class="li"><span class="rk r{rk}">{lab}</span><span class="tip">{E(tip)}</span>'
                 f'<span class="vr0"><span class="fbar"><i class="r{rk}" style="width:{max(sc / mx * 100, 1.5):.0f}%"></i></span><span class="p">{sc:.{1 if sc >= .1 else 2}f}%</span></span></div></div>')
        body += '<div class="wl2">' + "".join(wrow3(amap, "", w, ja) for w, ja in ex) + "</div>"
    nS = sum(1 for r in rows if min(fq[r[0]], fq[r[1]]) >= 3)
    rules = "".join(f'<div class="rule"><b>{E(t)}</b><span lang="th">{E(x)}</span></div>' for t, x in LRULE.values())
    css = """<style>@font-face { font-family: "Looped"; src: url("looped.woff2") format("woff2"); font-weight: 500; }</style>"""
    return col_page("コラム05", "似てる字の事故ランキング", "タイ文字はそっくりさんだらけ。でも、片方がめったに出ないペアは気にしなくてOK。<b>両方よく出るペア</b>ほど読みまちがい（事故）が起きます。", css + f"""<div class="facts">
<div><b>{len(LOOK)}組</b><span>の<br>そっくりさん</span></div>
<div><b>上位{nS}組</b><span>が<br><em>大事故</em>ゾーン</span></div>
<div><b>3つ</b><span>の<br><em>ルール</em>で見分け</span></div>
</div>
<section class="freq"><h2>見分けの3つのルール</h2>
<p>そっくりさんの多くは、<b>同じ形に「何か」が1つ足されたもの</b>。足されるものは3種類だけです。</p>
{rules}
<p class="src">左がもとの字、右が足された字。</p>
</section>
<section class="freq"><h2>事故ランキング</h2>
<p>「2つのうち、少ないほうの出現率」で並べました。両方よく出るほど上。左は看板・スマホの字、右は教科書の字（丸つき）。下の単語はタップで音声。</p>
{body}</section>
<section class="freq"><h2>コツ</h2>
<p><b>1. 看板の字は丸がない。</b>スマホやお店の看板は、右の「教科書の字」と違って丸（頭）がない字が多いです。そのぶん <b>ギザ・しっぽ・足</b> で見分けるのが確実。</p>
<p><b>2. ペアで1つの単語を覚える。</b>ดี（良い）と ตี（たたく）、ชื่อ（名前）と ซื้อ（買う）のように、ペアの単語をセットで覚えると、字を見た瞬間に区別がつきます。</p>
<p><b>3. 下のほうは気にしない。</b>ランキングの下半分は、どちらかが「まれ字」。出てきたときに確認すれば十分です。</p>
</section>""")



if __name__ == "__main__":
    build()
