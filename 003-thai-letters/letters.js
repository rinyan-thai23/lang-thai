/* 003 タイ文字: 音声（タップで再生）と「音と文字の合体」アニメ */
(() => {
  'use strict';
  const au = new Audio();
  let playingEl = null;
  function play(src, el) {
    if (playingEl) playingEl.classList.remove('on');
    playingEl = el || null;
    if (el) el.classList.add('on');
    au.muted = false; au.src = src; au.currentTime = 0;
    (window.__log = window.__log || []).push({ t: Date.now(), a: src });
    return au.play().catch(() => {});
  }
  au.addEventListener('ended', () => { if (playingEl) playingEl.classList.remove('on'); });

  // タップで再生（LEVEL 14 は「かくす」の表示切替もあるので両方）
  for (const el of document.querySelectorAll('[data-a]')) {
    el.addEventListener('click', () => { if (stage) stop(); play(el.dataset.a, el); });
  }

  // ── 合体アニメ ──
  const stage = document.querySelector('.stage');
  if (!stage) return;
  const seq = JSON.parse(document.getElementById('combo-data').textContent);
  const $ = (q) => stage.querySelector(q);
  const C = $('.pc.c'), V = $('.pc.v'), S = $('.box .s'), R = $('.rd'), LAB = $('.lab'), CNT = $('.cnt'), BTN = $('.play');
  let i = 0, run = false, timer = 0, token = 0;
  const wait = (ms) => new Promise((r) => { timer = setTimeout(r, ms); });
  const TONE = /[่-๋]/, CONS = /[ก-ฮ]/;
  const esc = (t) => t.replace(/[&<>]/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[m]);
  // 合体後の音節を色分け：子音=金、母音=藍、声調記号=ピンク。
  // 上下につく記号は子音と同じかたまりで描かれ、1文字ずつ色を変えられないので、3枚重ねにする：
  //  下=全部ピンク / 中=声調記号を抜いて藍 / 上=上下の記号を全部抜いて子音だけ金
  const MARKS = /[ัิ-ฺ็-๎]/g;
  function colorize(syl, cons) {
    const top = [...syl.replace(MARKS, '')].map((ch) => `<span class="${ch === cons ? 'c' : 'x'}">${esc(ch)}</span>`).join('');
    return `<span class="l t">${esc(syl)}</span><span class="l v">${esc(syl.replace(/[่-๋]/g, ''))}</span><span class="l">${top}</span>`;
  }
  // 単語用：1文字ずつの種類（c/v/t/x）で色分け。下=灰 / ピンク(์抜き) / 藍(声調も抜き) / 上=字だけ（種類の色）
  function colorMask(w, mask) {
    const cs = [...w], ms = [...mask];
    const pick = (f) => cs.filter((ch, j) => f(ch, ms[j])).join('');
    const top = cs.map((ch, j) => (/[ัิ-ฺ็-๎]/.test(ch) ? '' : `<span class="${{ c: 'c', v: 'vv', x: 'g', r: 'r' }[ms[j]] || 'x'}">${esc(ch)}</span>`)).join('');
    return `<span class="l g">${esc(w)}</span><span class="l t">${esc(pick((ch) => ch !== '์'))}</span>` +
      `<span class="l v">${esc(pick((ch) => ch !== '์' && !TONE.test(ch)))}</span><span class="l">${top}</span>`;
  }
  let CARDS = null;
  function fit(el, max) {          // はみ出すときだけ字を小さく
    el.style.fontSize = '';
    const w = el.offsetWidth;
    if (w > max) el.style.fontSize = `${parseFloat(getComputedStyle(el).fontSize) * max / w}px`;
  }
  function showCards(it) {
    if (!CARDS) { CARDS = document.createElement('span'); CARDS.className = 'cards'; $('.box').appendChild(CARDS); }
    CARDS.innerHTML = it.cards.map((c, j) => (c.k === 'sep' ? '<i class="sep"></i>' :
      `${j && it.cards[j - 1].k !== 'sep' ? '<i>+</i>' : ''}<b class="k${c.k}" style="animation-delay:${j * 60}ms">${esc(c.t)}</b>`)).join('');
    const W = $('.box').clientWidth * .94;
    fit(CARDS, W);
    S.innerHTML = colorMask(it.s, it.mask);
    fit(S, W);
  }
  function setCard(el, txt) {
    if (el.textContent === txt) return;
    el.textContent = txt;
    el.classList.remove('swap'); void el.offsetWidth; el.classList.add('swap');
  }
  async function show(k, withSound) {
    const my = ++token;
    const it = seq[k];
    const multi = !!it.cards;
    stage.classList.toggle('multi', multi);
    CNT.textContent = `${k + 1} / ${seq.length}`;
    LAB.textContent = it.lab;
    stage.classList.add('reset'); stage.classList.remove('merged'); void stage.offsetWidth; stage.classList.remove('reset');
    if (multi) showCards(it);
    else {
      const cons = [...it.c].find((x) => CONS.test(x));
      const toneCard = it.lab === '声調';
      V.classList.toggle('tone', toneCard);
      setCard(C, it.c); setCard(V, it.v);
      if (toneCard) C.innerHTML = `<span class="s" style="position:static;opacity:1;transform:none;font-size:1em;font-weight:600">${colorize(it.c, cons)}</span>`;
      // カードの幅に合わせて左右に離す（真ん中に小さな＋）
      const gap = parseFloat(getComputedStyle(S).fontSize) * .12 || 16;
      stage.style.setProperty('--cx', `${-(C.offsetWidth / 2 + gap)}px`);
      stage.style.setProperty('--vx', `${V.offsetWidth / 2 + gap}px`);
      S.innerHTML = colorize(it.s, cons);
    }
    const [rd, ...rest] = it.rd.split('  ');
    R.innerHTML = esc(rd) + (rest.length ? `<small>${esc(rest.join(' '))}</small>` : '');
    await wait(multi ? (run ? 1500 : 1100) : (run ? 1000 : 600));
    if (my !== token) return;
    stage.classList.add('merged');          // くっつく（音と同時）
    if (withSound && it.a) {
      await play(it.a);
      await new Promise((r) => { if (au.ended || au.paused) r(); else au.addEventListener('ended', r, { once: true }); });
    }
    if (my !== token || !run) return;
    await wait(1200);
    if (my !== token || !run) return;
    i = (i + 1) % seq.length;
    if (i === 0) { stop(); return; }
    show(i, true);
  }
  // iPhone: 押した瞬間に音を1回だけ（無音で）鳴らしておかないと、少し後の再生がブロックされる
  function unlock() {
    const a = (seq[i] && seq[i].a) || (seq.find((x) => x.a) || {}).a;
    if (!a || au.dataset.ok) return;
    au.muted = true; au.src = a;
    au.play().then(() => { au.pause(); au.muted = false; au.dataset.ok = '1'; }).catch(() => { au.muted = false; });
  }
  function start() { unlock(); run = true; BTN.textContent = '⏸'; stage.classList.add('run'); show(i, true); }
  function stop() { run = false; token++; clearTimeout(timer); au.pause(); BTN.textContent = '▶'; stage.classList.remove('run'); }
  BTN.addEventListener('click', () => (run ? stop() : start()));
  $('.next').addEventListener('click', () => { unlock(); i = (i + 1) % seq.length; show(i, true); });
  $('.prev').addEventListener('click', () => { unlock(); i = (i - 1 + seq.length) % seq.length; show(i, true); });
  $('.box').addEventListener('click', () => { if (!run && seq[i].a) { show(i, true); } });
  const FULL = $('.full');
  function setBig(on) {
    stage.classList.toggle('big', on); document.body.classList.toggle('lock', on);
    FULL.textContent = on ? '✕ もどす' : '⛶ 大きく';
    if (seq[i] && seq[i].cards) showCards(seq[i]);   // 大きさが変わったので字の大きさを合わせ直す
  }
  FULL.addEventListener('click', () => setBig(!stage.classList.contains('big')));
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setBig(false); });
  show(0, false);
  if (/[?&]video/.test(location.search)) {      // 動画書き出し用：合体アニメだけを全画面で
    const sec = stage.closest('section');
    document.body.replaceChildren(sec);
    document.body.classList.add('video');
    setBig(true); FULL.style.visibility = 'hidden';
  }
  window.__combo = { start, stop, seq };   // 動画書き出し用
})();
