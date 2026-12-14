const CACHE = 'thai-phrases-v8';
const SHELL = [
  './', './index.html', './manifest.webmanifest',
  './001-phrase300/phrases.html',
  './002-ngsl/words.html',
  './003-word-phrase/drama.html',
  './003-word-phrase/drama_m1.html',
  './003-word-phrase/drama_m2.html',
  './003-word-phrase/drama_m3.html',
  './003-word-phrase/drama_m4.html',
  './003-word-phrase/drama_m5.html',
  './003-word-phrase/drama_m6.html',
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
