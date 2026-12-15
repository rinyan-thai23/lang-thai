/* 004 タイ語 頻出5000語 単語帳（docs/004-thai-5000/index.html）
 * 進み具合は localStorage の 'w4' に1つのJSONで保存。
 *   s: {順位: [箱, 次に出す日]}  箱0=まだ, 1〜5=覚えた（数字が大きいほど定着）
 *   log: {日付: {n: 新しく覚えた数, r: 復習した数}}
 * 復習の間隔（箱ごと）: 1日, 3日, 7日, 21日, 60日
 */
(() => {
  'use strict';
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const KEY = 'w4';
  const GAP = [0, 1, 3, 7, 21, 60];
  const AUDIO_CACHE = 'thai-audio-v1';
  const BLOCK = 500;

  // ───── 日付（スマホの現地時間で） ─────
  const dayNo = (d = new Date()) => Math.floor((d - d.getTimezoneOffset() * 60000) / 864e5);
  const dayStr = (n) => new Date(n * 864e5).toISOString().slice(0, 10);
  const today = () => dayNo();

  // ───── 保存 ─────
  const st = Object.assign({ v: 1, goal: 10, mode: 'th', auto: true, cat: -1, s: {}, log: {} },
    (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (_) { return {}; } })());
  const save = () => localStorage.setItem(KEY, JSON.stringify(st));
  const box = (r) => (st.s[r] ? st.s[r][0] : -1);       // -1=まだ見てない
  const known = (r) => box(r) >= 1;
  const logToday = (k) => {
    const d = dayStr(today());
    st.log[d] = st.log[d] || { n: 0, r: 0 };
    st.log[d][k]++;
  };

  let W = [], CATS = [], HAS_AUDIO = new Set(), HAS_EX = new Set(), AUDIO_DIR = 'audio/';
  const rankOf = (i) => i + 1;

  // ───── 音 ─────
  const player = new Audio();
  const audioUrl = (r) => new URL(`${AUDIO_DIR}${String(r).padStart(4, '0')}.mp3`, location.href).href;
  const exUrl = (r) => new URL(`${AUDIO_DIR}ex/${String(r).padStart(4, '0')}.mp3`, location.href).href;
  function playEx(r) {
    if (!HAS_EX.has(r)) return false;
    player.src = exUrl(r);
    player.play().catch(() => {});
    return true;
  }
  function play(r) {
    if (!HAS_AUDIO.has(r)) return false;
    player.src = audioUrl(r);
    player.play().catch(() => {});
    return true;
  }

  // ───── タブ ─────
  function showTab(name) {
    for (const b of document.querySelectorAll('.w4-tabs button')) b.classList.toggle('on', b.dataset.t === name);
    for (const p of document.querySelectorAll('.w4-pane')) p.hidden = p.id !== 'w4-' + name;
    if (name === 'today') renderToday();
    if (name === 'list') renderList();
    if (name === 'stats') renderStats();
    window.scrollTo(0, 0);
  }

  // ═════════ 今日 ═════════
  const dueList = () => Object.keys(st.s).map(Number)
    .filter((r) => st.s[r][0] >= 1 && st.s[r][1] <= today()).sort((a, b) => st.s[a][1] - st.s[b][1] || a - b);
  const newDoneToday = () => (st.log[dayStr(today())] || {}).n || 0;
  function nextNew(n) {
    const out = [];
    for (let i = 0; i < W.length && out.length < n; i++) {
      const r = rankOf(i);
      if (box(r) >= 1) continue;
      if (st.cat >= 0 && W[i][4] !== st.cat) continue;
      out.push(r);
    }
    return out;
  }

  function renderToday() {
    const el = $('#w4-today');
    const due = dueList().length;
    const left = Math.max(0, st.goal - newDoneToday());
    const kn = W.reduce((a, _, i) => a + (known(rankOf(i)) ? 1 : 0), 0);
    const pct = Math.min(100, Math.round(newDoneToday() / st.goal * 100));
    const modes = [['th', 'タイ語→意味'], ['ja', '意味→タイ語'], ['ear', '音だけ']];
    el.innerHTML = `
      <div class="w4-goal">
        <div class="w4-ring" style="--p:${pct}"><span><b>${newDoneToday()}</b>/${st.goal}</span></div>
        <div>
          <p class="w4-big">今日の新しい語 <b>${left ? 'あと ' + left + '語' : '目標クリア！'}</b></p>
          <p class="w4-sm">復習 ${due}語 ・ 覚えた 合計 ${kn.toLocaleString()} / 5000</p>
        </div>
      </div>
      <div class="w4-row">
        <label>1日の目標 <select id="w4-goal">${[5, 10, 15, 20, 30, 50, 100].map((g) =>
          `<option ${g === st.goal ? 'selected' : ''}>${g}</option>`).join('')}</select> 語</label>
        <label>テーマ <select id="w4-cat"><option value="-1">頻度順（全部）</option>${CATS.map((c, i) =>
          `<option value="${i}" ${i === st.cat ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select></label>
      </div>
      <div class="w4-seg">${modes.map(([k, t]) => `<button data-m="${k}" class="${st.mode === k ? 'on' : ''}">${t}</button>`).join('')}</div>
      ${st.mode === 'ear' && !HAS_AUDIO.size ? '<p class="w4-sm">※音声はまだありません</p>' : ''}
      <button class="w4-start" id="w4-go">${due ? `復習 ${due}語` : ''}${due && left ? ' ＋ ' : ''}${left ? `新しい語 ${left}語` : ''}${!due && !left ? 'もう少しやる（新しい語 10語）' : ''} ▶ はじめる</button>
      <label class="w4-chk"><input type="checkbox" id="w4-auto" ${st.auto ? 'checked' : ''}> カードを出したら音を鳴らす</label>
      <p class="w4-sm">カードをタップ→答え。「覚えた」は 1日→3日→7日→21日→60日後 にまた出ます。「まだ」はこの回の最後にもう一度。</p>`;
    $('#w4-goal', el).onchange = (e) => { st.goal = +e.target.value; save(); renderToday(); };
    $('#w4-cat', el).onchange = (e) => { st.cat = +e.target.value; save(); };
    $('#w4-auto', el).onchange = (e) => { st.auto = e.target.checked; save(); };
    for (const b of el.querySelectorAll('.w4-seg button')) b.onclick = () => { st.mode = b.dataset.m; save(); renderToday(); };
    $('#w4-go', el).onclick = () => {
      const q = [...dueList(), ...nextNew(left || 10)];
      if (q.length) startSession(q);
    };
  }

  // ───── カード ─────
  function startSession(queue) {
    const el = $('#w4-today');
    let q = queue.map((r) => ({ r, miss: 0 })), done = 0, okN = 0, flipped = false;
    const total = q.length;
    function card() {
      if (!q.length) return finish();
      flipped = false;
      const { r } = q[0], w = W[r - 1], isNew = box(r) < 1;
      const front = st.mode === 'ja'
        ? `<p class="w4-q-ja">${esc(w[2])}</p><p class="w4-sm">${esc(w[3])}</p>`
        : st.mode === 'ear'
          ? `<button class="w4-ear" data-play>🔊</button><p class="w4-sm">聞いて意味を思い出す（もう一度＝🔊）</p>`
          : `<p class="w4-q-th" lang="th" data-play>${esc(w[0])}</p>`;
      el.innerHTML = `
        <div class="w4-top"><button class="w4-x" id="w4-quit">✕ やめる</button>
          <span>${done}/${total}</span><span class="w4-tag ${isNew ? 'new' : ''}">${isNew ? '新しい語' : '復習'}</span></div>
        <div class="w4-bar"><i style="width:${done / total * 100}%"></i></div>
        <div class="w4-card" id="w4-card"><span class="w4-rk">#${r}</span>
          <div class="w4-front">${front}</div>
          <div class="w4-back" hidden>${detail(r)}</div>
          <p class="w4-hint">タップで答え</p>
        </div>
        <div class="w4-ans" hidden>
          <button class="w4-ng" id="w4-ng">まだ</button>
          <button class="w4-ok" id="w4-ok">覚えた</button>
        </div>`;
      const c = $('#w4-card', el);
      c.onclick = (e) => {
        if (e.target.closest('[data-ex]')) { playEx(r); return; }
        const sp = e.target.closest('[data-play]');
        if (sp) play(r);
        if (!flipped && !(sp && st.mode === 'ear')) flip();  // 「音だけ」は🔊を押しても答えは出さない
      };
      $('#w4-quit', el).onclick = () => { save(); renderToday(); };
      $('#w4-ok', el).onclick = () => answer(true);
      $('#w4-ng', el).onclick = () => answer(false);
      if (st.auto && st.mode !== 'ja') play(r);
      if (st.mode === 'ear' && !HAS_AUDIO.has(r)) flip();
    }
    function flip() {
      flipped = true;
      $('.w4-back', el).hidden = false;
      $('.w4-hint', el).hidden = true;
      $('.w4-ans', el).hidden = false;
      if (st.mode === 'ja' && st.auto) play(q[0].r);
    }
    function answer(ok) {
      const it = q.shift(), r = it.r, b = box(r);
      if (ok) {
        const nb = it.miss ? 1 : Math.min(5, Math.max(1, b + 1));
        if (b < 1) logToday('n'); else logToday('r');
        st.s[r] = [nb, today() + GAP[nb]];
        done++; okN += it.miss ? 0 : 1;
      } else {
        it.miss++;
        if (b >= 1 && it.miss === 1) st.s[r] = [1, today()];  // 忘れてた → 箱1に戻す
        else if (b < 0) st.s[r] = [0, today()];
        q.splice(Math.min(q.length, 4), 0, it);  // 少しあとでもう一度
      }
      save();
      card();
    }
    function finish() {
      el.innerHTML = `<div class="w4-fin"><p class="w4-big">おつかれさま！</p>
        <p>${total}語 ・ 一発で覚えた ${okN}語</p>
        <button class="w4-start" id="w4-back">もどる</button></div>`;
      $('#w4-back', el).onclick = renderToday;
    }
    card();
  }

  function detail(r) {
    const w = W[r - 1];
    return `<p class="w4-d-th" lang="th">${esc(w[0])} ${HAS_AUDIO.has(r) ? '<button class="w4-spk" data-play>🔊</button>' : ''}</p>
      <p class="w4-d-rd">${esc(w[1])}</p>
      <p class="w4-d-ja">${esc(w[2])}</p>
      <p class="w4-d-meta"><span>${esc(w[3])}</span><span>${esc(CATS[w[4]] || '')}</span>${w[5] ? `<span class="w4-note">${esc(w[5])}</span>` : ''}</p>
      ${w[6] ? `<p class="w4-ex">${HAS_EX.has(r) ? '<button class="w4-spk" data-ex>🔊</button> ' : ''}<span lang="th">${esc(w[6])}</span><br>${esc(w[7])}</p>` : ''}`;
  }

  // ═════════ 一覧 ═════════
  const L = { blk: 0, q: '', f: 'all', hideJa: false, hideTh: false, cat: -1 };
  function renderList() {
    const el = $('#w4-list');
    const blocks = Math.ceil(W.length / BLOCK);
    el.innerHTML = `
      <input id="w4-q" type="search" placeholder="検索（タイ語・日本語・読み）" value="${esc(L.q)}">
      <div class="w4-chips">${Array.from({ length: blocks }, (_, b) => {
        const n = W.slice(b * BLOCK, (b + 1) * BLOCK).filter((_, i) => known(b * BLOCK + i + 1)).length;
        return `<button data-b="${b}" class="${L.blk === b && !L.q ? 'on' : ''}">${b * BLOCK + 1}〜<small>${n ? ' ✓' + n : ''}</small></button>`;
      }).join('')}</div>
      <div class="w4-row">
        <select id="w4-f"><option value="all">すべて</option><option value="no">まだの語</option><option value="ok">覚えた語</option></select>
        <select id="w4-lcat"><option value="-1">テーマ：全部</option>${CATS.map((c, i) => `<option value="${i}">${esc(c)}</option>`).join('')}</select>
      </div>
      <div class="w4-row"><label class="w4-chk"><input type="checkbox" id="w4-hth" ${L.hideTh ? 'checked' : ''}> タイ語をかくす</label>
        <label class="w4-chk"><input type="checkbox" id="w4-hja" ${L.hideJa ? 'checked' : ''}> 意味をかくす</label></div>
      <div id="w4-rows"></div>
      <p class="w4-sm">行をタップで詳しく（例文）。タイ語をタップで音。✓で「覚えた」。</p>`;
    $('#w4-f', el).value = L.f;
    $('#w4-lcat', el).value = L.cat;
    let tm;
    $('#w4-q', el).oninput = (e) => { clearTimeout(tm); tm = setTimeout(() => { L.q = e.target.value.trim(); rows(); chips(); }, 200); };
    for (const b of el.querySelectorAll('.w4-chips button')) b.onclick = () => { L.blk = +b.dataset.b; L.q = ''; $('#w4-q', el).value = ''; chips(); rows(); };
    $('#w4-f', el).onchange = (e) => { L.f = e.target.value; rows(); };
    $('#w4-lcat', el).onchange = (e) => { L.cat = +e.target.value; rows(); };
    $('#w4-hth', el).onchange = (e) => { L.hideTh = e.target.checked; rows(); };
    $('#w4-hja', el).onchange = (e) => { L.hideJa = e.target.checked; rows(); };
    function chips() { for (const b of el.querySelectorAll('.w4-chips button')) b.classList.toggle('on', +b.dataset.b === L.blk && !L.q); }
    rows();
  }
  function rows() {
    const box_ = $('#w4-rows');
    const q = L.q.toLowerCase();
    let idx = [];
    if (q) {
      const norm = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
      const nq = norm(q);
      W.forEach((w, i) => { if (w[0].includes(q) || w[2].includes(q) || norm(w[1]).replace(/-/g, '').includes(nq.replace(/-/g, ''))) idx.push(i); });
      idx = idx.slice(0, 300);
    } else {
      for (let i = L.blk * BLOCK; i < Math.min(W.length, (L.blk + 1) * BLOCK); i++) idx.push(i);
    }
    idx = idx.filter((i) => (L.cat < 0 || W[i][4] === L.cat) &&
      (L.f === 'all' || (L.f === 'ok') === known(rankOf(i))));
    box_.className = (L.hideJa ? 'hja ' : '') + (L.hideTh ? 'hth' : '');
    box_.innerHTML = idx.length ? idx.map((i) => {
      const r = rankOf(i), w = W[i];
      return `<div class="w4-it ${known(r) ? 'ok' : ''}" data-r="${r}">
        <span class="w4-n">${r}</span>
        <span class="w4-t" lang="th" data-play>${esc(w[0])}</span>
        <span class="w4-m"><span class="w4-j">${esc(w[2])}</span><span class="w4-r">${esc(w[1])}</span></span>
        <button class="w4-ck" aria-label="覚えた">✓</button></div>`;
    }).join('') : '<p class="w4-sm">見つかりません</p>';
    box_.onclick = (e) => {
      const it = e.target.closest('.w4-it');
      if (!it) return;
      const r = +it.dataset.r;
      if (e.target.closest('.w4-ck')) {
        if (known(r)) delete st.s[r]; else { st.s[r] = [1, today() + 1]; logToday('n'); }
        save();
        it.classList.toggle('ok', known(r));
        return;
      }
      if (e.target.closest('[data-play]')) { if (play(r)) return; }
      it.classList.add('peek');
      const nx = it.nextElementSibling;
      if (nx && nx.classList.contains('w4-more')) { nx.remove(); it.classList.remove('peek'); return; }
      it.insertAdjacentHTML('afterend', `<div class="w4-more">${detail(r)}</div>`);
      it.nextElementSibling.onclick = (ev) => {
        if (ev.target.closest('[data-play]')) play(r);
        if (ev.target.closest('[data-ex]')) playEx(r);
      };
    };
  }

  // ═════════ 進み具合 ═════════
  function renderStats() {
    const el = $('#w4-stats');
    let kn = 0, solid = 0, cov = 0, covAll = 0;
    W.forEach((w, i) => {
      covAll += w[8];
      const b = box(rankOf(i));
      if (b >= 1) { kn++; cov += w[8]; }
      if (b >= 4) solid++;
    });
    // 連続日数
    let streak = 0;
    for (let d = today(); st.log[dayStr(d)]; d--) streak++;
    if (!streak && st.log[dayStr(today() - 1)]) for (let d = today() - 1; st.log[dayStr(d)]; d--) streak++;
    const days = Array.from({ length: 14 }, (_, k) => today() - 13 + k);
    const mx = Math.max(1, ...days.map((d) => { const l = st.log[dayStr(d)]; return l ? l.n + l.r : 0; }));
    const blocks = Math.ceil(W.length / BLOCK);
    el.innerHTML = `
      <div class="w4-kpi">
        <div><b>${kn.toLocaleString()}</b><span>覚えた語</span></div>
        <div><b>${solid.toLocaleString()}</b><span>定着（21日以上）</span></div>
        <div><b>${streak}</b><span>連続日数</span></div>
      </div>
      <div class="w4-cov">
        <p>覚えた語で、タイ語の文章の <b>約${(cov / 1e4).toFixed(1)}%</b> の語がわかる計算</p>
        <div class="w4-bar big"><i style="width:${cov / 1e4}%"></i><em style="left:${covAll / 1e4}%"></em></div>
        <p class="w4-sm">文章に出てくる語のうち、覚えた語が占める割合（Thai National Corpus の頻度から）。線＝5000語ぜんぶ覚えたとき（約${(covAll / 1e4).toFixed(0)}%）。</p>
      </div>
      <h3>500語ごとの進み具合</h3>
      <div class="w4-blks">${Array.from({ length: blocks }, (_, b) => {
        let n = 0; for (let i = b * BLOCK; i < Math.min(W.length, (b + 1) * BLOCK); i++) if (known(rankOf(i))) n++;
        return `<div><span>${b * BLOCK + 1}〜</span><div class="w4-bar"><i style="width:${n / BLOCK * 100}%"></i></div><small>${n}</small></div>`;
      }).join('')}</div>
      <h3>この2週間</h3>
      <div class="w4-days">${days.map((d) => {
        const l = st.log[dayStr(d)] || { n: 0, r: 0 };
        return `<div title="${dayStr(d)}"><i class="r" style="height:${l.r / mx * 100}%"></i><i class="n" style="height:${l.n / mx * 100}%"></i><small>${new Date(d * 864e5).getUTCDate()}</small></div>`;
      }).join('')}</div>
      <p class="w4-sm"><span class="w4-lg n"></span>新しく覚えた <span class="w4-lg r"></span>復習</p>
      <h3>音声をオフライン用に保存</h3>
      <div id="w4-dl">${HAS_AUDIO.size ? Array.from({ length: blocks }, (_, b) =>
        `<button data-b="${b}">${b * BLOCK + 1}〜${Math.min(W.length, (b + 1) * BLOCK)}</button>`).join('') : '<p class="w4-sm">音声はまだありません</p>'}</div>
      <h3>バックアップ</h3>
      <div class="w4-row"><button id="w4-exp">進み具合を書き出す</button><button id="w4-imp">読み込む</button>
        <button id="w4-rst" class="w4-danger">リセット</button></div>
      <p class="w4-sm">進み具合はこのスマホのブラウザに保存されています。機種変更のときは書き出し→読み込み。</p>`;
    for (const b of el.querySelectorAll('#w4-dl button')) b.onclick = () => saveAudio(+b.dataset.b, b);
    markSaved();
    $('#w4-exp', el).onclick = async () => {
      const txt = JSON.stringify(st);
      try { await navigator.clipboard.writeText(txt); alertBox('コピーしました。メモなどに貼って保存してください。'); }
      catch (_) { prompt('これをコピーして保存', txt); }
    };
    $('#w4-imp', el).onclick = () => {
      const t = prompt('書き出したテキストを貼りつけ');
      if (!t) return;
      try { const o = JSON.parse(t); if (!o.s) throw 0; Object.assign(st, o); save(); renderStats(); alertBox('読み込みました'); }
      catch (_) { alertBox('読み込めませんでした'); }
    };
    $('#w4-rst', el).onclick = () => {
      if (confirm('覚えた記録をぜんぶ消します。いいですか？')) { st.s = {}; st.log = {}; save(); renderStats(); }
    };
  }
  function alertBox(msg) {
    const d = document.createElement('div');
    d.className = 'w4-toast';
    d.textContent = msg;
    document.body.appendChild(d);
    setTimeout(() => d.remove(), 2500);
  }
  function blockUrls(b) {
    const out = [];
    for (let r = b * BLOCK + 1; r <= Math.min(W.length, (b + 1) * BLOCK); r++) {
      if (HAS_AUDIO.has(r)) out.push(audioUrl(r));
      if (HAS_EX.has(r)) out.push(exUrl(r));
    }
    return out;
  }
  async function markSaved() {
    if (!('caches' in window)) return;
    const c = await caches.open(AUDIO_CACHE);
    for (const b of document.querySelectorAll('#w4-dl button')) {
      const urls = blockUrls(+b.dataset.b);
      const hit = (await Promise.all(urls.map((u) => c.match(u)))).filter(Boolean).length;
      if (hit && hit === urls.length) b.classList.add('saved');
    }
  }
  async function saveAudio(b, btn) {
    if (!('caches' in window)) return alertBox('このブラウザでは保存できません');
    const c = await caches.open(AUDIO_CACHE);
    const urls = blockUrls(b);
    const label = btn.textContent;
    let n = 0;
    for (let i = 0; i < urls.length; i += 8) {
      await Promise.all(urls.slice(i, i + 8).map(async (u) => {
        if (!(await c.match(u))) { try { const res = await fetch(u); if (res.ok) await c.put(u, res); } catch (_) {} }
        n++;
      }));
      btn.textContent = `保存中 ${n}/${urls.length}`;
    }
    btn.textContent = label;
    btn.classList.add('saved');
  }

  // ═════════ 起動 ═════════
  async function main() {
    const root = $('#w4');
    const res = await fetch(root.dataset.src);
    const j = await res.json();
    W = j.w; CATS = j.cats; HAS_AUDIO = new Set(j.audio || []); HAS_EX = new Set(j.exaudio || []);
    for (const b of document.querySelectorAll('.w4-tabs button')) b.onclick = () => showTab(b.dataset.t);
    showTab('today');
  }
  main();
})();
