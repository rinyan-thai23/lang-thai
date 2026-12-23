// ポッドキャスト「聞くだけタイ語ドラマ」を配る Worker（lang-thai-podcast）。
// - GET /drama.xml      : 番組データ（RSS）。R2 の podcast/drama/episodes.json から、公開日が来た回だけを並べる
//                         → 全部アップしておけば、毎日1話ずつ勝手に増える（cron もいらない）
// - GET /drama/<file>   : 音声とカバー画像（R2 の podcast/drama/）
// show.email は、Spotify・YouTube の持ち主確認のときだけ publish.py --email で入れる（RSS は誰でも見られるため）
const PRE = 'podcast/drama/';
const DAY = 86400e3;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&apos;');
const hms = (s) => [s / 3600, (s % 3600) / 60, s % 60].map((n) => String(Math.floor(n)).padStart(2, '0')).join(':');

// i番目（0から）の公開日時。最初の show.first 話は同時、あとは毎日1話
export function pubTime(show, i) {
  const start = Date.parse(show.start);
  return i < show.first ? start + i * 60e3 : start + (i - show.first + 1) * DAY;
}

export function feed({ show, episodes }, origin, now) {
  const base = `${origin}/drama/`;
  const items = episodes.map((e, i) => ({ ...e, at: pubTime(show, i) })).filter((e) => e.at <= now).reverse().map((e) => {
    const page = `${e.page}#ch${e.episode}`;
    const html = `<p>${esc(e.summary)}</p><p>今日の3語</p><ul>${e.words.map(([t, j]) => `<li>${esc(t)}（${esc(j)}）</li>`).join('')}</ul>`
      + `<p>台本と日本語訳（無料）<br><a href="${esc(page)}">${esc(page)}</a></p><p>${esc(show.ai)}</p>`;
    return `<item>
<title>${esc(e.title)}</title>
<itunes:title>${esc(e.title)}</itunes:title>
<guid isPermaLink="false">${esc(e.guid)}</guid>
<pubDate>${new Date(e.at).toUTCString()}</pubDate>
<link>${esc(page)}</link>
<description><![CDATA[${html}]]></description>
<enclosure url="${esc(base + e.file)}" length="${e.bytes}" type="audio/mpeg"/>
<itunes:duration>${hms(e.seconds)}</itunes:duration>
<itunes:season>${e.season}</itunes:season>
<itunes:episode>${e.episode}</itunes:episode>
<itunes:episodeType>full</itunes:episodeType>
<itunes:explicit>false</itunes:explicit>
</item>`;
  });
  const mail = show.email ? `<itunes:owner><itunes:name>${esc(show.author)}</itunes:name><itunes:email>${esc(show.email)}</itunes:email></itunes:owner>\n` : '';
  return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>${esc(show.title)}</title>
<link>${esc(show.link)}</link>
<atom:link href="${esc(origin)}/drama.xml" rel="self" type="application/rss+xml"/>
<language>ja</language>
<copyright>${esc(show.author)}</copyright>
<description>${esc(show.description + '\n\n' + show.ai)}</description>
<itunes:author>${esc(show.author)}</itunes:author>
${mail}<itunes:image href="${esc(base)}cover.jpg"/>
<itunes:category text="Education"><itunes:category text="Language Learning"/></itunes:category>
<itunes:explicit>false</itunes:explicit>
<itunes:type>serial</itunes:type>
${items.join('\n')}
</channel>
</rss>
`;
}

export default {
  async fetch(request, env) {
    if (!['GET', 'HEAD'].includes(request.method)) return new Response('Method Not Allowed', { status: 405 });
    const url = new URL(request.url);
    const isHead = request.method === 'HEAD';
    if (url.pathname === '/drama.xml') {
      const o = await env.BUCKET.get(PRE + 'episodes.json');
      if (!o) return new Response('Not Found', { status: 404 });
      const xml = feed(await o.json(), url.origin, Date.now());
      return new Response(isHead ? null : xml, { headers: { 'content-type': 'application/rss+xml; charset=utf-8', 'cache-control': 'public, max-age=600' } });
    }
    const m = /^\/drama\/([a-z0-9]+\.(?:mp3|jpg))$/.exec(url.pathname);
    if (!m) return new Response('Not Found', { status: 404 });
    const obj = await env.BUCKET.get(PRE + m[1], { range: request.headers });
    if (!obj) return new Response('Not Found', { status: 404 });
    const h = new Headers({ 'content-type': m[1].endsWith('.mp3') ? 'audio/mpeg' : 'image/jpeg', 'accept-ranges': 'bytes',
      etag: obj.httpEtag, 'cache-control': 'public, max-age=86400' });
    let status = 200;
    if (obj.range && request.headers.has('range')) {
      const { offset = 0, length = obj.size - offset } = obj.range;
      h.set('content-range', `bytes ${offset}-${offset + length - 1}/${obj.size}`);
      h.set('content-length', String(length));
      status = 206;
    } else h.set('content-length', String(obj.size));
    return new Response(isHead ? null : obj.body, { status, headers: h });
  },
};
