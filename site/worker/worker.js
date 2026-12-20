// R2 のファイルをそのまま配るだけの Worker。PREFIX（ja / th）でサイトを分ける。
export default {
  async fetch(request, env) {
    if (!['GET', 'HEAD'].includes(request.method)) return new Response('Method Not Allowed', { status: 405 });
    const url = new URL(request.url);
    let path = decodeURIComponent(url.pathname);
    if (path.endsWith('/')) path += 'index.html';
    const key = env.PREFIX + path;

    let obj = await env.BUCKET.get(key, { range: request.headers, onlyIf: request.headers });
    if (obj === null && !/\.[a-z0-9]+$/i.test(path)) {
      return Response.redirect(url.origin + url.pathname + '/' + url.search, 301);  // /foo → /foo/
    }
    if (obj === null) return new Response('Not Found', { status: 404, headers: { 'content-type': 'text/plain' } });

    const h = new Headers();
    obj.writeHttpMetadata(h);
    h.set('etag', obj.httpEtag);
    h.set('accept-ranges', 'bytes');
    // ページ類は毎回確認、音声・画像は1日キャッシュ
    h.set('cache-control', /\.(mp3|mp4|png|jpe?g|webp|woff2?)$/i.test(path) ? 'public, max-age=86400' : 'no-cache');
    if (path.endsWith('sw.js')) h.set('service-worker-allowed', '/');

    if (!('body' in obj)) return new Response(null, { status: 304, headers: h });  // onlyIf に一致
    let status = 200;
    if (obj.range && request.headers.has('range')) {
      const { offset = 0, length = obj.size - offset } = obj.range;
      h.set('content-range', `bytes ${offset}-${offset + length - 1}/${obj.size}`);
      h.set('content-length', String(length));
      status = 206;
    } else h.set('content-length', String(obj.size));
    return new Response(request.method === 'HEAD' ? null : obj.body, { status, headers: h });
  },
};
