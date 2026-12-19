"""ショート動画の戦略台帳 shorts.json → CSV（表計算用）と docs のページ。

python3 001-phrase300/shorts/build_shorts.py
  → 001-phrase300/shorts/shorts.csv
  → docs/001-phrase300/shorts.html
正本は shorts.json（手で直してOK）。フレーズの中身（タイ語・読み・訳）は phrase300.json から引く。
"""
import csv, html, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "site"))
from common import foot, head  # noqa: E402

e = html.escape


def main():
    sd = json.loads((HERE / "shorts.json").read_text(encoding="utf-8"))
    db = json.loads((HERE.parent / "phrase300.json").read_text(encoding="utf-8"))
    P = {p["id"]: p for p in db["phrases"]}
    NEW = {p["id"]: p for p in json.loads((HERE / "new_phrases.json").read_text(encoding="utf-8"))["phrases"]}
    SER = sd["meta"]["series"]

    def ph(x):
        if x.get("id") in NEW:
            p = NEW[x["id"]]
            return {"no": "新", "th": p["th"], "r": p["reading"]["ja"], "ja": p["ja"], "new": True}
        if x.get("id"):
            p = P[x["id"]]
            return {"no": x["id"], "th": p["th"], "r": p["reading"]["ja"], "ja": p["ja"], "new": False}
        return {"no": None, "th": x["th"], "r": x.get("reading", ""), "ja": x["ja"], "new": True}

    rows = [{**s, "ps": [ph(x) for x in s["phrases"]]} for s in sd["shorts"]]

    # CSV（1行＝1本）
    with open(HERE / "shorts.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["番号", "優先", "シリーズ", "レベル", "場面", "フック", "誰向け", "なぜ喜ばれる",
                    "フレーズ1", "フレーズ2", "フレーズ3", "状態", "動画", "投稿URL", "メモ"])
        for s in rows:
            w.writerow([s["sid"], s["priority"], SER[s["series"]], s["level"], s["title"], s["hook"], s["who"], s["why"],
                        *[f'{"No."+str(p["no"]) if p["no"] else "新"} {p["th"]}（{p["ja"]}）' for p in s["ps"]],
                        s["status"], s["video"], s["posted"], s["note"]])

    # ページ
    stat = {"idea": "アイデア", "ready": "素材OK", "made": "動画あり", "posted": "投稿済み"}
    cards = []
    for s in rows:
        phs = "".join(
            f'<li><span class="sn">{"No."+str(p["no"]) if p["no"] else "新"}</span>'
            f'<span class="st2" lang="th">{e(p["th"])}</span>'
            f'{f"<span class=sr>{e(p["r"])}</span>" if p["r"] else ""}<span class="sj">{e(p["ja"])}</span></li>'
            for p in s["ps"])
        text = " ".join([s["sid"], s["title"], s["hook"], s["who"], s["why"], s["note"]] + [p["th"] + p["ja"] for p in s["ps"]])
        cards.append(
            f'<article class="sc" data-p="{s["priority"]}" data-s="{s["series"]}" data-t="{e(text.lower())}">'
            f'<div class="top"><span class="sid">{s["sid"]}</span><span class="pr p{s["priority"]}">{s["priority"]}</span>'
            f'<span class="ser">{e(SER[s["series"]])}</span><span class="lv">Lv{s["level"]}</span>'
            f'<span class="st st-{s["status"]}">{stat.get(s["status"], s["status"])}</span></div>'
            f'<h2>{e(s["title"])}</h2><p class="hook">「{e(s["hook"])}」</p>'
            f'<ol class="sph">{phs}</ol>'
            f'<dl><dt>誰に</dt><dd>{e(s["who"])}</dd><dt>なぜ喜ばれる</dt><dd>{e(s["why"])}</dd>'
            f'{f"<dt>メモ</dt><dd>{e(s["note"])}</dd>" if s["note"] else ""}</dl></article>')

    cnt = {k: sum(1 for s in rows if s["priority"] == k) for k in "ABC"}
    chips_p = "".join(f'<button data-fp="{k}">{k}（{cnt[k]}）</button>' for k in "ABC")
    chips_s = "".join(f'<button data-fs="{k}">{e(v.split("（")[0])}</button>' for k, v in SER.items())
    style = """
.lead b{color:var(--gold)}
.flt{position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:2}
.flt input{width:100%;font-size:16px;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.chips button{font:inherit;font-size:13px;padding:4px 12px;border-radius:20px;border:1px solid var(--line);background:var(--card);color:var(--ink)}
.chips button.on{background:var(--accent);color:var(--card);border-color:var(--accent)}
#n{font-size:13px;color:var(--sub);margin:6px 2px}
.sc{background:var(--card);border-radius:var(--radius);box-shadow:var(--shadow);padding:14px 16px;margin:12px 0}
.sc .top{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:12px;color:var(--sub)}
.sid{font-weight:700;color:var(--ink)}
.pr{font-weight:700;color:#fff;border-radius:6px;padding:0 7px}.pA{background:#e8590c}.pB{background:#3b5bdb}.pC{background:#868e96}
.ser{border:1px solid var(--line);border-radius:6px;padding:0 6px}
.st{margin-left:auto}.st-made,.st-posted{color:var(--ok);font-weight:700}
.sc h2{font-size:18px;margin:6px 0 0}
.hook{font-weight:700;color:var(--gold);margin:2px 0 8px}
.sph{list-style:none;padding:0;margin:0 0 8px}
.sph li{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;padding:6px 0;border-top:1px dashed var(--line)}
.sph .sn{font-size:11px;color:var(--sub);width:46px}
.sph .st2{color:var(--ink);font-family:var(--th);font-size:20px;font-weight:600}
.sph .sr{font-size:12px;color:var(--gold)}
.sph .sj{color:var(--ink);font-size:14px;width:100%;padding-left:56px;margin-top:-2px}
.sc dl{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;font-size:13px;margin:0}
.sc dt{color:var(--sub)}.sc dd{margin:0}
"""
    js = """<script>
const q=document.getElementById('q'),cs=[...document.querySelectorAll('.sc')];let fp='',fs='';
function go(){const t=q.value.trim().toLowerCase();let n=0;
 cs.forEach(c=>{const ok=(!fp||c.dataset.p===fp)&&(!fs||c.dataset.s===fs)&&(!t||c.dataset.t.includes(t));c.hidden=!ok;n+=ok});
 document.getElementById('n').textContent=n+' 本';}
document.querySelectorAll('[data-fp]').forEach(b=>b.onclick=()=>{fp=fp===b.dataset.fp?'':b.dataset.fp;
 document.querySelectorAll('[data-fp]').forEach(x=>x.classList.toggle('on',x.dataset.fp===fp));go()});
document.querySelectorAll('[data-fs]').forEach(b=>b.onclick=()=>{fs=fs===b.dataset.fs?'':b.dataset.fs;
 document.querySelectorAll('[data-fs]').forEach(x=>x.classList.toggle('on',x.dataset.fs===fs));go()});
q.oninput=go;go();
</script>"""
    page = head("ショート動画の企画", style=style) + f"""<p class="back"><a href="phrases.html">‹ フレーズ300</a></p>
<h1>ショート動画の企画</h1>
<p class="lead">フレーズ300を、<b>1本＝1つの場面×3フレーズ</b>に分けた企画一覧です（全{len(rows)}本。300フレーズを全部1回ずつ使います）。
おすすめの投稿順に並んでいて、<b>A</b>は毎日の場面ですぐ作る分です。<br>
流れ: フック2秒 → 3フレーズをクイズ（日本語→3秒→タイ語） → まとめカード。</p>
<div class="flt"><input id="q" type="search" placeholder="さがす（例: 屋台、ありがとう、ไม่）">
<div class="chips">{chips_p}</div><div class="chips">{chips_s}</div><div id="n"></div></div>
{chr(10).join(cards)}
{js}
""" + foot()
    out = ROOT / "docs" / "001-phrase300" / "shorts.html"
    out.write_text(page, encoding="utf-8")
    print(f"{len(rows)} shorts → {out.relative_to(ROOT)} / shorts.csv")


if __name__ == "__main__":
    main()
