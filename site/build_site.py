#!/usr/bin/env python3
"""docs/ のアプリ部分（目次・manifest・sw.js・共通JS/CSS・アイコン）を作る。

教材を追加したら:
  1. その教材の build_docs.py でページを作る（site/common.py の head/audio_tag を使う）
  2. 下の CATALOG に1行足す
  3. python3 site/build_site.py
sw.js のキャッシュ名はページ内容のハッシュから自動で変わるので、VERSION 上げは不要。

使い方: python3 site/build_site.py
"""
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

from common import duration, foot, head

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"

# 目次: (見出し, [ページ, ...]) または (見出し, {小見出し: [ページ]})。ページ名は <title>、話数・長さは <audio> から自動。
DRAMA = "002-thai-word-story-tts/"
CATALOG = [
    ("001 フレーズ300", ["001-phrase300/phrases.html"]),
    # (見出し, {小見出し: [ページ]}) の形にすると、1枚のカードに短い行で並ぶ
    ("002 音声ドラマ", {
        "初級": [DRAMA + "drama.html"],
        "中級": [f"{DRAMA}drama_m{i}.html" for i in range(1, 8)],
        "上級": [f"{DRAMA}drama_a{i}.html" for i in range(1, 11)],
    }),
    ("003 タイ文字（子音44字）", ["003-thai-letters/index.html"]),
    ("004 単語帳（頻出5000語）", ["004-thai-5000/index.html"]),
]

MANIFEST = {
    "id": "./",
    "name": "タイ語リスニング",
    "short_name": "タイ語",
    "lang": "ja",
    "start_url": "./index.html",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#f6f4ef",
    "theme_color": "#f6f4ef",
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}

SW = r"""// 自動生成（site/build_site.py）。手で直さない。
const CACHE = 'thai-pages-%(hash)s';
const AUDIO = 'thai-audio-v1';  // 「オフライン用に保存」した音声。更新しても消さない
const SHELL = %(shell)s;

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE && k !== AUDIO).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// 保存済みの音声を返す。シーク用の Range リクエストにも答える（iPhoneに必須）
async function fromBlob(req, res) {
  const blob = await res.blob();
  const type = res.headers.get('content-type') || 'audio/mpeg';
  const range = req.headers.get('range');
  const m = range && /bytes=(\d*)-(\d*)/.exec(range);
  if (!m) {
    return new Response(blob, { status: 200, headers: {
      'Content-Type': type, 'Content-Length': String(blob.size), 'Accept-Ranges': 'bytes' } });
  }
  let start = m[1] === '' ? NaN : +m[1];
  let end = m[2] === '' ? NaN : +m[2];
  if (isNaN(start)) { start = Math.max(0, blob.size - end); end = blob.size - 1; }
  if (isNaN(end) || end >= blob.size) end = blob.size - 1;
  const part = blob.slice(start, end + 1);
  return new Response(part, { status: 206, headers: {
    'Content-Type': type, 'Content-Length': String(part.size), 'Accept-Ranges': 'bytes',
    'Content-Range': `bytes ${start}-${end}/${blob.size}` } });
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.endsWith('.mp4')) return;  // 動画はブラウザに任せる（Range・大きいファイル）

  if (url.pathname.endsWith('.mp3')) {
    e.respondWith((async () => {
      const hit = await (await caches.open(AUDIO)).match(url.href);
      return hit ? fromBlob(req, hit) : fetch(req);
    })());
    return;
  }

  // ページ類: ネット優先（4秒で諦めて）→ 保存したもの
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const res = await Promise.race([
        fetch(req.mode === 'navigate' ? req : new Request(req, { cache: 'no-cache' })),  // ブラウザの古いキャッシュを使わない
        new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 4000)),
      ]);
      if (res.ok) cache.put(req, res.clone());
      return res;
    } catch (_) {
      return (await caches.match(req, { ignoreSearch: true })) || Response.error();
    }
  })());
});
"""


def make_icons() -> None:
    """吹き出しのシンプルなアイコン（フォント不要）。maskable 版は絵を小さめにして安全域に収める。"""
    def draw(s: int, scale: float) -> Image.Image:
        img = Image.new("RGB", (s, s), "#3b5bdb")
        d = ImageDraw.Draw(img)
        f = lambda x: s * (0.5 + (x - 0.5) * scale)  # 中心から縮める
        d.rounded_rectangle([f(.16), f(.22), f(.84), f(.66)], radius=s * .1 * scale, fill="white")
        d.polygon([(f(.30), f(.64)), (f(.30), f(.82)), (f(.48), f(.64))], fill="white")
        r = s * .04 * scale
        for i in range(3):
            cx = f(.34 + .16 * i)
            d.ellipse([cx - r, f(.44) - r, cx + r, f(.44) + r], fill="#3b5bdb")
        return img
    out = DOCS / "icons"
    out.mkdir(parents=True, exist_ok=True)
    for size, name, scale in [(192, "icon-192.png", 1), (512, "icon-512.png", 1),
                              (180, "apple-touch-icon.png", 1), (512, "icon-maskable-512.png", .75)]:
        draw(size * 4, scale).resize((size, size), Image.LANCZOS).save(out / name)


def page_info(rel: str) -> dict:
    text = (DOCS / rel).read_text(encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
    srcs = re.findall(r'<audio[^>]*\ssrc="([^"]+)"', text)
    base = rel.rsplit("/", 1)[0] + "/" if "/" in rel else ""
    audios = [base + s for s in srcs]
    total = sum(duration(DOCS / a) for a in audios)
    return {"title": html.unescape(title), "audios": audios, "minutes": round(total / 60)}


def length_of(mins: int) -> str:
    return f"{mins // 60}時間{mins % 60}分" if mins >= 60 else f"{mins}分"


def build_index() -> str:
    e = html.escape
    parts = []
    for sec, pages in CATALOG:
        parts.append(f'<h2 class="sec">{e(sec)}</h2>')
        if isinstance(pages, dict):  # まとめ表示: 合計時間の行 → 小見出しごとにトグル
            groups = []
            for label, rels in pages.items():
                infos = [(rel, page_info(rel)) for rel in rels]
                groups.append((label, infos, sum(i["minutes"] for _, i in infos)))
            parts.append('<p class="tot">' + " ／ ".join(
                f"{e(label)} {length_of(m)}" for label, _, m in groups) + "</p>")
            parts.append('<div class="grp">')
            for label, infos, m in groups:
                parts.append(f'<details class="gd"><summary>{e(label)}'
                             f'<span class="sub">{len(infos)}巻・{length_of(m)}</span></summary>')
                for rel, info in infos:
                    name = re.sub(r"^(初級|中級|上級)ドラマ", "", info["title"])
                    parts.append(
                        f'<a class="vol mini" href="{e(rel)}" data-audios="{e(",".join(info["audios"]))}">'
                        f'<b>{e(name)}</b><span class="sub">{length_of(info["minutes"])}</span></a>')
                parts.append('</details>')
            parts.append('</div>')
            continue
        for rel in pages:
            info = page_info(rel)
            n = len(info["audios"])
            length = length_of(info["minutes"])
            sub = (f"全{n}話・計{length}" if n > 1 else f"音声{length}") if n else "テキスト"
            parts.append(
                f'<a class="vol" href="{e(rel)}" data-audios="{e(",".join(info["audios"]))}">'
                f'<b>{e(info["title"])}</b><span class="sub">{sub}</span></a>')
    # 右上の言語バッジ → タイ人向け（日本語を学ぶ）版 /th。作り方は 001-phrase300/build_docs_th.py
    badge = ('.brand{position:relative}.lang-badge{position:absolute;top:2px;right:0;font-size:13px;'
             'padding:5px 11px;border-radius:999px;border:1px solid var(--accent);color:var(--accent);'
             'text-decoration:none;font-weight:600;background:var(--card)}')
    return head("タイ語リスニング", root="", style=badge) + f"""<header class="brand"><a class="lang-badge" href="th/index.html" lang="th">ภาษาไทย</a><img src="icons/icon-192.png" alt=""><h1>タイ語リスニング<small><span lang="th">ฟังภาษาไทยทุกวัน</span> ・ 毎日すこしずつ</small></h1></header>
{chr(10).join(parts)}
<details class="howto"><summary>使い方</summary>
<p>・<b>ホーム画面に追加</b>するとアプリになります（iPhone: Safariの共有ボタン →「ホーム画面に追加」）。</p>
<p>・電車で聞くなら、各巻のページで <b>「⬇ オフライン用に保存」</b>。保存はアプリ（ホーム画面から開いたほう）で押してください。Safariとアプリは保存場所が別です。</p>
<p>・止めた場所は自動で覚えます。話が終わると次の話へ自動で進みます。</p>
<p>・ロック画面からも 一時停止・±10秒 ができます。速度は下のプレーヤーの「1x」を押すと変わります。</p>
</details>
""" + foot()


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    for f in ("app.js", "app.css"):
        shutil.copyfile(HERE / f, DOCS / f)
    make_icons()
    (DOCS / "manifest.webmanifest").write_text(
        json.dumps(MANIFEST, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DOCS / "index.html").write_text(build_index(), encoding="utf-8")

    # sw.js: 全ページ＋共通ファイルを最初に保存。中身が変わればキャッシュ名も変わる
    files = sorted(p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*")
                   if p.is_file() and p.suffix in {".html", ".js", ".css", ".png", ".webmanifest"}
                   and p.name != "sw.js" and "sandbox" not in p.parts)
    h = hashlib.sha1()
    for f in files:
        h.update(f.encode() + (DOCS / f).read_bytes())
    shell = ["./"] + ["./" + f for f in files]
    (DOCS / "sw.js").write_text(
        SW % {"hash": h.hexdigest()[:10], "shell": json.dumps(shell, ensure_ascii=False, indent=2)},
        encoding="utf-8")
    print(f"docs/ のアプリ部分を作りました（ページ等 {len(files)} 件）")


if __name__ == "__main__":
    main()
