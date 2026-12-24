/* 共用引擎一:工具、資料、存檔、計分、音效、朗讀、卡片。
 * 取自 magic-castle/index.html,改成由 game.json 與 bank.json 提供內容。build_room.py 會把 engine/ 合成單一 HTML。 */
const $ = (s, r = document) => r.querySelector(s);
const el = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; };
const shuffle = (a) => { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
const shuffleDiff = (a, same) => { if (a.length < 2) return a.slice(); let b, n = 0; do { b = shuffle(a); n++; } while (same(b) && n < 20); return b; };
const rand = (a, b) => a + Math.random() * (b - a);
const fmt = (s) => String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const say = (en, zh) => ({ en, zh });
const two = (t) => `${esc(t.en)} <span class="zh">${esc(t.zh)}</span>`;
const REDUCE = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------- 資料 ---------- */
const { game: G, bank: B, art: ART, sig: SIG } = JSON.parse($('#room').textContent);
const NUM_WORD = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];

/* ---------- 三種難度 ----------
 * wrong / hint = 每次答錯、使用提示的扣分;floor = 答對至少得到的分數(以每題 4 分為基準,再換算成該題配分)
 * opts = 選項數;near = 用最像的錯誤選項;pre = 先放好的字;extra = 干擾字母或單字 */
const LEVELS = {
  easy:   { label: 'Easy', zh: '輕鬆', wrong: 1, hint: 0, floor: 2, opts: 3, near: false, showZh: true, pre: 1, letters: 0, words: 0, showText: true, rate: .55, ring: true, sparkle: true, lockHint: true, clockText: true },
  normal: { label: 'Normal', zh: '標準', wrong: 1, hint: 1, floor: 1, opts: 4, near: false, showZh: false, pre: 0, letters: 0, words: 0, showText: false, rate: .9, ring: true, sparkle: true, lockHint: false, clockText: true },
  hard:   { label: 'Hard', zh: '挑戰', wrong: 1, hint: 2, floor: 1, opts: 4, near: true, showZh: false, pre: 0, letters: 2, words: 1, showText: false, rate: .9, ring: false, sparkle: false, lockHint: false, clockText: false }
};
const D = () => LEVELS[S.diff] || LEVELS.normal;

/* ---------- 存檔 ----------
 * 只存在這台裝置,不保存班級、座號與暱稱。內容改版(SIG 不同)後,舊進度不再沿用。 */
const SAVE_KEY = `foxRoom_${G.id}_v1`, SET_KEY = 'foxRoom_settings_v1';
const freshState = (keep = {}) => Object.assign({
  v: 1, sig: SIG, diff: 'normal', finished: false, score: 0, elapsed: 0, hints: 0, firstTry: 0,
  solved: [], place: {}, tries: {}, mistakes: [], inv: [], got: [], flags: {}, notes: []
}, keep);
let S = freshState(), SET = { music: true, sfx: true };
let WHO = '';       // 暱稱只留在記憶體,重新整理後消失
let playing = false;
const store = {
  get(key) { try { return JSON.parse(localStorage.getItem(key)); } catch (e) { return null; } },
  set(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) { /* 無法儲存時照常遊玩 */ } }
};
const save = () => store.set(SAVE_KEY, S);
function loadSave() { const j = store.get(SAVE_KEY); return j && j.v === 1 && j.sig === SIG && !j.finished ? Object.assign(freshState(), j) : null; }
SET = Object.assign(SET, store.get(SET_KEY));
const F = (k) => !!S.flags[k];
const setF = (k) => { S.flags[k] = true; save(); };

/* ---------- 計分:全部答對且未用提示為 100 分 ---------- */
const TOTAL = B.tasks.length;
const worth = (i) => Math.floor(100 / TOTAL) + (i < 100 % TOTAL ? 1 : 0);
let cur = null;     // 目前開啟中的題目
function newCur(i) {
  const t = S.tries[i] || { w: 0, h: 0 };
  return { i, wrong: t.w, hinted: !!t.h, done: false, hintFn: null, review: null };
}
const noteTry = (c) => { S.tries[c.i] = { w: c.wrong, h: c.hinted ? 1 : 0 }; save(); };
function noteWrong(c) {
  c.wrong++; noteTry(c); sfx('bad');
  if (!S.mistakes.some(m => m.i === c.i)) S.mistakes.push({ i: c.i, ...c.review });
  save();
}
function markHint(c) { S.hints++; c.hinted = true; noteTry(c); }
function finishTask(c) {
  if (c.done) return;
  c.done = true;
  const base = Math.max(D().floor, 4 - c.wrong * D().wrong - (c.hinted ? D().hint : 0));
  const pts = Math.round(worth(c.i) * base / 4);
  S.solved.push(c.i); S.score = Math.min(100, S.score + pts); if (!c.wrong) S.firstTry++;
  save(); renderHud(); sfx('good');
  const p = [['Great job!', '答對了!'], ['Awesome!', '太棒了!'], ['Super!', '好厲害!'], ['Well done!', '做得好!']][Math.floor(Math.random() * 4)];
  burst(innerWidth / 2, innerHeight * .45); cheer(`${p[0]} +${pts}`, p[1]);
  leaveModal(1050, () => { cur = null; onTaskDone(); });
}

/* ---------- 音效與音樂(Web Audio 現場合成,沒有音檔) ---------- */
const AU = { ctx: null, master: null, timer: null, step: 0 };
function actx() {
  if (!AU.ctx) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return null; AU.ctx = new C(); AU.master = AU.ctx.createGain(); AU.master.gain.value = .8; AU.master.connect(AU.ctx.destination); }
  if (AU.ctx.state === 'suspended') AU.ctx.resume();
  return AU.ctx;
}
function note(f, dt, d, type = 'sine', v = .15) {
  const c = AU.ctx, t = c.currentTime + dt, o = c.createOscillator(), g = c.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t);
  g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + .02); g.gain.exponentialRampToValueAtTime(.0001, t + d);
  o.connect(g); g.connect(AU.master); o.start(t); o.stop(t + d + .05);
}
const run = (fs, gap, d, type, v) => () => fs.forEach((f, i) => note(f, i * gap, d, type, v));
const SFX = {
  click: run([660], 0, .09, 'triangle', .1), good: run([523, 659, 784, 1047], .08, .28, 'triangle', .16),
  bad: run([240, 180], .13, .26, 'sawtooth', .06), key: run([659, 784, 988, 1319, 1568, 1976], .1, .5, 'sine', .15),
  pick: run([784, 1047], .08, .25, 'triangle', .14), chime: run([988, 1319, 1760], .12, .5, 'sine', .1),
  slide: run([120, 112, 104, 96, 88, 80], .07, .2, 'sawtooth', .03), win: run([523, 659, 784, 1047, 784, 1047, 1319], .13, .4, 'triangle', .16),
  door() { for (let i = 0; i < 10; i++) note(90 + i * 6, i * .1, .3, 'sawtooth', .035); note(523, 1.1, .8, 'triangle', .12); note(784, 1.2, .9, 'triangle', .12); }
};
function sfx(name) { if (!SET.sfx) return; try { if (actx()) SFX[name](); } catch (e) { /* 沒有音效仍可遊玩 */ } }
const MEL = [440, 523, 659, 523, 587, 523, 440, 392, 440, 523, 659, 784, 659, 587, 523, 0], BASS = [110, 110, 87.3, 98];
function startMusic() {
  if (!SET.music || AU.timer) return;
  try { if (!actx()) return; } catch (e) { return; }
  AU.timer = setInterval(() => {
    if (document.hidden) return;
    const f = MEL[AU.step % MEL.length]; if (f) note(f, .05, .55, 'sine', .06);
    if (AU.step % 4 === 0) note(BASS[(AU.step / 4 | 0) % BASS.length], .05, 1.5, 'triangle', .05);
    AU.step++;
  }, 420);
}
function stopMusic() { clearInterval(AU.timer); AU.timer = null; }

/* ---------- 英文朗讀(瀏覽器內建) ---------- */
const TTS = { ok: 'speechSynthesis' in window && typeof SpeechSynthesisUtterance !== 'undefined', voice: null, id: 0 };
function pickVoice() { const vs = speechSynthesis.getVoices(); TTS.voice = vs.find(v => /^en[-_]US/i.test(v.lang)) || vs.find(v => /^en/i.test(v.lang)) || null; }
if (TTS.ok) { pickVoice(); speechSynthesis.onvoiceschanged = pickVoice; }
function speak(text, rate, onEnd = () => { }) {
  if (!TTS.ok) { onEnd(); return false; }
  const id = ++TTS.id; try { speechSynthesis.cancel(); } catch (e) { /* 忽略 */ }
  setTimeout(() => {
    if (id !== TTS.id) return;
    const u = new SpeechSynthesisUtterance(text); u.lang = 'en-US'; u.rate = rate; u.pitch = 1.05; if (TTS.voice) u.voice = TTS.voice;
    u.onend = u.onerror = onEnd; speechSynthesis.speak(u);
  }, 90);
  return true;
}
function stopSpeak() { TTS.id++; try { if (TTS.ok) speechSynthesis.cancel(); } catch (e) { /* 忽略 */ } }

/* ---------- 圖示 ---------- */
const ic = (d, extra = '') => `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${d}</svg>`;
const IC = {
  bulb: ic('<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>'),
  music: ic('<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>'),
  sound: ic('<path d="M11 5L6 9H3v6h3l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/>'),
  clock: ic('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', 'style="color:#ffd25e"'),
  star: ic('<path d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4 6.1 20.5l1.2-6.5L2.5 9.4l6.6-.9z" fill="#ffd25e"/>', 'style="color:#e9a21f"'),
  home: ic('<path d="M3 11.5L12 4l9 7.5"/><path d="M5.5 10v10h13V10"/><path d="M10 20v-5.5h4V20"/>'),
  close: ic('<path d="M6 6l12 12M18 6L6 18"/>'), check: ic('<path d="M5 12.5l4.5 4.5L19 7"/>'),
  lock: ic('<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>'),
  undo: ic('<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>'),
  clear: ic('<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>'),
  shuf: ic('<path d="M3 7h4l10 10h4M3 17h4l3-3M14 10l3-3h4M18 4l3 3-3 3M18 14l3 3-3 3"/>'),
  play: ic('<path d="M7 4l13 8-13 8z" fill="currentColor"/>'),
  slow: ic('<path d="M3 15c0-4 3.5-7 8-7s8 3 8 7zM19 11l3-1v3zM6 15v3h3v-3M14 15v3h3v-3" fill="currentColor"/>')
};

/* ---------- 卡片、提示訊息與特效 ---------- */
const overlay = $('#overlay');
let modal = null;
function openModal(card, opts = {}) {
  overlay.replaceChildren(card); overlay.classList.add('show'); modal = { card, ...opts };
  setTimeout(() => card.querySelector('.opt,.tile,.btn')?.focus({ preventScroll: true }), 40);
}
function closeModal(silent) {
  if (!modal) return;
  const m = modal; modal = null; overlay.classList.remove('show'); overlay.replaceChildren(); stopSpeak();
  if (!silent && m.onClose) m.onClose();
}
const canDismiss = () => modal && modal.dismiss !== false;
// 答對後先鎖住卡片,等慶祝動畫播完才關閉,避免中途點掉
function leaveModal(ms, then) {
  modal.dismiss = false; modal.card.classList.add('leaving');
  setTimeout(() => { closeModal(true); then(); }, ms);
}
overlay.addEventListener('click', e => { if (e.target === overlay && canDismiss()) closeModal(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && canDismiss()) { closeModal(); e.stopImmediatePropagation(); } });
const btn = (label, cls, fn) => { const b = el(`<button type="button" class="btn ${cls || ''}">${label}</button>`); b.onclick = fn; return b; };
function makeCard({ title = '', sub = '', body = '', actions = [], cls = '', close = true }) {
  const c = el(`<div class="card ${cls}"><h2>${title}</h2>${sub ? `<p class="sub">${sub}</p>` : ''}<div class="cbody">${body}</div><div class="actions"></div></div>`);
  if (close) { const x = el(`<button type="button" class="xbtn" aria-label="Close 關閉">${IC.close}</button>`); x.onclick = () => { if (canDismiss()) closeModal(); }; c.prepend(x); }
  $('.actions', c).append(...actions);
  return c;
}
const okBtn = (label = 'OK 好的') => btn(label, 'gold', () => closeModal());
let toastT;
function toast(t) { const e = $('#toast'); e.innerHTML = `<div class="en">${esc(t.en)}</div><div class="zh">${esc(t.zh)}</div>`; e.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { e.hidden = true; }, 2800); }
function makeParticles(box, n = 24) {
  box.replaceChildren(...Array.from({ length: n }, () => el(`<i style="left:${rand(0, 100)}%;top:${rand(30, 100)}%;--s:${rand(3, 8)}px;--d:${rand(7, 14)}s;--dl:-${rand(0, 12)}s;--dx:${rand(-40, 40)}px"></i>`)));
}
function burst(x, y, n = 36) {
  const colors = ['#ffd25e', '#ff7d99', '#5fe3a1', '#8ad8ff', '#c9b8ff', '#ffffff'];
  for (let i = 0; i < n; i++) {
    const p = el(`<i class="cf" style="left:${x}px;top:${y}px;background:${colors[i % 6]};--x:${rand(-280, 280)}px;--y:${rand(-400, -60)}px;--r:${rand(0, 720)}deg"></i>`);
    $('#fx').append(p); setTimeout(() => p.remove(), 1200);
  }
}
function cheer(en, zh) { const d = el(`<div class="cheer">${esc(en)}<small>${esc(zh)}</small></div>`); $('#fx').append(d); setTimeout(() => d.remove(), 1200); }

/* ---------- 狀態列 ---------- */
function renderHud() {
  $('#hudName').innerHTML = `${esc(WHO)}<span class="dtag ${S.diff}">${D().label}</span>`;
  $('#hudScore').textContent = S.score; $('#hudTime').textContent = fmt(S.elapsed);
  $('#btnMusic').setAttribute('aria-pressed', SET.music); $('#btnSfx').setAttribute('aria-pressed', SET.sfx);
  $('#progBadge').textContent = `Tasks 任務 ${S.solved.length}/${TOTAL}`;
}
setInterval(() => {
  if (!playing || document.hidden) return;
  S.elapsed++; $('#hudTime').textContent = fmt(S.elapsed); if (S.elapsed % 5 === 0) save();
}, 1000);
