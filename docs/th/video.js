/* 001 フレーズ300 タイ人向け（日本語を学ぶ）動画モード  docs/th/video.html
 * video.js のタイ人向け版。タイ語（意味）→ 日本語×5（区切りごとに光る・ひらがな・タイ文字の読み・意味つき）。
 * 画面の文字はタイ語。localStorage は vth: で日本人向けと別に覚える。
 */
(() => {
  'use strict';
  const D = window.VTH;
  const ls = window.localStorage;
  const $ = (s) => document.querySelector(s);
  const LV = D.levels;
  const SPEEDS = [0.75, 1, 1.25];
  const fmt = (s) => { s = Math.max(0, Math.floor(s || 0)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };

  const q = new URLSearchParams(location.search);
  let lv = Math.min(2, Math.max(0, (+q.get('lv') || +ls.getItem('vth:lv') || 1) - 1));
  let startN = +q.get('n') || 0;

  const audio = new Audio();
  audio.preload = 'auto';
  let items = [], cur = -1, shownN = 0, lastSave = 0, wake = null, speed = +ls.getItem('vth:speed') || 1;
  const opt = { r: ls.getItem('vth:r') !== '0', k: ls.getItem('vth:k') !== '0', m: ls.getItem('vth:m') === '1',
    g: ls.getItem('vth:g') !== '0', j: ls.getItem('vth:j') !== '0' };

  // ───── 画面 ─────
  const lvBox = $('.vm-lv');
  LV.forEach((l, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = l.name;
    b.addEventListener('click', () => { if (i !== lv) { const p = !audio.paused; loadLevel(i); if (p) play(); } });
    lvBox.appendChild(b);
  });
  const elMeta = $('.vm-meta'), elJa = $('.vm-ja'), elWords = $('.vm-words'), elRep = $('.vm-rep'),
    elQ = $('.vm-q'), elBig = $('.vm-big'), seek = $('.vm-seek'), btnPlay = $('[data-a=toggle]'),
    btnSp = $('[data-a=speed]'), elNow = $('.vm-time .now'), elDur = $('.vm-time .dur'), elTap = $('.vm-tap'), elTip = $('.vm-tip');

  function applyOpt() {
    document.body.classList.toggle('no-r', !opt.r);
    document.body.classList.toggle('no-g', !opt.g);
    document.body.classList.toggle('no-k', !opt.k);
    document.body.classList.toggle('no-m', !opt.m);
    document.querySelectorAll('.vm-opt button').forEach((b) => b.classList.toggle('on', opt[b.dataset.o]));
  }
  document.querySelectorAll('.vm-opt button').forEach((b) => b.addEventListener('click', () => {
    opt[b.dataset.o] = !opt[b.dataset.o]; ls.setItem('vth:' + b.dataset.o, opt[b.dataset.o] ? '1' : '0');
    applyOpt(); shownN = 0; render(true);
  }));
  applyOpt();

  // 区切りの「重さ」= 声の長さの目安（かなの拍。小さいゃゅょ・記号は数えない）
  const weight = (kana) => kana.replace(/[ゃゅょャュョぁぃぅぇぉァィゥェォ、。？！?!,.～〜\s]/g, '').length + 0.8;

  function buildPhrase(n) {
    const p = D.phrases[n];
    elMeta.innerHTML = `<span>No.${n} ・ <b></b></span><span>${n - LV[lv].first + 1} / ${LV[lv].count}</span>`;
    elMeta.querySelector('b').textContent = p[0];
    elJa.textContent = p[1];
    elTip.textContent = p[3] ? '💡 ' + p[3] : '';
    elWords.innerHTML = '';
    const len = p[2].length;
    elWords.style.setProperty('--ts', (len > 22 ? 24 : len > 15 ? 28 : len > 9 ? 34 : 40) + 'px');
    let acc = 0; const ws = p[4].map((w) => weight(w[1])); const tot = ws.reduce((a, b) => a + b, 0);
    p[4].forEach((w, i) => {
      const d = document.createElement('div');
      d.className = 'vm-w';
      d.dataset.a = acc / tot; acc += ws[i]; d.dataset.b = acc / tot;
      d.innerHTML = `<span class="t" lang="ja"></span><span class="k" lang="ja"></span><span class="m"></span><span class="r"></span><span class="g"></span>`;
      d.children[0].textContent = w[0];
      d.children[1].textContent = w[1] !== w[0] ? w[1] : '';  // ひらがなだけの区切りは同じなので出さない
      d.children[2].textContent = w[2]; d.children[3].textContent = w[3]; d.children[4].textContent = w[4];
      elWords.appendChild(d);
    });
    shownN = n;
    if ('mediaSession' in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: p[2], artist: p[1], album: `ภาษาญี่ปุ่น 300 วลี ${LV[lv].name}` });
    }
  }

  // t 秒に当たる区間（最後に始まった区間）
  function find(t) {
    let lo = 0, hi = items.length - 1, r = -1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (items[m][3] <= t) { r = m; lo = m + 1; } else hi = m - 1; }
    return r;
  }
  const nOf = (it) => it && it[1];

  function render(force, at) {
    const t = at !== undefined ? at : now();
    const k = find(t);
    const it = items[Math.max(0, k)];
    if (!it) return;
    const kind = k < 0 ? 'an' : it[0];
    if (kind === 'an') {
      elBig.hidden = false; elBig.textContent = `${LV[lv].name} 100 วลี`;
      elJa.hidden = elWords.hidden = elQ.hidden = elTip.hidden = true; elRep.innerHTML = ''; elMeta.innerHTML = '';
      cur = k; return;
    }
    elBig.hidden = true; elJa.hidden = false; elWords.hidden = false;
    const n = nOf(it);
    if (n !== shownN || force) buildPhrase(n);
    // 段階: se(チャイム) → th(タイ語=意味) → ja×5
    const thIdx = kind === 'ja' ? it[2] : 0;
    elQ.hidden = thIdx > 0;
    elWords.hidden = thIdx === 0;
    elTip.hidden = thIdx === 0 || !elTip.textContent;
    elJa.classList.toggle('small', thIdx > 0);
    elJa.classList.toggle('hidden', (thIdx > 0 && !opt.j) || kind === 'se');
    elQ.textContent = kind === 'se' ? '♪' : '・・・';
    // 繰り返しの丸
    if (cur !== k || force) {
      let h = '';
      for (let i = 1; i <= 5; i++) h += `<i class="${i < thIdx ? 'on' : i === thIdx ? 'now' : ''}"></i>`;
      const sp = thIdx ? items[k][5] : 0;
      elRep.innerHTML = h + (thIdx ? `<span>${sp === 1 ? 'ปกติ' : sp + 'x'}</span>` : '<span>ญี่ปุ่น ×5</span>');
    }
    // 単語ハイライト（声の出ている間だけ、文字の重さで割り振る）
    const words = elWords.children;
    if (thIdx) {
      const f = (t - it[3]) / Math.max(0.1, it[4] - it[3]);
      for (const w of words) {
        const a = +w.dataset.a, b = +w.dataset.b;
        w.classList.toggle('cur', f >= a && f < b && f < 1);
        w.classList.toggle('done', f >= b || f >= 1);
      }
    }
    cur = k;
  }

  function tick() {
    render(false);
    if (!seeking && audio.duration) {
      seek.value = audio.currentTime / audio.duration * 1000;
      elNow.textContent = fmt(audio.currentTime);
    }
    const ms = Date.now();
    if (ms - lastSave > 3000) { lastSave = ms; ls.setItem('vth:pos' + lv, audio.currentTime.toFixed(1)); }
    if (!audio.paused) requestAnimationFrame(tick);
  }

  // n: 省略=前回の続き / 0=最初から / 番号=そのフレーズから
  function loadLevel(i, n) {
    lv = i; ls.setItem('vth:lv', String(i + 1));
    lvBox.querySelectorAll('button').forEach((b, j) => b.classList.toggle('on', j === i));
    items = LV[i].items;
    audio.src = LV[i].src;
    audio.playbackRate = speed;
    let t = n === undefined ? (+ls.getItem('vth:pos' + i) || 0) : 0;
    if (n) { const s = items.find((x) => x[0] === 'se' && x[1] === n); if (s) t = s[3]; }
    shownN = 0; cur = -1;
    elDur.textContent = fmt(LV[i].total);
    showAt(t);
  }
  let pendingT = 0;
  const now = () => (audio.readyState >= 1 ? audio.currentTime : pendingT);
  function setT(t) { if (audio.readyState >= 1) { audio.currentTime = t; pendingT = 0; } else pendingT = t; }
  // 読み込み前でも画面は出しておく
  function showAt(t) {
    setT(t);
    render(true, t);
    seek.value = t / LV[lv].total * 1000; elNow.textContent = fmt(t);
  }
  audio.addEventListener('loadedmetadata', () => {
    if (pendingT) { audio.currentTime = pendingT; pendingT = 0; }
    audio.playbackRate = speed;
  });

  function play() { audio.play().catch(() => {}); }
  function jumpPhrase(d) {
    const k = Math.max(0, find(now()));
    const n = (items[k][0] === 'an' ? LV[lv].first - 1 : items[k][1]) + d;
    // 現在の文の頭から2秒以上たっていたら「戻る」はまずこの文の頭へ
    let target = n;
    if (d < 0) {
      const s = items.find((x) => x[0] === 'se' && x[1] === n + 1);
      if (s && now() - s[3] > 2) target = n + 1;
    }
    const s = items.find((x) => x[0] === 'se' && x[1] === target);
    if (s) setT(s[3]);
    else if (d > 0 && lv < 2) { const p = !audio.paused; loadLevel(lv + 1, 0); if (p) play(); }
    else if (d < 0) setT(0);
    shownN = 0; render(true);
  }
  function again() {
    const k = Math.max(0, find(now())); const n = items[k][1];
    const s = items.find((x) => x[0] === 'ja' && x[1] === n && x[2] === 1);
    if (s) { setT(Math.max(0, s[3] - 0.3)); render(true); if (audio.paused) play(); }
  }

  // ───── 操作 ─────
  let seeking = false;
  seek.addEventListener('input', () => { seeking = true; elNow.textContent = fmt(seek.value / 1000 * (audio.duration || LV[lv].total)); });
  seek.addEventListener('change', () => { setT(seek.value / 1000 * (audio.duration || LV[lv].total)); seeking = false; render(true); });
  document.querySelector('.vm-row').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    const a = b.dataset.a;
    if (a === 'toggle') audio.paused ? play() : audio.pause();
    if (a === 'prev') jumpPhrase(-1);
    if (a === 'next') jumpPhrase(1);
    if (a === 'again') again();
    if (a === 'speed') {
      speed = SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length] || 1;
      audio.playbackRate = speed; ls.setItem('vth:speed', String(speed)); btnSp.textContent = speed + 'x';
    }
  });
  $('.vm-stage').addEventListener('click', () => { audio.paused ? play() : audio.pause(); });
  btnSp.textContent = speed + 'x';

  async function lock() {
    try { if ('wakeLock' in navigator && !wake && document.visibilityState === 'visible') {
      wake = await navigator.wakeLock.request('screen'); wake.addEventListener('release', () => { wake = null; }); } } catch (_) {}
  }
  audio.addEventListener('play', () => { btnPlay.textContent = '⏸'; elTap.hidden = true; lock(); requestAnimationFrame(tick); });
  audio.addEventListener('pause', () => {
    btnPlay.textContent = '▶'; ls.setItem('vth:pos' + lv, audio.currentTime.toFixed(1));
    if (wake) { wake.release().catch(() => {}); wake = null; }
  });
  audio.addEventListener('seeked', () => render(true));
  audio.addEventListener('ended', () => {
    ls.setItem('vth:pos' + lv, '0');
    if (lv < 2) { loadLevel(lv + 1, 0); play(); }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible' && !audio.paused) lock();
    ls.setItem('vth:pos' + lv, now().toFixed(1));
  });
  if ('mediaSession' in navigator) {
    const ms = navigator.mediaSession;
    ms.setActionHandler('play', play);
    ms.setActionHandler('pause', () => audio.pause());
    ms.setActionHandler('previoustrack', () => jumpPhrase(-1));
    ms.setActionHandler('nexttrack', () => jumpPhrase(1));
  }

  loadLevel(lv, startN || undefined);
})();
