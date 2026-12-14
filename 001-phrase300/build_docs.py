#!/usr/bin/env python3
"""docs/（PWAサイト）を生成する。

docs/
├── index.html            目次（デザインは後で）
├── manifest.webmanifest  PWA設定
├── sw.js                 Service Worker（ページ類をオフライン対応）
├── icons/                アイコン
└── 001-phrase300/
    ├── phrases.html      テキスト（300フレーズ）
    └── combined_all.mp3  全300フレーズをつないだ音声

使い方: python3 001-phrase300/build_docs.py
"""
import csv
import html
import shutil
from itertools import groupby
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"
SECTION = DOCS / "001-phrase300"
TSV = HERE / "phrase300.tsv"
MP3 = HERE / "output" / "combined" / "combined_all.mp3"
VERSION = "v7"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_icons() -> None:
    """吹き出しのシンプルなアイコン（フォント不要）。"""
    for size, name in [(192, "icon-192.png"), (512, "icon-512.png"), (180, "apple-touch-icon.png")]:
        s = size * 4
        img = Image.new("RGB", (s, s), "#1d4ed8")
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([s * .16, s * .22, s * .84, s * .66], radius=s * .1, fill="white")
        d.polygon([(s * .30, s * .64), (s * .30, s * .82), (s * .48, s * .64)], fill="white")
        for i in range(3):
            cx = s * (.34 + .16 * i)
            d.ellipse([cx - s * .04, s * .44 - s * .04, cx + s * .04, s * .44 + s * .04], fill="#1d4ed8")
        out = DOCS / "icons" / name
        out.parent.mkdir(parents=True, exist_ok=True)
        img.resize((size, size), Image.LANCZOS).save(out)


def build_phrases_html() -> str:
    rows = list(csv.DictReader(TSV.open(encoding="utf-8", newline=""), delimiter="\t"))
    e = html.escape
    body = []
    for level, grp in groupby(rows, key=lambda r: r["レベル"]):
        grp = list(grp)
        body.append(f'<h2 id="lv{grp[0]["番号"]}">{e(level)}（{grp[0]["番号"]}〜{grp[-1]["番号"]}）</h2>')
        body.append("<table><thead><tr><th>#</th><th>タイ語</th><th>読み</th><th>日本語</th></tr></thead><tbody>")
        for r in grp:
            body.append(
                f'<tr><td>{e(r["番号"])}</td><td lang="th">{e(r["タイ語"])}</td>'
                f'<td>{e(r["読み目安"])}</td><td>{e(r["日本語訳"])}</td></tr>')
        body.append("</tbody></table>")
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>フレーズ300 テキスト</title>
<link rel="manifest" href="../manifest.webmanifest">
<link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">
<meta name="theme-color" content="#1d4ed8">
</head>
<body>
<p><a href="../index.html">← 目次</a></p>
<h1>フレーズ300 テキスト</h1>
<p><a href="combined_all.mp3">音声（全300フレーズ・約73分）</a></p>
<audio controls preload="none" src="combined_all.mp3"></audio>
<p>{" / ".join(f'<a href="#lv{n}">{l}</a>' for n, l in [("1", "初級"), ("101", "中級"), ("201", "上級")])}</p>
{chr(10).join(body)}
</body>
</html>
"""


INDEX = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>タイ語フレーズ</title>
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<meta name="theme-color" content="#1d4ed8">
</head>
<body>
<h1>タイ語フレーズ</h1>
<h2>目次</h2>
<h3>001 フレーズ300</h3>
<ul>
  <li><a href="001-phrase300/phrases.html">テキスト（300フレーズ）</a></li>
</ul>
<h3>002 NGSL 英日タイ単語</h3>
<ul>
  <li><a href="002-ngsl/words.html">単語一覧（2792語）</a></li>
</ul>
<h3>003 単語フレーズ（タイ語・日本語）</h3>
<ul>
  <li><a href="003-word-phrase/drama.html">初級ドラマ「忘れ物の携帯」（全5話）</a></li>
  <li><a href="003-word-phrase/beginner.html">初級100 単語集</a></li>
  <li><a href="003-word-phrase/drama_m1.html">中級ドラマ①「盗まれた歌」（全5話）</a></li>
  <li><a href="003-word-phrase/intermediate1.html">中級① 100語 単語集</a></li>
  <li><a href="003-word-phrase/drama_m2.html">中級ドラマ②「北へ向かう列車」（全5話）</a></li>
  <li><a href="003-word-phrase/intermediate2.html">中級② 100語 単語集</a></li>
  <li><a href="003-word-phrase/drama_m3.html">中級ドラマ③「一か月の就活」（全5話）</a></li>
  <li><a href="003-word-phrase/intermediate3.html">中級③ 100語 単語集</a></li>
  <li><a href="003-word-phrase/drama_m4.html">中級ドラマ④「雨の夜の事故」（全5話）</a></li>
  <li><a href="003-word-phrase/intermediate4.html">中級④ 100語 単語集</a></li>
  <li><a href="003-word-phrase/drama_m5.html">中級ドラマ⑤「空っぽの部屋」（全5話）</a></li>
  <li><a href="003-word-phrase/intermediate5.html">中級⑤ 100語 単語集</a></li>
  <li><a href="003-word-phrase/drama_m6.html">中級ドラマ⑥「ミュウの屋台」（全5話）</a></li>
  <li><a href="003-word-phrase/intermediate6.html">中級⑥ 100語 単語集</a></li>
  <li><a href="003-word-phrase/drama_m7.html">中級ドラマ⑦「最後のステージ」（全5話）</a></li>
  <li><a href="003-word-phrase/intermediate7.html">中級⑦ 100語 単語集</a></li>
</ul>
<script>
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('sw.js');
}
</script>
</body>
</html>
"""

MANIFEST = """{
  "name": "タイ語フレーズ",
  "short_name": "タイ語",
  "lang": "ja",
  "start_url": "./index.html",
  "scope": "./",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#1d4ed8",
  "icons": [
    {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
    {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}
  ]
}
"""

# mp3(約30MB)はRangeリクエスト(シーク)が絡むので、SWでは触らずブラウザに任せる。
SW = """const CACHE = 'thai-phrases-%s';
const SHELL = [
  './', './index.html', './manifest.webmanifest',
  './001-phrase300/phrases.html',
  './002-ngsl/words.html',
  './003-word-phrase/beginner.html',
  './003-word-phrase/drama.html',
  './003-word-phrase/intermediate1.html',
  './003-word-phrase/drama_m1.html',
  './003-word-phrase/intermediate2.html',
  './003-word-phrase/drama_m2.html',
  './003-word-phrase/intermediate3.html',
  './003-word-phrase/drama_m3.html',
  './003-word-phrase/intermediate4.html',
  './003-word-phrase/drama_m4.html',
  './003-word-phrase/intermediate5.html',
  './003-word-phrase/drama_m5.html',
  './003-word-phrase/intermediate6.html',
  './003-word-phrase/drama_m6.html',
  './003-word-phrase/intermediate7.html',
  './003-word-phrase/drama_m7.html',
  './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET' || req.url.endsWith('.mp3') || req.headers.has('range')) return;
  // ページ類: ネット優先、だめならキャッシュ
  e.respondWith(
    fetch(req)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy));
        return res;
      })
      .catch(() => caches.match(req))
  );
});
""" % VERSION


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    write(DOCS / "index.html", INDEX)
    write(DOCS / "manifest.webmanifest", MANIFEST)
    write(DOCS / "sw.js", SW)
    write(DOCS / ".nojekyll", "")
    write(SECTION / "phrases.html", build_phrases_html())
    shutil.copyfile(MP3, SECTION / "combined_all.mp3")
    make_icons()
    print("docs/ を生成しました")


if __name__ == "__main__":
    main()
