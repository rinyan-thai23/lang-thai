#!/usr/bin/env python3
"""docs/001-phrase300/ を生成する。

    phrases.html     テキスト（初級・中級・上級 各100）＋レベルごとの音声
    video.html       動画モード（音声に合わせて日本語→タイ語の単語が光る、1画面で見続ける）
    video-data.js    動画モード用データ（フレーズ・単語・タイムライン）
    lv1〜3.mp3       レベルごとの音声（build_combined.py --start 1 --end 100 --name lv1 など）

材料: phrase300.json（台帳。フレーズ・単語・音声・タイミングが全部入っている。db.py で読む）
      / output/combined/lv*.mp3（無ければ docs にある mp3 をそのまま使う）
目次・manifest・sw.js・アイコンは site/build_site.py が作る。
使い方: python3 001-phrase300/build_docs.py && python3 site/build_site.py
"""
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
SECTION = DOCS / "001-phrase300"
COMB = HERE / "output" / "combined"
PLAYER = HERE / "player"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def level_mp3(li: int) -> Path:
    """レベル別音声。output/combined に無ければ（gitに入れていないので）docs のものを使う。"""
    src = COMB / f"lv{li}.mp3"
    return src if src.exists() else SECTION / f"lv{li}.mp3"


def build_phrases_html(data: dict) -> str:
    e = html.escape
    body = []
    for lv in data["levels"]:
        li, level, a, b = lv["id"], lv["name"]["ja"], lv["first"], lv["last"]
        grp = [p for p in data["phrases"] if p["level"] == li]
        mp3 = level_mp3(li)
        body.append(f'<details class="ep" id="lv{li}"><summary>{e(level)} 100フレーズ'
                    f'<span class="sub">No.{a}〜{b}</span></summary>')
        body.append(audio_tag(mp3, f"lv{li}.mp3", f"{level} 100フレーズ"))
        body.append(f'<p class="vbtn"><a href="video.html?lv={li}">🎬 {e(level)}を動画モードで見る</a></p>')
        body.append('<div class="phr">')
        for p in grp:
            n = p["id"]
            body.append(
                f'<a class="row" href="video.html?lv={li}&amp;n={n}"><span class="n">{n}</span><div>'
                f'<div class="t" lang="th">{e(p["th"])}</div>'
                f'<div class="r">{e(p["reading"]["ja"])}</div><div class="j">{e(p["ja"])}</div></div></a>')
        body.append("</div></details>")
    style = (".vbtn a{display:block;text-align:center;padding:12px;border-radius:12px;background:var(--accent);"
             "color:var(--card);text-decoration:none;font-weight:600;margin:8px 0}"
             "a.row{color:inherit;text-decoration:none}summary .sub{margin-left:.6em;font-weight:400}")
    return head("フレーズ300", style=style) + f"""<p class="back"><a href="../index.html">‹ 目次</a></p>
<h1>フレーズ300</h1>
<p class="lead">初級・中級・上級 各100フレーズ。チャイム → 日本語 → タイ語（ふつう1回＋1.5倍4回）。<br>
<b>🎬 動画モード</b>は、音声に合わせて単語が光る画面を見続けられます。フレーズを押すと、そこから動画モードで再生します。</p>
<p class="vbtn"><a href="video.html">🎬 動画モード（続きから）</a></p>
<p class="back"><a href="shorts.html">📱 ショート動画の企画（{len(json.loads((Path(__file__).resolve().parent / "shorts" / "shorts.json").read_text(encoding="utf-8"))["shorts"])}本）›</a></p>
{chr(10).join(body)}
""" + foot()


def build_data(data: dict) -> str:
    byid = {p["id"]: p for p in data["phrases"]}
    phrases = {p["id"]: [p["category"]["ja"], p["th"], p["reading"]["ja"], p["ja"],
                         [[w["th"], w["reading"]["ja"], w["meaning"]["ja"]] for w in p["words"]]]
               for p in data["phrases"]}
    levels = []
    for lv in data["levels"]:
        li, a, b = lv["id"], lv["first"], lv["last"]
        items = []
        for it in lv["timeline"]:
            k, s, e = it["k"], it["s"], it["e"]
            if k in ("ja", "th"):
                # 区間を「声が出ている所」に縮める（TTSの前後の無音を外す）。倍速ぶんも割る
                lead, tail = byid[it["n"]]["audio"][k]["speech"]
                sp = it.get("sp", 1.0)
                s, e = s + lead / sp, min(e, s + tail / sp)
            items.append([k, it.get("n", 0), it.get("i", 0), round(s, 2), round(e, 2), it.get("sp", 1)])
        levels.append({"name": lv["name"]["ja"], "src": f"lv{li}.mp3", "first": a, "count": b - a + 1,
                       "total": lv["total"], "items": items})
    data = {"levels": levels, "phrases": phrases}
    return "// 自動生成（001-phrase300/build_docs.py）\nwindow.V001 = " + json.dumps(
        data, ensure_ascii=False, separators=(",", ":")) + ";\n"


def build_video_html() -> str:
    css = (PLAYER / "video.css").read_text(encoding="utf-8")
    return head("フレーズ300 動画モード", style=css).replace("<body>", '<body class="vm">') + """<div id="vm">
<div class="vm-top"><a href="phrases.html">‹ 一覧</a><div class="vm-lv"></div></div>
<div class="vm-meta"></div>
<div class="vm-stage">
  <div class="vm-big" hidden></div>
  <div class="vm-ja"></div>
  <div class="vm-q">・・・</div>
  <div class="vm-words" hidden></div>
  <div class="vm-rep"></div>
  <div class="vm-tap">▶ を押すとスタート</div>
</div>
<div class="vm-ctl">
  <input class="vm-seek" type="range" min="0" max="1000" value="0" aria-label="位置">
  <div class="vm-time"><span class="now">0:00</span><span class="dur">0:00</span></div>
  <div class="vm-row">
    <button type="button" data-a="speed" class="sm">1x</button>
    <button type="button" data-a="prev" aria-label="前のフレーズ">⏮</button>
    <button type="button" data-a="toggle" class="big" aria-label="再生">▶</button>
    <button type="button" data-a="next" aria-label="次のフレーズ">⏭</button>
    <button type="button" data-a="again" class="sm" aria-label="この文をもう一度">もう1回</button>
  </div>
  <div class="vm-opt"><button type="button" data-o="r">読み</button><button type="button" data-o="g">単語の意味</button><button type="button" data-o="j">日本語</button></div>
</div>
</div>
<script src="video-data.js?v=__V__"></script>
<script src="video.js?v=__V__"></script>
""" + foot()


def main() -> None:
    book = db.load()
    SECTION.mkdir(parents=True, exist_ok=True)
    write(SECTION / "phrases.html", build_phrases_html(book))
    data = build_data(book)
    write(SECTION / "video-data.js", data)
    js = (PLAYER / "video.js").read_text(encoding="utf-8")
    write(SECTION / "video.js", js)
    import hashlib
    ver = hashlib.sha1((data + js).encode()).hexdigest()[:8]
    write(SECTION / "video.html", build_video_html().replace("__V__", ver))
    for lv in book["levels"]:
        src = COMB / f"lv{lv['id']}.mp3"
        if src.exists():
            shutil.copyfile(src, SECTION / f"lv{lv['id']}.mp3")
    old = SECTION / "combined_all.mp3"   # レベル別に分けたので、全部入り1本は置かない
    if old.exists():
        old.unlink()
    print("docs/001-phrase300/ を生成しました")


if __name__ == "__main__":
    main()
