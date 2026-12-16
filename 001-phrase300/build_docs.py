#!/usr/bin/env python3
"""docs/001-phrase300/ を生成する。

    phrases.html     テキスト（初級・中級・上級 各100）＋レベルごとの音声
    video.html       動画モード（音声に合わせて日本語→タイ語の単語が光る、1画面で見続ける）
    video-data.js    動画モード用データ（フレーズ・単語・タイムライン）
    lv1〜3.mp3       レベルごとの音声（build_combined.py --start 1 --end 100 --name lv1 など）

材料: phrase300.tsv / words.jsonl（単語分け・読み・意味） / output/combined/lv*.json（区間の秒）
      / output/speech_bounds.json（各音声の声の出ている範囲。speech_bounds.py で作る）
目次・manifest・sw.js・アイコンは site/build_site.py が作る。
使い方: python3 001-phrase300/build_docs.py && python3 site/build_site.py
"""
import csv
import html
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))
from common import audio_tag, foot, head  # noqa: E402

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
SECTION = DOCS / "001-phrase300"
TSV = HERE / "phrase300.tsv"
WORDS = HERE / "words.jsonl"
COMB = HERE / "output" / "combined"
BOUNDS = HERE / "output" / "speech_bounds.json"
LEVELS = [("初級", 1, 100), ("中級", 101, 200), ("上級", 201, 300)]
PLAYER = HERE / "player"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_rows() -> list[dict]:
    return list(csv.DictReader(TSV.open(encoding="utf-8", newline=""), delimiter="\t"))


def build_phrases_html(rows: list[dict]) -> str:
    e = html.escape
    body = []
    for li, (level, a, b) in enumerate(LEVELS, 1):
        grp = [r for r in rows if a <= int(r["番号"]) <= b]
        mp3 = COMB / f"lv{li}.mp3"
        body.append(f'<details class="ep" id="lv{li}"><summary>{e(level)} 100フレーズ'
                    f'<span class="sub">No.{a}〜{b}</span></summary>')
        body.append(audio_tag(mp3, f"lv{li}.mp3", f"{level} 100フレーズ"))
        body.append(f'<p class="vbtn"><a href="video.html?lv={li}">🎬 {e(level)}を動画モードで見る</a></p>')
        body.append('<div class="phr">')
        for r in grp:
            n = int(r["番号"])
            body.append(
                f'<a class="row" href="video.html?lv={li}&amp;n={n}"><span class="n">{n}</span><div>'
                f'<div class="t" lang="th">{e(r["タイ語"])}</div>'
                f'<div class="r">{e(r["読み目安"])}</div><div class="j">{e(r["日本語訳"])}</div></div></a>')
        body.append("</div></details>")
    style = (".vbtn a{display:block;text-align:center;padding:12px;border-radius:12px;background:var(--accent);"
             "color:var(--card);text-decoration:none;font-weight:600;margin:8px 0}"
             "a.row{color:inherit;text-decoration:none}summary .sub{margin-left:.6em;font-weight:400}")
    return head("フレーズ300", style=style) + f"""<p class="back"><a href="../index.html">‹ 目次</a></p>
<h1>フレーズ300</h1>
<p class="lead">初級・中級・上級 各100フレーズ。チャイム → 日本語 → タイ語（ふつう1回＋1.5倍4回）。<br>
<b>🎬 動画モード</b>は、音声に合わせて単語が光る画面を見続けられます。フレーズを押すと、そこから動画モードで再生します。</p>
<p class="vbtn"><a href="video.html">🎬 動画モード（続きから）</a></p>
{chr(10).join(body)}
""" + foot()


def build_data(rows: list[dict]) -> str:
    words = {}
    for line in WORDS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            o = json.loads(line)
            words[o["n"]] = o["w"]
    bounds = json.loads(BOUNDS.read_text(encoding="utf-8"))
    phrases = {int(r["番号"]): [r["カテゴリ"], r["タイ語"], r["読み目安"], r["日本語訳"], words[int(r["番号"])]]
               for r in rows}
    levels = []
    for li, (level, a, b) in enumerate(LEVELS, 1):
        tl = json.loads((COMB / f"lv{li}.json").read_text(encoding="utf-8"))
        items = []
        for it in tl["items"]:
            k, s, e = it["k"], it["s"], it["e"]
            if k in ("ja", "th"):
                # 区間を「声が出ている所」に縮める（TTSの前後の無音を外す）。倍速ぶんも割る
                lead, tail, _ = bounds[f'{it["n"]:03d}_{k}']
                sp = it.get("sp", 1.0)
                s, e = s + lead / sp, min(e, s + tail / sp)
            items.append([k, it.get("n", 0), it.get("i", 0), round(s, 2), round(e, 2), it.get("sp", 1)])
        levels.append({"name": level, "src": f"lv{li}.mp3", "first": a, "count": b - a + 1,
                       "total": tl["total"], "items": items})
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
    rows = load_rows()
    SECTION.mkdir(parents=True, exist_ok=True)
    write(SECTION / "phrases.html", build_phrases_html(rows))
    data = build_data(rows)
    write(SECTION / "video-data.js", data)
    js = (PLAYER / "video.js").read_text(encoding="utf-8")
    write(SECTION / "video.js", js)
    import hashlib
    ver = hashlib.sha1((data + js).encode()).hexdigest()[:8]
    write(SECTION / "video.html", build_video_html().replace("__V__", ver))
    for li in range(1, 4):
        src = COMB / f"lv{li}.mp3"
        if src.exists():
            shutil.copyfile(src, SECTION / f"lv{li}.mp3")
    old = SECTION / "combined_all.mp3"   # レベル別に分けたので、全部入り1本は置かない
    if old.exists():
        old.unlink()
    print("docs/001-phrase300/ を生成しました")


if __name__ == "__main__":
    main()
