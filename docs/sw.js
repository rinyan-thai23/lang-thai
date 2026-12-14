const CACHE = 'thai-phrases-v10';
const SHELL = [
  './', './index.html', './manifest.webmanifest',
  './001-phrase300/phrases.html',
  './002-thai-word-story-tts/drama.html',
  './002-thai-word-story-tts/drama_m1.html',
  './002-thai-word-story-tts/drama_m2.html',
  './002-thai-word-story-tts/drama_m3.html',
  './002-thai-word-story-tts/drama_m4.html',
  './002-thai-word-story-tts/drama_m5.html',
  './002-thai-word-story-tts/drama_m6.html',
  './002-thai-word-story-tts/drama_m7.html',
  './002-thai-word-story-tts/drama_a1.html',
  './002-thai-word-story-tts/drama_a2.html',
  './002-thai-word-story-tts/drama_a3.html',
  './002-thai-word-story-tts/drama_a4.html',
  './002-thai-word-story-tts/drama_a5.html',
  './002-thai-word-story-tts/drama_a6.html',
  './002-thai-word-story-tts/drama_a7.html',
  './002-thai-word-story-tts/drama_a8.html',
  './002-thai-word-story-tts/drama_a9.html',
  './002-thai-word-story-tts/drama_a10.html',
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
