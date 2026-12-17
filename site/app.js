/* タイ語リスニング 共通スクリプト（全ページで読み込む）
 * - ページ内の <audio> を「再生ボタン＋画面下のプレーヤー」に置きかえる
 * - 続きから再生 / 次の話へ自動 / 再生速度 / ±10秒 / ロック画面の操作
 * - 聞き終わった話に ✓ / 巻ごとの「オフライン用に保存」
 * - 目次ページでは「続きから」と進み具合・保存済みを表示
 */
(() => {
  'use strict';
  const ROOT = new URL('.', document.currentScript.src);  // docs/
  const AUDIO_CACHE = 'thai-audio-v1';                     // sw.js と同じ名前
  const SPEEDS = [0.75, 0.9, 1, 1.25, 1.5];
  const ls = window.localStorage;
  // ボタン等の文字。<html lang="th"> のページ（/th タイ人向け）はタイ語
  const TH = document.documentElement.lang === 'th';
  const T = TH ? {
    play: '▶ เล่น', pause: '⏸ หยุด', cont: 'ต่อจาก ', heard: '  ✓ฟังแล้ว', back10: 'ย้อน 10 วินาที', fwd10: 'ข้าม 10 วินาที',
    playL: 'เล่น', artist: 'ภาษาญี่ปุ่น 300 วลี', saved: '✓ บันทึกแล้ว (ฟังได้แม้ไม่มีเน็ต)', del: 'ลบ',
    save: (n, mb) => `⬇ บันทึกไว้ฟังออฟไลน์ (${n} ไฟล์${mb ? ' ・ประมาณ ' + mb + 'MB' : ''})`,
    part: (n, m) => `บันทึกแล้ว ${n}/${m}`, saving: (i, m) => `กำลังบันทึก… ${i}/${m}`,
    fail: 'บันทึกไม่สำเร็จ ลองกดอีกครั้งตอนสัญญาณดี (จะบันทึกต่อจากเดิม)', resume: '▶ ฟังต่อ', all: ' ครบ', off: '⬇บันทึกแล้ว',
  } : {
    play: '▶ 再生', pause: '⏸ 一時停止', cont: '続き ', heard: '  ✓聞いた', back10: '10秒戻る', fwd10: '10秒進む',
    playL: '再生', artist: 'タイ語リスニング', saved: '✓ 保存済み（電波がなくても聞けます）', del: '削除',
    save: (n, mb) => `⬇ オフライン用に保存（${n}本${mb ? '・約' + mb + 'MB' : ''}）`,
    part: (n, m) => `${n}/${m} 保存済み`, saving: (i, m) => `保存中… ${i}/${m}`,
    fail: '保存に失敗しました。電波の良い所でもう一度押してください（続きから保存します）', resume: '▶ 続きを聞く', all: ' 完了', off: '⬇保存済',
  };
  const keyOf = (u) => new URL(u, location.href).pathname;
  const isDone = (u) => ls.getItem('done:' + keyOf(u)) === '1';
  const getPos = (u) => +ls.getItem('pos:' + keyOf(u)) || 0;
  const fmt = (s) => {
    s = Math.max(0, Math.floor(s || 0));
    const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = String(s % 60).padStart(2, '0');
    return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`;
  };

  if ('serviceWorker' in navigator) navigator.serviceWorker.register(new URL('sw.js', ROOT)).catch(() => {});

  async function cachedCount(urls) {
    if (!('caches' in window)) return 0;
    try {
      const c = await caches.open(AUDIO_CACHE);
      const hits = await Promise.all(urls.map((u) => c.match(u)));
      return hits.filter(Boolean).length;
    } catch (_) { return 0; }
  }

  // ───────── プレーヤー（音声のあるページ） ─────────
  function initPlayer(audios) {
    const album = (document.querySelector('h1') || {}).textContent || document.title;
    const player = new Audio();
    player.preload = 'auto';
    let cur = null, pendingSeek = 0, lastSave = 0;
    let speed = +ls.getItem('speed') || 1;

    const tracks = audios.map((a, i) => {
      const src = new URL(a.getAttribute('src'), location.href).href;
      const ep = a.closest('details[id]');
      const title = a.dataset.title || document.title;
      const row = document.createElement('div');
      row.className = 'trk';
      row.innerHTML = `<button class="pl" type="button">${T.play}</button><span class="st"></span>`;
      a.replaceWith(row);
      const t = { i, src, ep, title, row, dur: +a.dataset.dur || 0,
        btn: row.querySelector('.pl'), st: row.querySelector('.st') };
      t.btn.addEventListener('click', () => {
        if (cur === t) { player.paused ? player.play() : player.pause(); }
        else { load(t); player.play(); }
      });
      return t;
    });

    // 画面下のプレーヤー
    const bar = document.createElement('div');
    bar.id = 'pbar';
    bar.hidden = true;
    bar.innerHTML = '<div class="pt"></div><input class="seek" type="range" min="0" max="1000" value="0">' +
      '<div class="row"><span class="tm now">0:00</span>' +
      `<button type="button" data-a="back" aria-label="${T.back10}">↺10</button>` +
      `<button type="button" data-a="toggle" class="big" aria-label="${T.playL}">▶</button>` +
      `<button type="button" data-a="fwd" aria-label="${T.fwd10}">10↻</button>` +
      '<button type="button" data-a="speed" class="sp">1x</button>' +
      '<span class="tm dur">0:00</span></div>';
    document.body.appendChild(bar);
    const $ = (s) => bar.querySelector(s);
    const seek = $('.seek');
    let seeking = false;
    seek.addEventListener('input', () => { seeking = true; $('.now').textContent = fmt(seek.value / 1000 * (player.duration || 0)); });
    seek.addEventListener('change', () => { if (player.duration) player.currentTime = seek.value / 1000 * player.duration; seeking = false; });
    bar.addEventListener('click', (e) => {
      const a = e.target.closest('button') && e.target.closest('button').dataset.a;
      if (a === 'toggle') player.paused ? player.play() : player.pause();
      if (a === 'back') skip(-10);
      if (a === 'fwd') skip(10);
      if (a === 'speed') setSpeed(SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length] || 1);
    });

    function skip(sec) {
      player.currentTime = Math.max(0, Math.min((player.duration || 0) - 0.5, player.currentTime + sec));
    }
    function setSpeed(s) {
      speed = s;
      ls.setItem('speed', s);
      player.defaultPlaybackRate = s;
      player.playbackRate = s;
      $('.sp').textContent = s + 'x';
    }
    setSpeed(speed);

    function save() {
      if (!cur || !player.duration) return;
      const t = player.currentTime;
      if (t > 3 && t < player.duration - 3) ls.setItem('pos:' + keyOf(cur.src), t.toFixed(1));
    }

    function load(t) {
      if (cur === t) return;
      save();
      cur = t;
      player.src = t.src;
      pendingSeek = getPos(t.src);
      ls.setItem('last', JSON.stringify({
        href: location.pathname + (t.ep ? '#' + t.ep.id : ''), title: t.title, album }));
      $('.pt').textContent = album + ' ／ ' + t.title;
      $('.dur').textContent = fmt(t.dur);
      seek.value = 0;
      bar.hidden = false;
      if (t.ep) t.ep.open = true;
      setMeta();
      refresh();
    }

    function setMeta() {
      if (!('mediaSession' in navigator) || !cur) return;
      try {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: cur.title, artist: T.artist, album,
          artwork: [{ src: new URL('icons/icon-512.png', ROOT).href, sizes: '512x512', type: 'image/png' }] });
      } catch (_) {}
    }
    if ('mediaSession' in navigator) {
      const ms = navigator.mediaSession;
      const h = (n, f) => { try { ms.setActionHandler(n, f); } catch (_) {} };
      h('play', () => player.play());
      h('pause', () => player.pause());
      h('seekbackward', (d) => skip(-(d.seekOffset || 10)));
      h('seekforward', (d) => skip(d.seekOffset || 10));
      h('seekto', (d) => { player.currentTime = d.seekTime; });
      // 前/次の曲ボタンは付けない（iPhoneのロック画面で ±10秒 ボタンを出すため）
    }

    player.addEventListener('loadedmetadata', () => {
      player.playbackRate = speed;  // iPhoneは読み込みで速度が戻るので再設定
      if (pendingSeek && pendingSeek < player.duration - 3) player.currentTime = pendingSeek;
      pendingSeek = 0;
      $('.dur').textContent = fmt(player.duration);
    });
    player.addEventListener('timeupdate', () => {
      if (!seeking && player.duration) {
        seek.value = Math.round(player.currentTime / player.duration * 1000);
        $('.now').textContent = fmt(player.currentTime);
      }
      const now = Date.now();
      if (now - lastSave > 5000) {
        lastSave = now;
        save();
        if (cur) cur.st.textContent = T.cont + fmt(player.currentTime) + (cur.dur ? ' / ' + fmt(cur.dur) : '');
        try {
          if (player.duration && navigator.mediaSession && navigator.mediaSession.setPositionState)
            navigator.mediaSession.setPositionState({ duration: player.duration, playbackRate: player.playbackRate, position: Math.min(player.currentTime, player.duration) });
        } catch (_) {}
      }
    });
    player.addEventListener('play', refresh);
    player.addEventListener('pause', () => { save(); refresh(); });
    player.addEventListener('ended', () => {
      ls.setItem('done:' + keyOf(cur.src), '1');
      ls.removeItem('pos:' + keyOf(cur.src));
      const next = tracks[cur.i + 1];
      if (next) {
        load(next);
        player.play().catch(() => {});
        if (document.visibilityState === 'visible' && next.ep)
          next.ep.querySelector('summary').scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else refresh();
    });
    document.addEventListener('visibilitychange', save);
    window.addEventListener('pagehide', save);

    function refresh() {
      const playing = !player.paused;
      $('[data-a=toggle]').textContent = playing ? '⏸' : '▶';
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = playing ? 'playing' : 'paused';
      for (const t of tracks) {
        const on = t === cur;
        t.row.classList.toggle('cur', on);
        t.btn.textContent = on && playing ? T.pause : T.play;
        const p = on ? player.currentTime : getPos(t.src);
        const done = isDone(t.src);
        t.st.textContent = (p > 3 ? T.cont + fmt(p) + (t.dur ? ' / ' + fmt(t.dur) : '')
          : (t.dur ? fmt(t.dur) : '')) + (done ? T.heard : '');
        if (t.ep) t.ep.classList.toggle('done', done);
      }
    }
    refresh();

    // URLの #ch3 などで開いたら、その話を開いて再生待ちにする（目次の「続きから」）
    const target = location.hash && tracks.find((t) => t.ep && '#' + t.ep.id === location.hash);
    if (target) {
      load(target);
      setTimeout(() => target.ep.scrollIntoView({ block: 'start' }), 50);
    }

    initDownload(tracks.map((t) => t.src));
  }

  // ───────── 巻ごとの保存（オフライン用） ─────────
  function initDownload(urls) {
    if (!('caches' in window)) return;
    const box = document.createElement('div');
    box.className = 'dl';
    const h1 = document.querySelector('h1');
    if (h1) (h1.closest('header') || h1).after(box); else document.body.prepend(box);
    let size = 0;

    async function show() {
      const n = await cachedCount(urls);
      box.classList.toggle('saved', n === urls.length);
      if (n === urls.length) {
        box.innerHTML = `<span class="msg">${T.saved}</span><button type="button" class="rm">${T.del}</button>`;
      } else {
        const mb = size ? Math.round(size / 1048576) : 0;
        box.innerHTML = `<button type="button" class="get">${T.save(urls.length, mb)}</button>` +
          (n ? `<span class="msg">${T.part(n, urls.length)}</span>` : '');
      }
    }
    // 合計サイズ（表示用）
    Promise.all(urls.map((u) => fetch(u, { method: 'HEAD' })
      .then((r) => +r.headers.get('content-length') || 0).catch(() => 0)))
      .then((s) => { size = s.reduce((a, b) => a + b, 0); show(); });
    show();

    box.addEventListener('click', async (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      const c = await caches.open(AUDIO_CACHE);
      if (b.classList.contains('rm')) {
        await Promise.all(urls.map((u) => c.delete(u)));
        return show();
      }
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
      b.disabled = true;
      let i = 0;
      try {
        for (const u of urls) {
          i++;
          b.textContent = T.saving(i, urls.length);
          if (await c.match(u)) continue;
          const r = await fetch(u, { cache: 'no-store' });
          if (!r.ok) throw new Error(r.status);
          await c.put(u, r);
        }
        show();
      } catch (_) {
        await show();
        box.insertAdjacentHTML('beforeend', `<span class="msg">${T.fail}</span>`);
      }
    });
  }

  // ───────── 目次ページ ─────────
  function initIndex() {
    const box = document.getElementById('resume');
    try {
      const last = JSON.parse(ls.getItem('last') || 'null');
      if (box && last) {
        box.innerHTML = `<a class="resume" href="${last.href}"><span>${T.resume}</span>` +
          `<b></b><span class="al"></span></a>`;
        box.querySelector('b').textContent = last.title;
        box.querySelector('.al').textContent = last.album;
      }
    } catch (_) {}
    for (const a of document.querySelectorAll('a.vol[data-audios]')) {
      const urls = a.dataset.audios.split(',').filter(Boolean).map((p) => new URL(p, ROOT).href);
      const done = urls.filter(isDone).length;
      if (done) a.querySelector('.sub').insertAdjacentHTML('beforeend',
        `<span class="prog">✓ ${done}/${urls.length}${done === urls.length ? T.all : ''}</span>`);
      cachedCount(urls).then((n) => {
        if (n && n === urls.length) a.querySelector('.sub').insertAdjacentHTML('beforeend', `<span class="off">${T.off}</span>`);
      });
    }
  }

  const audios = [...document.querySelectorAll('audio[src]')];
  if (audios.length) initPlayer(audios);
  if (document.querySelector('a.vol[data-audios]')) initIndex();
})();
