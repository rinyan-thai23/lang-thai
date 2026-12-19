// 自動生成（site/build_site.py）。手で直さない。
const CACHE = 'thai-pages-f0dd0bf13e';
const AUDIO = 'thai-audio-v1';  // 「オフライン用に保存」した音声。更新しても消さない
const SHELL = [
  "./",
  "./001-phrase300/phrases.html",
  "./001-phrase300/shorts.html",
  "./001-phrase300/video-data.js",
  "./001-phrase300/video.html",
  "./001-phrase300/video.js",
  "./002-thai-word-story-tts/drama.html",
  "./002-thai-word-story-tts/drama_a1.html",
  "./002-thai-word-story-tts/drama_a10.html",
  "./002-thai-word-story-tts/drama_a2.html",
  "./002-thai-word-story-tts/drama_a3.html",
  "./002-thai-word-story-tts/drama_a4.html",
  "./002-thai-word-story-tts/drama_a5.html",
  "./002-thai-word-story-tts/drama_a6.html",
  "./002-thai-word-story-tts/drama_a7.html",
  "./002-thai-word-story-tts/drama_a8.html",
  "./002-thai-word-story-tts/drama_a9.html",
  "./002-thai-word-story-tts/drama_m1.html",
  "./002-thai-word-story-tts/drama_m2.html",
  "./002-thai-word-story-tts/drama_m3.html",
  "./002-thai-word-story-tts/drama_m4.html",
  "./002-thai-word-story-tts/drama_m5.html",
  "./002-thai-word-story-tts/drama_m6.html",
  "./002-thai-word-story-tts/drama_m7.html",
  "./003-thai-letters/01.html",
  "./003-thai-letters/02.html",
  "./003-thai-letters/03.html",
  "./003-thai-letters/04.html",
  "./003-thai-letters/05.html",
  "./003-thai-letters/06.html",
  "./003-thai-letters/07.html",
  "./003-thai-letters/08.html",
  "./003-thai-letters/09.html",
  "./003-thai-letters/10.html",
  "./003-thai-letters/11.html",
  "./003-thai-letters/12.html",
  "./003-thai-letters/13.html",
  "./003-thai-letters/14.html",
  "./003-thai-letters/15.html",
  "./003-thai-letters/16.html",
  "./003-thai-letters/17.html",
  "./003-thai-letters/18.html",
  "./003-thai-letters/19.html",
  "./003-thai-letters/20.html",
  "./003-thai-letters/21.html",
  "./003-thai-letters/22.html",
  "./003-thai-letters/23.html",
  "./003-thai-letters/24.html",
  "./003-thai-letters/25.html",
  "./003-thai-letters/26.html",
  "./003-thai-letters/27.html",
  "./003-thai-letters/28.html",
  "./003-thai-letters/29.html",
  "./003-thai-letters/30.html",
  "./003-thai-letters/31.html",
  "./003-thai-letters/32.html",
  "./003-thai-letters/33.html",
  "./003-thai-letters/34.html",
  "./003-thai-letters/35.html",
  "./003-thai-letters/36.html",
  "./003-thai-letters/37.html",
  "./003-thai-letters/38.html",
  "./003-thai-letters/39.html",
  "./003-thai-letters/40.html",
  "./003-thai-letters/41.html",
  "./003-thai-letters/42.html",
  "./003-thai-letters/43.html",
  "./003-thai-letters/44.html",
  "./003-thai-letters/column/01-vowels.html",
  "./003-thai-letters/column/02-read-first.html",
  "./003-thai-letters/column/03-rare.html",
  "./003-thai-letters/column/04-tones.html",
  "./003-thai-letters/column/05-lookalike.html",
  "./003-thai-letters/index.html",
  "./003-thai-letters/letters.js",
  "./004-thai-5000/index.html",
  "./004-thai-5000/w4.css",
  "./004-thai-5000/w4.js",
  "./app.css",
  "./app.js",
  "./icons/apple-touch-icon.png",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/icon-maskable-512.png",
  "./index.html",
  "./manifest.webmanifest",
  "./th/index.html",
  "./th/manifest.webmanifest",
  "./th/video-data.js",
  "./th/video.html",
  "./th/video.js"
];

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
