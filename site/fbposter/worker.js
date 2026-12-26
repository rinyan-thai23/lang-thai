// Facebook ページ（ญี่ปุ่นพูดได้เลย）にリールを毎日1本、自動で出す Worker。
// - 毎日 12:00 UTC（タイ 19:00）に cron で起動 → fb/queue.json から今日の分を探して投稿 → fb/log/<sid>.json に結果
// - GET /v/<file>.mp4 : Facebook が取りに来る動画（R2 の fb/v/）
// - GET /status?key=ADMIN_KEY : 予定と結果の一覧
// - POST /run?key=ADMIN_KEY&sid=T040&state=DRAFT|PUBLISHED : 手動で1本（テスト用）
// シークレット: FB_PAGE_TOKEN（期限なしのページ用トークン。Ryo が自分で入れる）, ADMIN_KEY
const G = 'https://graph.facebook.com';
const PAGE_NAME = 'ญี่ปุ่นพูดได้เลย';
const PRIVACY = `<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Privacy Policy</title>
<body style="font-family:sans-serif;max-width:700px;margin:auto;padding:20px;line-height:1.7">
<h1>Privacy Policy</h1><p>This app is used only by the owner of the Facebook Page "ญี่ปุ่นพูดได้เลย" to publish the owner's own videos to that Page.</p>
<p>It does not collect, store or share any personal data of other users. The only data it uses is the Page access token of the owner's own Page, kept in encrypted storage.</p>
<p>นโยบายความเป็นส่วนตัว: แอปนี้ใช้เฉพาะเจ้าของเพจ "ญี่ปุ่นพูดได้เลย" เพื่อโพสต์วิดีโอของตัวเองลงเพจ ไม่เก็บหรือแชร์ข้อมูลส่วนตัวของผู้ใช้อื่น</p>
<p>Data deletion: there is no user data to delete. Contact: via the Facebook Page.</p></body>`;

function bkkDate(d = new Date()) {
  return new Date(d.getTime() + 7 * 3600e3).toISOString().slice(0, 10);
}
async function getJSON(env, key) {
  const o = await env.BUCKET.get(key);
  return o ? o.json() : null;
}
async function fb(url, params, headers = {}) {
  const r = await fetch(url, { method: 'POST', headers, body: params ? new URLSearchParams(params) : undefined });
  const t = await r.text();
  let j; try { j = JSON.parse(t); } catch { j = { raw: t }; }
  if (!r.ok || j.error) throw new Error(`${r.status} ${JSON.stringify(j.error || j).slice(0, 500)}`);
  return { j, ver: r.headers.get('facebook-api-version') };
}
async function postReel(env, item, origin, state = 'PUBLISHED') {
  if (!env.FB_PAGE_TOKEN) throw new Error('FB_PAGE_TOKEN がありません');
  let token = env.FB_PAGE_TOKEN, kind = 'page';
  // ユーザー用トークンが入っていた場合は、そこからページ用トークンを取り出す（期限はユーザー用と同じになる）
  const acc = await (await fetch(`${G}/me/accounts?fields=id,name,access_token&access_token=${encodeURIComponent(token)}`)).json();
  if (!acc.error && acc.data?.length) {
    const pg = acc.data.find(p => p.name === PAGE_NAME) || acc.data[0];
    token = pg.access_token; kind = 'user→page';
  }
  const me = await (await fetch(`${G}/me?fields=id,name&access_token=${encodeURIComponent(token)}`)).json();
  if (me.error) throw new Error('token: ' + JSON.stringify(me.error));
  const start = await fb(`${G}/${me.id}/video_reels`, { upload_phase: 'start', access_token: token });
  const vid = start.j.video_id;
  const ver = start.ver || 'v23.0';
  await fb(`https://rupload.facebook.com/video-upload/${ver}/${vid}`, null,
    { Authorization: `OAuth ${token}`, file_url: `${origin}/v/${item.file}` });
  const fin = await fb(`${G}/${me.id}/video_reels`, {
    upload_phase: 'finish', video_id: vid, video_state: state, description: item.caption, access_token: token,
  });
  return { page: me.name, token_kind: kind, video_id: vid, state, api: ver, result: fin.j };
}
async function runOne(env, item, origin, state) {
  const log = { sid: item.sid, at: new Date().toISOString(), state };
  try { Object.assign(log, { ok: true }, await postReel(env, item, origin, state)); }
  catch (e) { Object.assign(log, { ok: false, error: String(e.message || e) }); }
  if (state === 'PUBLISHED') await env.BUCKET.put(`fb/log/${item.sid}.json`, JSON.stringify(log), { httpMetadata: { contentType: 'application/json' } });
  else await env.BUCKET.put(`fb/log/test-${item.sid}-${Date.now()}.json`, JSON.stringify(log));
  return log;
}

export default {
  async scheduled(event, env, ctx) {
    const q = await getJSON(env, 'fb/queue.json');
    if (!q) return;
    const today = bkkDate(new Date(event.scheduledTime));
    for (const item of q.items.filter(i => i.date === today)) {
      if (await env.BUCKET.head(`fb/log/${item.sid}.json`)) continue;  // 出したものは二度出さない
      ctx.waitUntil(runOne(env, item, q.origin, 'PUBLISHED'));
    }
  },
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith('/v/') && ['GET', 'HEAD'].includes(request.method)) {
      const obj = await env.BUCKET.get('fb' + decodeURIComponent(url.pathname), { range: request.headers });
      if (!obj) return new Response('Not Found', { status: 404 });
      const h = new Headers({ 'content-type': 'video/mp4', 'accept-ranges': 'bytes', etag: obj.httpEtag });
      let status = 200;
      if (obj.range && request.headers.has('range')) {
        const { offset = 0, length = obj.size - offset } = obj.range;
        h.set('content-range', `bytes ${offset}-${offset + length - 1}/${obj.size}`);
        h.set('content-length', String(length)); status = 206;
      } else h.set('content-length', String(obj.size));
      return new Response(request.method === 'HEAD' ? null : obj.body, { status, headers: h });
    }
    if (url.pathname === '/privacy') return new Response(PRIVACY, { headers: { 'content-type': 'text/html; charset=utf-8' } });
    if (!env.ADMIN_KEY || url.searchParams.get('key') !== env.ADMIN_KEY) return new Response('ญี่ปุ่นพูดได้เลย', { status: 200 });
    const q = await getJSON(env, 'fb/queue.json');
    if (url.pathname === '/status') {
      const logs = {};
      const l = await env.BUCKET.list({ prefix: 'fb/log/' });
      for (const o of l.objects) logs[o.key.slice(7, -5)] = await getJSON(env, o.key);
      return Response.json({ today: bkkDate(), token: !!env.FB_PAGE_TOKEN, items: q?.items.map(({ caption, ...r }) => r), logs });
    }
    if (url.pathname === '/run' && request.method === 'POST') {
      const item = q.items.find(i => i.sid === url.searchParams.get('sid'));
      if (!item) return Response.json({ error: 'no such sid' }, { status: 404 });
      return Response.json(await runOne(env, item, q.origin, url.searchParams.get('state') || 'DRAFT'));
    }
    return new Response('?', { status: 404 });
  },
};
