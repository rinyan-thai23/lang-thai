/* 003 タイ文字: 音声（タップで再生）と「音と文字の合体」アニメ */
(() => {
  'use strict';
  const au = new Audio();
  let playingEl = null;
  function play(src, el) {
    if (playingEl) playingEl.classList.remove('on');
    playingEl = el || null;
    if (el) el.classList.add('on');
    au.src = src; au.currentTime = 0;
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
  const $ = (s) => stage.querySelector(s);
  const C = $('.pc.c'), V = $('.pc.v'), S = $('.res .s'), R = $('.res .rd'), LAB = $('.lab'), CNT = $('.cnt'), BTN = $('.play');
  let i = 0, run = false, timer = 0, token = 0;
  const wait = (ms) => new Promise((r) => { timer = setTimeout(r, ms); });

  function setCard(el, txt) {
    if (el.textContent === txt) { el.classList.remove('swap'); return; }
    el.classList.remove('swap'); void el.offsetWidth; el.textContent = txt; el.classList.add('swap');
  }
  async function show(k, withSound) {
    const my = ++token;
    const it = seq[k];
    CNT.textContent = `${k + 1} / ${seq.length}`;
    LAB.textContent = it.lab;
    stage.classList.remove('merged');
    setCard(C, it.c); setCard(V, it.v);
    S.textContent = it.s; R.textContent = it.rd;
    await wait(run ? 900 : 500);
    if (my !== token) return;
    stage.classList.add('merged');          // くっつく
    if (withSound && it.a) {
      await play(it.a);
      await new Promise((r) => { if (au.ended || au.paused) r(); else au.addEventListener('ended', r, { once: true }); });
    }
    if (my !== token) return;
    if (run) {
      await wait(1100);
      if (my !== token || !run) return;
      i = (i + 1) % seq.length;
      if (i === 0) { stop(); return; }
      show(i, true);
    }
  }
  function start() { run = true; BTN.textContent = '⏸'; stage.classList.add('run'); show(i, true); }
  function stop() { run = false; token++; clearTimeout(timer); au.pause(); BTN.textContent = '▶'; stage.classList.remove('run'); }
  BTN.addEventListener('click', () => (run ? stop() : start()));
  $('.next').addEventListener('click', () => { i = (i + 1) % seq.length; run ? show(i, true) : show(i, true); });
  $('.prev').addEventListener('click', () => { i = (i - 1 + seq.length) % seq.length; show(i, true); });
  stage.querySelector('.res').addEventListener('click', () => { if (!run && seq[i].a) play(seq[i].a); });
  show(0, false);
  if (/[?&]video/.test(location.search)) {      // 動画書き出し用：合体アニメだけを全画面で
    const sec = stage.closest('section');
    document.body.replaceChildren(sec);
    document.body.classList.add('video');
  }
  window.__combo = { start, stop, seq };   // 動画書き出し用
})();
