#!/usr/bin/env python3
"""docs/th/ を生成する（タイ人向け「ภาษาญี่ปุ่น 300 วลี」= 日本語フレーズ300。画面の文字はタイ語）。

    index.html       一覧（初級・中級・上級 各100）＋レベルごとの音声
    video.html       動画モード（タイ語 → 日本語×5、日本語の区切りが音声に合わせて光る）
    video-data.js    動画モード用データ
    video.js         player/video_th.js のコピー
    lv1〜3.mp3       タイ人向けレベル別音声（build_combined.py --name th_lv1 --edition th など）
    manifest.webmanifest  /th をホーム画面に追加した時の別アプリ（ภาษาญี่ปุ่น）

材料: phrase300.json の ja_words（区切り・ひらがな・ローマ字・タイ文字の読み・タイ語の意味）/ tips.th /
      category.th / levels[].name.th / levels[].th_edition（タイムライン）。新しいTTSは使わない。
使い方: python3 001-phrase300/build_docs_th.py && python3 site/build_site.py
"""
import hashlib
import html
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))
from common import audio_tag, foot, head  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import db  # noqa: E402

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
SECTION = DOCS / "th"
COMB = HERE / "output" / "combined"
PLAYER = HERE / "player"
TITLE = "ภาษาญี่ปุ่น 300 วลี"
HEAD = dict(lang="th", manifest="manifest.webmanifest", app_title="ภาษาญี่ปุ่น")

MANIFEST = {
    "id": "./",
    "name": TITLE,
    "short_name": "ภาษาญี่ปุ่น",
    "lang": "th",
    "start_url": "./index.html",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#f6f4ef",
    "theme_color": "#f6f4ef",
    "icons": [
        {"src": "../icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "../icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "../icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def level_mp3(li: int) -> Path:
    src = COMB / f"th_lv{li}.mp3"
    return src if src.exists() else SECTION / f"lv{li}.mp3"


def ja_text(p: dict) -> str:
    return "".join(w["ja"] for w in p["ja_words"])


def th_read(p: dict) -> str:
    return " ".join(w["reading"]["th"] for w in p["ja_words"])


def build_index(data: dict) -> str:
    e = html.escape
    body = []
    for lv in data["levels"]:
        li, a, b = lv["id"], lv["first"], lv["last"]
        name = lv["name"]["th"]
        grp = [p for p in data["phrases"] if p["level"] == li]
        body.append(f'<details class="ep" id="lv{li}"><summary>{e(name)} 100 วลี'
                    f'<span class="sub">No.{a}–{b}</span></summary>')
        body.append(audio_tag(level_mp3(li), f"lv{li}.mp3", f"{name} 100 วลี"))
        body.append(f'<p class="vbtn"><a href="video.html?lv={li}">🎬 ดู{e(name)}ในโหมดวิดีโอ</a></p>')
        body.append('<div class="phr">')
        cat = None
        for p in grp:
            if p["category"]["th"] != cat:
                cat = p["category"]["th"]
                body.append(f'<p class="cat">{e(cat)}</p>')
            n = p["id"]
            kana = "".join(w["kana"] for w in p["ja_words"])
            ja = ja_text(p)
            tip = p.get("tips", {}).get("th", "")
            body.append(
                f'<a class="row" href="video.html?lv={li}&amp;n={n}"><span class="n">{n}</span><div>'
                f'<div class="t" lang="ja">{e(ja)}</div>'
                + (f'<div class="k" lang="ja">{e(kana)}</div>' if kana != ja else "")
                + f'<div class="r">{e(th_read(p))}</div><div class="j">{e(p["th"])}</div>'
                + (f'<div class="tip">💡 {e(tip)}</div>' if tip else "")
                + "</div></a>")
        body.append("</div></details>")
    style = (".vbtn a{display:block;text-align:center;padding:12px;border-radius:12px;background:var(--accent);"
             "color:var(--card);text-decoration:none;font-weight:600;margin:8px 0}"
             "a.row{color:inherit;text-decoration:none}summary .sub{margin-left:.6em;font-weight:400}"
             ".phr .t[lang=ja]{font-family:var(--jp);font-size:20px;font-weight:600}"
             ".phr .k{font-family:var(--jp);font-size:13px;color:var(--sub,#888)}"
             ".phr .r{color:var(--accent)}.phr .tip{font-size:12px;color:var(--sub,#888);margin-top:2px}"
             ".cat{font-size:12px;color:var(--sub,#888);margin:14px 0 2px;font-weight:600}"
             ".brand{position:relative}.lang-badge{position:absolute;top:2px;right:0;font-size:13px;"
             "padding:5px 11px;border-radius:999px;border:1px solid var(--accent);color:var(--accent);"
             "text-decoration:none;font-weight:600;background:var(--card);font-family:var(--jp)}"
             ".brand h1{padding-right:64px}")
    return head(TITLE, style=style, **HEAD) + f"""<header class="brand"><a class="lang-badge" href="../index.html" lang="ja">日本語</a><img src="../icons/icon-192.png" alt=""><h1>{TITLE}<small><span lang="ja">日本語フレーズ300</span> ・ ฟังทุกวัน วันละนิด</small></h1></header>
<p class="lead">ประโยคพูดจริงในชีวิตประจำวัน ระดับต้น・กลาง・สูง อย่างละ 100 วลี<br>
ฟังแบบนี้: 🔔 → <b>ภาษาไทย</b> 1 ครั้ง → <b>ภาษาญี่ปุ่น</b> 5 ครั้ง (ปกติ 2 ครั้ง + เร็วขึ้น 1.25x 3 ครั้ง)<br>
ลองพูดตามเสียงภาษาญี่ปุ่นนะ!<br>
<b>🎬 โหมดวิดีโอ</b>: คำญี่ปุ่นจะสว่างขึ้นทีละคำตามเสียง พร้อมคำอ่านและความหมาย กดที่วลีเพื่อเริ่มจากวลีนั้นได้</p>
<p class="vbtn"><a href="video.html">🎬 โหมดวิดีโอ (ดูต่อจากเดิม)</a></p>
{chr(10).join(body)}
<details class="howto"><summary>วิธีใช้</summary>
<p>・<b>เพิ่มไปยังหน้าจอโฮม</b> แล้วจะใช้เหมือนแอป (iPhone: Safari ปุ่มแชร์ →「เพิ่มไปยังหน้าจอโฮม」)</p>
<p>・จะฟังตอนไม่มีเน็ต กด <b>「⬇ บันทึกไว้ฟังออฟไลน์」</b> ด้านบน (กดในแอปที่เปิดจากหน้าจอโฮม)</p>
<p>・แอปจำตำแหน่งที่ฟังค้างไว้ให้อัตโนมัติ จบระดับหนึ่งแล้วจะเล่นระดับต่อไปเอง</p>
<p>・ปรับความเร็วได้ที่ปุ่ม「1x」ในแถบเล่นด้านล่าง</p>
</details>
""" + foot()


def build_data(data: dict) -> str:
    byid = {p["id"]: p for p in data["phrases"]}
    phrases = {p["id"]: [p["category"]["th"], p["th"], ja_text(p), p.get("tips", {}).get("th", ""),
                         [[w["ja"], w["kana"], w["romaji"], w["reading"]["th"], w["meaning"]["th"]]
                          for w in p["ja_words"]]]
               for p in data["phrases"]}
    levels = []
    for lv in data["levels"]:
        ed = lv["th_edition"]
        li, a, b = lv["id"], lv["first"], lv["last"]
        items = []
        for it in ed["timeline"]:
            k, s, e = it["k"], it["s"], it["e"]
            if k in ("ja", "th"):
                lead, tail = byid[it["n"]]["audio"][k]["speech"]
                sp = it.get("sp", 1.0)
                s, e = s + lead / sp, min(e, s + tail / sp)
            items.append([k, it.get("n", 0), it.get("i", 0), round(s, 2), round(e, 2), it.get("sp", 1)])
        levels.append({"name": lv["name"]["th"], "src": f"lv{li}.mp3", "first": a, "count": b - a + 1,
                       "total": ed["total"], "items": items})
    out = {"levels": levels, "phrases": phrases}
    return "// 自動生成（001-phrase300/build_docs_th.py）\nwindow.VTH = " + json.dumps(
        out, ensure_ascii=False, separators=(",", ":")) + ";\n"


VIDEO_CSS_TH = """
.vm-w .t { font-family: var(--jp); }
.vm-w .k { font-family: var(--jp); font-size: 12px; color: #8f96a3; margin-top: 1px; min-height: 0; }
.vm-w .m { font-size: 11px; color: #7d8491; font-family: var(--jp); }
.vm-w .r { font-family: var(--th); font-size: 14px; color: #e0b45c; }
.vm-w .g { font-family: var(--th); font-size: 13px; }
.vm-w.cur .r { color: #ffd479; }
.vm.no-k .vm-w .k, .vm.no-m .vm-w .m { display: none; }
.vm-ja { font-family: var(--th); }
.vm-tip { font-size: 13px; color: #9aa0aa; max-width: 560px; font-family: var(--th); }
.vm-opt { flex-wrap: wrap; }
"""


def build_video_html() -> str:
    css = (PLAYER / "video.css").read_text(encoding="utf-8") + VIDEO_CSS_TH
    return head(f"{TITLE} โหมดวิดีโอ", style=css, **HEAD).replace("<body>", '<body class="vm">') + """<div id="vm">
<div class="vm-top"><a href="index.html">‹ รายการ</a><div class="vm-lv"></div></div>
<div class="vm-meta"></div>
<div class="vm-stage">
  <div class="vm-big" hidden></div>
  <div class="vm-ja" lang="th"></div>
  <div class="vm-q">・・・</div>
  <div class="vm-words" hidden></div>
  <div class="vm-tip" hidden></div>
  <div class="vm-rep"></div>
  <div class="vm-tap">กด ▶ เพื่อเริ่ม</div>
</div>
<div class="vm-ctl">
  <input class="vm-seek" type="range" min="0" max="1000" value="0" aria-label="ตำแหน่ง">
  <div class="vm-time"><span class="now">0:00</span><span class="dur">0:00</span></div>
  <div class="vm-row">
    <button type="button" data-a="speed" class="sm">1x</button>
    <button type="button" data-a="prev" aria-label="วลีก่อนหน้า">⏮</button>
    <button type="button" data-a="toggle" class="big" aria-label="เล่น">▶</button>
    <button type="button" data-a="next" aria-label="วลีถัดไป">⏭</button>
    <button type="button" data-a="again" class="sm" aria-label="ฟังวลีนี้อีกครั้ง">อีกครั้ง</button>
  </div>
  <div class="vm-opt"><button type="button" data-o="k">ฮิรางานะ</button><button type="button" data-o="m">โรมาจิ</button><button type="button" data-o="r">คำอ่านไทย</button><button type="button" data-o="g">ความหมาย</button><button type="button" data-o="j">ภาษาไทย</button></div>
</div>
</div>
<script src="video-data.js?v=__V__"></script>
<script src="video.js?v=__V__"></script>
""" + foot()


def main() -> None:
    book = db.load()
    SECTION.mkdir(parents=True, exist_ok=True)
    write(SECTION / "index.html", build_index(book))
    data = build_data(book)
    write(SECTION / "video-data.js", data)
    js = (PLAYER / "video_th.js").read_text(encoding="utf-8")
    write(SECTION / "video.js", js)
    ver = hashlib.sha1((data + js).encode()).hexdigest()[:8]
    write(SECTION / "video.html", build_video_html().replace("__V__", ver))
    write(SECTION / "manifest.webmanifest", json.dumps(MANIFEST, ensure_ascii=False, indent=2) + "\n")
    for lv in book["levels"]:
        src = COMB / f"th_lv{lv['id']}.mp3"
        if src.exists():
            shutil.copyfile(src, SECTION / f"lv{lv['id']}.mp3")
    print("docs/th/ を生成しました")


if __name__ == "__main__":
    main()
