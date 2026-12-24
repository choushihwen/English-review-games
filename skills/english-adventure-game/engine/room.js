/* 共用引擎三:房間場景、點擊區、背包、道具、提示、手機操作、開門與結算。
 * 房間由 game.json 的 scene 描述,依序由後往前疊;座標一律是 1600×900 的舞台單位。
 *   有 id 與 type 的是可點物件,其餘是裝飾。box = 圖片範圍 [x,y,寬,高],hit = 點擊範圍。
 *   type:task 任務、look 觀察、cover 可移開(地毯)、pickup 撿取、box 容器(可上鎖)、clock 時鐘、book 書、exit 出口
 * 進度只有三種:S.flags(做過的動作)、S.got(拿過的道具)、S.inv(背包)。提示順序由 nextStep() 從出口往回推算。 */
const SPOTS = Object.fromEntries(G.scene.filter(o => o.id).map(o => [o.id, o]));
const TASK_SPOTS = G.scene.filter(o => o.type === 'task').map(o => o.id);
const EXIT = G.scene.find(o => o.type === 'exit');
const has = (item) => S.inv.includes(item);
const got = (item) => S.got.includes(item);
const taskOf = (id) => S.place[id];
const solved = (id) => S.solved.includes(taskOf(id));
const tasksDone = () => S.solved.length >= TOTAL;
const spotEl = (id) => $(`#scene [data-spot="${id}"]`);
const visible = (o) => o.type !== 'pickup' || ((!o.under || F(o.under)) && !got(o.item));
let SEL = null;     // 背包裡選取的道具

/* ---------- 場景繪製 ---------- */
const mid = ([x, y, w, h]) => [x + w / 2, y + h / 2];
const spark = (x, y, s = 1, d = 0) => `<g class="tw" style="animation-delay:${d}s;transform-origin:${x}px ${y}px"><path d="M${x} ${y - 14 * s}L${x + 4 * s} ${y - 4 * s}L${x + 14 * s} ${y}L${x + 4 * s} ${y + 4 * s}L${x} ${y + 14 * s}L${x - 4 * s} ${y + 4 * s}L${x - 14 * s} ${y}L${x - 4 * s} ${y - 4 * s}Z" fill="#fff6c8"/></g>`;
const arch = ([x, y, w, h]) => `M${x} ${y + h}V${y + w / 2}A${w / 2} ${w / 2} 0 0 1 ${x + w} ${y + w / 2}V${y + h}Z`;
const ground = (o) => o.shadow ? `<ellipse cx="${o.shadow[0]}" cy="${o.shadow[1]}" rx="${o.shadow[2]}" ry="${o.shadow[3] || 6}" fill="#1a0d1c" opacity=".42"/>` : '';
const halo = (box) => { const [x, y] = mid(box); return `<circle cx="${x}" cy="${y}" r="${Math.max(78, Math.min(116, Math.max(box[2], box[3]) * .6))}" fill="url(#gGlow)" class="halo"/>`; };
/* 尚未提供插畫的物件,以名牌代替,遊戲仍可完整遊玩 */
function plate(box, name = '') {
  const [x, y, w, h] = box, [cx, cy] = mid(box), size = Math.max(16, Math.min(30, w / Math.max(4, name.length) * 1.7));
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="14" fill="#3b2f86" stroke="#ffd25e" stroke-width="4"/><text class="plate" x="${cx}" y="${cy + size / 3}" font-size="${size}">${esc(name)}</text>`;
}
const pic = (art, [x, y, w, h], fit = 'xMidYMid meet') => `<image href="${ART[art].src}" x="${x}" y="${y}" width="${w}" height="${h}" preserveAspectRatio="${fit}"/>`;
const draw = (o, box = o.box, fit) => o.art ? pic(o.art, box, fit) : plate(box, o.face ? '' : o.name.en);
function clockTicks(cx, cy, r, h) {
  const pt = (a, k) => [cx + r * k * Math.sin(a), cy - r * k * Math.cos(a)];
  const line = (a, from, to, w, c) => { const p = pt(a, from), q = pt(a, to); return `<line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="${c}" stroke-width="${r * w}" stroke-linecap="round"/>`; };
  const at = (n) => n * Math.PI / 6;
  return Array.from({ length: 12 }, (_, i) => line(at(i), i % 3 ? .8 : .72, .86, i % 3 ? .028 : .05, '#4a3a8a')).join('') + line(at(h), 0, .46, .095, '#2b1a66') + line(0, 0, .68, .06, '#e0525e') + `<circle cx="${cx}" cy="${cy}" r="${r * .07}" fill="#2b1a66"/>`;
}
const face = (o) => o.face ? `${o.art ? '' : `<circle cx="${o.face[0]}" cy="${o.face[1]}" r="${o.face[2]}" fill="#fffaf0"/>`}${clockTicks(...o.face, o.hour)}` : '';
const bigClock = (h) => `<svg viewBox="0 0 200 200" role="img" aria-label="Clock 時鐘"><circle cx="100" cy="100" r="88" fill="#ffd25e" stroke="#b97708" stroke-width="4"/><circle cx="100" cy="100" r="79" fill="#fffaf0"/>${clockTicks(100, 100, 88, h)}</svg>`;

/* 道具圖:依原圖比例與傾斜角度放進正方形 */
function itemPic(id, cx, cy, size) {
  const it = G.items[id];
  if (!it.art) return `<g>${plate([cx - size / 2, cy - size / 2, size, size], it.name.en)}</g>`;
  const { w, h } = ART[it.art], a = (it.tilt || 0) * Math.PI / 180, s = Math.abs(Math.sin(a)), c = Math.abs(Math.cos(a));
  const k = size / Math.max(w * c + h * s, w * s + h * c);
  return `<g transform="rotate(${it.tilt || 0} ${cx} ${cy})">${pic(it.art, [cx - w * k / 2, cy - h * k / 2, w * k, h * k])}</g>`;
}
const itemSvg = (id, px = 48) => `<svg data-item-art="${id}" viewBox="0 0 64 64" width="${px}" height="${px}" aria-hidden="true">${itemPic(id, 32, 32, 60)}</svg>`;
const flame = ([x, y], i) => `<g pointer-events="none"><circle cx="${x}" cy="${y - 14}" r="120" fill="url(#gWarm)" class="glow" style="animation-delay:-${i * .9}s"/><g class="flicker" style="animation-delay:-${i * .37}s"><path d="M${x} ${y - 34}C${x + 13} ${y - 16} ${x + 10} ${y - 2} ${x} ${y}C${x - 10} ${y - 2} ${x - 13} ${y - 16} ${x} ${y - 34}Z" fill="#ffab3d"/><path d="M${x} ${y - 22}C${x + 6} ${y - 12} ${x + 5} ${y - 4} ${x} ${y - 2}C${x - 5} ${y - 4} ${x - 6} ${y - 12} ${x} ${y - 22}Z" fill="#fff6c4"/></g></g>`;

function hot(o, cls, inner, under = '', style = '') {
  const [x, y, w, h] = o.hit;
  return `<g class="hot ${cls}" data-spot="${o.id}" tabindex="0" role="button" aria-label="${esc(o.name.en)} ${esc(o.name.zh)}" style="${style}"><rect class="area" x="${x}" y="${y}" width="${w}" height="${h}" rx="24"/>${under}<g class="art">${inner}</g></g>`;
}
/* 畫在背景裡的物件:平常不顯示,移上去或選取時發光 */
const inBackground = (o) => { const [x, y, w, h] = o.hit; return `<ellipse class="spotlight" cx="${x + w / 2}" cy="${y + h / 2}" rx="${w * .62}" ry="${h * .62}" fill="url(#gGlow)"/><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="none"/>`; };
const DRAW = {
  task: (o) => hot(o, 'task', o.box ? draw(o) + face(o) : inBackground(o), ground(o) + (o.box ? halo(o.box) : '')),
  look: (o) => hot(o, 'decoy', o.box ? draw(o) + face(o) : inBackground(o), ground(o)),
  clock: (o) => hot(o, 'prop', draw(o) + face(o), ground(o) + halo(o.box)),
  book: (o) => hot(o, 'prop', o.box ? draw(o) : inBackground(o), ground(o)),
  cover: (o) => hot(o, 'prop cover', draw(o, o.box, 'none'), '', `--mx:${o.slide || -330}px`),
  pickup: (o) => { const [x, y] = mid(o.box); return hot(o, 'prop pickup', itemPic(o.item, x, y, Math.min(o.box[2], o.box[3])), halo(o.box)); },
  box(o) {
    const [x, y, w, h] = o.box, [cx, cy] = mid(o.box), size = o.itemSize || Math.min(96, Math.max(64, Math.min(w, h)));
    const inside = o.gives ? `<g class="inside"><circle cx="${cx}" cy="${cy}" r="${size * .8}" fill="url(#gGlow)"/>${itemPic(o.gives, cx, cy, size)}</g>` : '';
    if (o.open === 'drawer') return hot(o, 'prop drawer', `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="#1d0f1c"/>${inside}<g class="panel">${draw(o, o.box, 'none')}</g>`, ground(o), `--dy:${h + 2}px`);
    return hot(o, 'prop', draw(o) + inside, ground(o) + halo(o.box));
  },
  exit(o) {
    const [x, y, w, h] = o.box, hole = arch(o.box), lock = o.lock || { box: [x + w / 2 - 34, y + h / 2 - 40, 68, 80] };
    return hot(o, 'door', `<path d="${hole}" fill="#120b1e"/><path class="dlight" d="${hole}" fill="url(#gLight)"/><g class="dpanel">${o.art ? pic(o.art, o.box, 'none') : `<path d="${hole}" fill="#643a28" stroke="#e8bf62" stroke-width="6"/>`}<path class="doorglow" d="${arch([x + 6, y + 6, w - 12, h - 6])}" fill="#fff3b0"/><g class="padlock">${lock.art ? pic(lock.art, lock.box) : plate(lock.box, 'Lock')}</g></g>${o.frame ? pic(o.frame.art, o.frame.box, 'none') : ''}`);
  }
};
function decor(o) {
  const at = o.at || [[0, 0]], [ox, oy] = at[0];
  return `<g pointer-events="none" class="${o.move === 'sway' ? 'sway' : ''}">${at.map(([x, y]) => pic(o.art, [o.box[0] + x - ox, o.box[1] + y - oy, o.box[2], o.box[3]])).join('')}</g>`;
}
const rod = ([x, y, w]) => `<g pointer-events="none" fill="url(#gGold)" stroke="#5a3312" stroke-width="1.5"><rect x="${x}" y="${y}" width="${w}" height="13" rx="6"/><circle cx="${x}" cy="${y + 6}" r="12"/><circle cx="${x + w}" cy="${y + 6}" r="12"/></g>`;
const NOART = '<rect width="1600" height="640" fill="#262a78"/><rect y="640" width="1600" height="260" fill="#4a2f86"/><path d="M0 640H1600" stroke="#ffd25e" stroke-width="6"/>';
function drawRoom() {
  const flames = G.scene.filter(o => o.flame).flatMap(o => o.at);
  const motes = Array.from({ length: 12 }, (_, i) => `<circle class="mote" cx="${330 + (i * 83) % 940}" cy="${230 + (i * 131) % 430}" r="${2.4 + i % 3 * 1.3}" style="animation-duration:${7 + i % 5 * 1.6}s;animation-delay:-${i * 1.3}s"/>`).join('');
  return `<svg viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" role="img" aria-label="${esc(G.room.en)}"><defs>
<radialGradient id="gGlow"><stop offset="0" stop-color="#fff0b0" stop-opacity=".95"/><stop offset="1" stop-color="#ffd25e" stop-opacity="0"/></radialGradient>
<radialGradient id="gWarm"><stop offset="0" stop-color="#ffc56a" stop-opacity=".62"/><stop offset="1" stop-color="#ff9d3c" stop-opacity="0"/></radialGradient>
<linearGradient id="gGold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe59a"/><stop offset=".5" stop-color="#d1932f"/><stop offset="1" stop-color="#7c4a18"/></linearGradient>
<radialGradient id="gVig" cx=".5" cy=".5" r=".78"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#050520" stop-opacity=".6"/></radialGradient>
<radialGradient id="gLight"><stop offset="0" stop-color="#fffbe0"/><stop offset=".6" stop-color="#ffe07e"/><stop offset="1" stop-color="#ffb347"/></radialGradient>
</defs><g id="sceneRoot"><g class="roomlayer">${G.background ? pic(G.background, [0, 0, 1600, 900], 'xMidYMid slice') : NOART}
${G.scene.map(o => o.type ? DRAW[o.type](o) : o.rod ? rod(o.rod) : o.art ? decor(o) : '').join('\n')}
<g pointer-events="none">${flames.map(flame).join('')}${motes}</g></g></g><rect width="1600" height="900" fill="url(#gVig)" pointer-events="none"/></svg>`;
}
const artBox = (g) => $('.art', g).getBBox();
/* 還有事可做的物件會閃光 */
function active(o) {
  if (!visible(o)) return false;
  if (o.type === 'box') return o.gives ? !got(o.gives) : !F(o.id);
  return ['cover', 'clock', 'book'].includes(o.type) ? !F(o.id) : o.type === 'pickup';
}
function decorate() {
  document.querySelectorAll('#scene .mk').forEach(e => e.remove());
  for (const o of Object.values(SPOTS)) {
    const g = spotEl(o.id), set = (c, on) => g.classList.toggle(c, !!on), done = o.type === 'task' && solved(o.id);
    set('done', done); set('moved', o.type === 'cover' && F(o.id)); set('open', o.type === 'box' && F(o.id));
    set('taken', o.gives && got(o.gives)); set('unlocked', o.type === 'exit' && F(o.id));
    g.style.display = visible(o) ? '' : 'none';
    if (!visible(o)) continue;
    const b = artBox(g), r = b.x + b.width;
    let m = '';
    if (done) m = `<circle cx="${r - 10}" cy="${b.y + 16}" r="24" fill="#5fe3a1" stroke="#fff" stroke-width="5"/><path d="M${r - 22} ${b.y + 16}l9 9 15-18" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
    else if (o.type === 'task' || (D().sparkle && active(o))) m = spark(r - 8, b.y + 10, 1.2, Math.random() * 2);
    if (m) g.insertAdjacentHTML('afterend', `<g class="mk" pointer-events="none">${m}</g>`);
  }
  renderBag();
}

/* ---------- 背包 ---------- */
function renderBag() {
  if (!has(SEL)) SEL = null;
  const slots = Array.from({ length: Math.max(4, S.inv.length) }, (_, i) => {
    const id = S.inv[i], n = id && G.items[id].name;
    if (!id) return el('<button type="button" class="slotb" disabled aria-hidden="true"></button>');
    const b = el(`<button type="button" class="slotb has${SEL === id ? ' sel' : ''}" data-item="${id}" aria-pressed="${SEL === id}" aria-label="${esc(n.en)} ${esc(n.zh)}">${itemSvg(id)}<span>${esc(n.en)}</span></button>`);
    b.onclick = () => pickBag(id); return b;
  });
  $('#bagslots').replaceChildren(...slots);
  $('#stage').classList.toggle('has-sel', !!SEL); $('#bLook').disabled = !SEL;
  const n = SEL && G.items[SEL].name;
  $('#bagHelp').textContent = n ? `Selected: ${n.en} 已選取:${n.zh}。點場景物件來使用,或點另一個道具來組合。` : S.inv.length ? 'Tap an item to select it. 點一下道具來選取。' : 'Your bag is empty. Explore the room! 背包是空的,去探索房間吧!';
}
function pickBag(id) {
  if (modal) return;
  sfx('click');
  if (SEL && SEL !== id && tryCombine(SEL, id)) return;
  SEL = SEL === id ? null : id; renderBag();
}
function gain(id) { S.inv.push(id); if (!got(id)) S.got.push(id); save(); }
function giveItem(id, from) {
  if (got(id)) return;
  const r = from.getBoundingClientRect(); gain(id); decorate(); flyItem(id, r); sfx('pick');
  const n = G.items[id].name; toast(say(`You got: ${n.en}`, `得到:${n.zh}`));
}
function removeItem(id) { S.inv = S.inv.filter(x => x !== id); if (SEL === id) SEL = null; save(); }
function flyItem(id, r) {
  const t = (document.querySelector(`#bagslots [data-item="${id}"]`) || $('#bagslots')).getBoundingClientRect();
  const d = el(`<div class="fly">${itemSvg(id, 64)}</div>`); $('#fx').append(d);
  const at = (b, dy, s) => `translate(${b.x + b.width / 2 - 32}px,${b.y + b.height / 2 - 32 + dy}px) scale(${s})`;
  d.animate([{ transform: at(r, 0, .6), opacity: 0 }, { transform: at(r, -50, 1.5), opacity: 1, offset: .35 }, { transform: at(t, 0, .55), opacity: .4 }], { duration: REDUCE ? 1 : 900, easing: 'ease-in-out' }).onfinish = () => d.remove();
}
function tryCombine(a, b) {
  const c = G.combine.find(k => k.of.includes(a) && k.of.includes(b));
  if (!c) { toast(say('These two do not go together.', '這兩樣不能組合。')); return false; }
  removeItem(a); removeItem(b); gain(c.gives); decorate();
  sfx('key'); burst(innerWidth / 2, innerHeight * .5, 40); toast(c.say); return true;
}
function openLook() {
  if (!SEL || modal) return;
  const it = G.items[SEL];
  openModal(makeCard({ title: 'Look 查看', cls: 'narrow', body: `<div class="lookbig">${itemSvg(SEL, 130)}</div><p class="center"><b class="en">${esc(it.name.en)}</b><br><span class="zh">${esc(it.name.zh)}</span></p><p class="center">${esc(it.look.en)}<br><span class="zh">${esc(it.look.zh)}</span></p>`, actions: [okBtn()] }));
}
function addNote(t) { if (!S.notes.some(n => n.en === t.en)) { S.notes.push(t); save(); } }
function openNotes() {
  if (modal) return;
  openModal(makeCard({ title: 'Clue Notes 線索筆記', body: S.notes.length ? `<ul class="notelist">${S.notes.map(n => `<li>${esc(n.en)}<br><span class="zh">${esc(n.zh)}</span></li>`).join('')}</ul>` : '<p class="center">No clues yet. Explore the room! 還沒有線索,去探索房間吧!</p>', actions: [okBtn()] }));
}

/* ---------- 放大鏡:放大場景的一角,並顯示線索 ---------- */
function magnify(target, clue) {
  addNote(clue);
  if (!target || !playing) return;
  revealSpot(target);
  const stage = $('#stage'), sr = stage.getBoundingClientRect(), tr = target.getBoundingClientRect(), svg = $('#scene>svg'), vr = canPan() ? svg.getBoundingClientRect() : sr;
  const cx = tr.x + tr.width / 2, cy = tr.y + tr.height / 2, u = 1600 / vr.width, size = Math.max(150, Math.min(230, sr.width * .2));
  const R = Math.max(55, Math.min(95, Math.max(tr.width, tr.height) * u * .6)), keep = (v, max) => Math.max(size / 2 + 4, Math.min(max - size / 2 - 4, v));
  const lx = keep(cx - sr.x, sr.width), ly = keep(cy - sr.y, sr.height);
  const lens = el(`<div class="lens" style="left:${lx - size / 2}px;top:${ly - size / 2}px;width:${size}px;height:${size}px"><div class="hd"></div><div class="lc"><svg style="${svg.style.cssText || '--px:0;--py:0'}" viewBox="${(cx - vr.x) * u - R} ${(cy - vr.y) * u - R} ${2 * R} ${2 * R}"><use href="#sceneRoot"></use></svg><div class="gl"></div></div></div>`);
  const bub = el(`<div class="cluebub" style="left:${sr.width < 520 ? sr.width / 2 : Math.max(150, Math.min(sr.width - 150, lx))}px;top:${Math.max(110, ly - size / 2 - 8)}px"><div class="en">${esc(clue.en)}</div><div class="zh">${esc(clue.zh)}</div></div>`);
  stage.append(lens, bub); sfx('chime');
  const done = () => { lens.remove(); bub.remove(); }; bub.onclick = done; setTimeout(done, 3900);
}

/* ---------- 數字鎖、時鐘、書 ---------- */
function openDial(o) {
  const L = o.lock, dig = [...L.code].map(() => 0);
  const card = makeCard({
    title: 'Number lock 數字鎖', sub: `${esc(L.ask.en)} ${esc(L.ask.zh)}`, cls: 'narrow',
    body: `${L.sentence && S.diff !== 'hard' ? '<p class="sentence"></p>' : ''}<div class="lockbox">${dig.map((_, i) => `<div class="dial"><button type="button" data-i="${i}" data-s="1" aria-label="Up 加一">▲</button><output aria-live="polite">0</output><button type="button" data-i="${i}" data-s="9" aria-label="Down 減一">▼</button></div>`).join('')}</div>${FB}`,
    actions: [btn(`${IC.bulb} Hint 提示`, 'ghost', () => { S.hints++; save(); tip(fb, L.hint); }), btn(`${IC.lock} Unlock 開鎖`, 'gold', check)]
  });
  const fb = $('.fb', card), box = $('.lockbox', card), line = $('.sentence', card);
  const show = () => { if (line) line.innerHTML = esc(L.sentence).replace(/\{(\d)\}/g, (_, i) => `<u>${NUM_WORD[dig[i]]}</u>`); };
  card.querySelectorAll('.dial button').forEach(b => { b.onclick = () => { if (!canDismiss()) return; const i = +b.dataset.i; dig[i] = (dig[i] + +b.dataset.s) % 10; card.querySelectorAll('output')[i].textContent = dig[i]; show(); sfx('click'); }; });
  function check() {
    if (!canDismiss()) return;
    if (dig.join('') !== L.code) { sfx('bad'); box.classList.remove('wrong'); void box.offsetWidth; box.classList.add('wrong'); fb.className = 'fb no'; fb.innerHTML = 'Not the code. Try again! <span class="zh">密碼不對,再試一次!</span>'; return; }
    setF(o.id); fb.className = 'fb good'; fb.textContent = 'Click! It opens! 喀!打開了!'; sfx('good'); leaveModal(800, () => opened(o));
  }
  show(); if (D().lockHint) tip(fb, L.hint);
  openModal(card);
}
function openClock(o) {
  const text = D().clockText, t = say(`It is ${NUM_WORD[o.hour]} o'clock.`, `現在是 ${o.hour} 點。`);
  setF(o.id); addNote(text ? t : say('I saw a clock on the wall.', '我看過牆上的時鐘。'));
  openModal(makeCard({ title: 'The Clock 時鐘', sub: 'Look at the time. 看看現在幾點。', cls: 'narrow', body: `<div class="clockbig">${bigClock(o.hour)}</div>${text ? `<p class="center"><b class="en">${esc(t.en)}</b><br><span class="zh">${esc(t.zh)}</span></p>` : ''}`, actions: [...(text ? [btn(`${IC.play} Listen 朗讀`, 'ghost', () => speak(t.en, .85))] : []), okBtn()] }));
  decorate();
}
function openBook(o) {
  let i = 0; setF(o.id); o.pages.forEach(addNote);
  const card = makeCard({ title: `${esc(o.name.en)} ${esc(o.name.zh)}`, body: '<div class="bookwrap"><div class="bk"></div><div class="pagectl"></div></div>', actions: [okBtn('Close 關閉')] });
  const turn = (d) => { i += d; sfx('slide'); show(); }, prev = btn('‹ Prev 上一頁', 'ghost', () => turn(-1)), next = btn('Next 下一頁 ›', 'ghost', () => turn(1)), num = el('<span class="small"></span>');
  $('.pagectl', card).append(prev, num, next);
  function show() { const p = o.pages[i]; $('.bk', card).innerHTML = `<div class="pgin"><p class="en">${esc(p.en)}</p><p class="zh">${esc(p.zh)}</p></div>`; num.textContent = `${i + 1} / ${o.pages.length}`; prev.disabled = !i; next.disabled = i === o.pages.length - 1; }
  show(); openModal(card); decorate();
}

/* ---------- 點擊場景 ---------- */
const NOTHING = say('Nothing special here.', '這裡沒什麼特別的。'), NO_USE = say('That does not work here.', '這裡不能這樣用。');
function opened(o) {
  decorate(); sfx('slide');
  setTimeout(() => { if (!got(o.gives) && !modal) magnify($('.inside', spotEl(o.id)), o.clue || say('There is something inside!', '裡面有東西!')); }, REDUCE ? 50 : 700);
}
const CLICK = {
  task(o) { if (solved(o.id)) return toast(say('Done! You solved this one.', '這個已經完成囉!')); startTask(taskOf(o.id)); },
  look(o) { sfx('click'); toast(o.say || NOTHING); },
  cover(o) {
    if (F(o.id)) return toast(say('It is already moved.', '已經移開了。'));
    setF(o.id); sfx('slide'); decorate();
    setTimeout(() => { const p = Object.values(SPOTS).find(x => x.under === o.id && visible(x)); if (p && !modal) magnify(spotEl(p.id), o.clue || say('Look! Something is here.', '看!這裡有東西。')); }, REDUCE ? 50 : 1050);
  },
  pickup(o, g) { giveItem(o.item, $('.art', g)); },
  clock: openClock, book: openBook,
  box(o, g) {
    if (F(o.id)) return got(o.gives) ? toast(say('Nothing else here.', '這裡沒有別的東西了。')) : giveItem(o.gives, $('.inside', g));
    const L = o.lock;
    if (L && L.code) return openDial(o);
    if (L) { sfx('bad'); return toast(L.say); }
    setF(o.id); opened(o);
  },
  exit(o) {
    if (F(o.id)) return leaveRoom(o);
    if (has(o.needs) && tasksDone()) { removeItem(o.needs); setF(o.id); decorate(); sfx('key'); return leaveRoom(o); }
    const row = (en, zh, state, ok) => `<li class="need"><span><b>${esc(en)}</b><br><span class="zh">${esc(zh)}</span></span><span class="en ${ok ? 'yes' : ''}">${state}</span></li>`, n = G.items[o.needs].name;
    openModal(makeCard({ title: 'The door is locked. 門鎖住了', sub: 'You need two things. 需要完成兩件事:', cls: 'narrow', body: `<ul class="howto">${row(`Finish ${TOTAL} tasks`, `完成 ${TOTAL} 個任務`, `${S.solved.length}/${TOTAL}`, tasksDone())}${row(`Find the ${n.en}`, `找出${n.zh}`, has(o.needs) ? IC.check : '—', has(o.needs))}</ul>`, actions: [okBtn()] }));
  }
};
function onSpot(id) {
  if (modal || !playing) return;
  const o = SPOTS[id], g = spotEl(id);
  if (SEL && o.type === 'box' && o.lock && o.lock.item && !F(id)) {
    if (SEL !== o.lock.item) { sfx('bad'); return toast(NO_USE); }
    removeItem(SEL); setF(id); return opened(o);
  }
  CLICK[o.type](o, g);
}

/* ---------- 提示:從出口往回推,找出現在該做的一步 ---------- */
const HINT = {
  task: say('Do the tasks. Look for sparkling objects!', '去完成任務,找閃閃發光的物件!'), cover: say('Something may be hiding under it!', '下面也許藏著東西!'),
  pickup: say('Pick up the shiny thing.', '撿起閃閃發光的東西。'), clock: say('Look at the clock.', '看看時鐘。'), book: say('Read the book.', '讀一讀這本書。'),
  look: say('Look at it carefully.', '仔細看看它。'), exit: say('Use the key on the door!', '用鑰匙打開門吧!')
};
function nextStep() {
  const step = (o, t) => ({ id: o.id, tip: t || o.hint || HINT[o.type] });
  function find(item) {
    if (got(item)) return null;
    const c = G.combine.find(k => k.gives === item);
    if (c) return find(c.of[0]) || find(c.of[1]) || { bag: c.of, tip: say('Open your bag. Tap one piece, then tap the other.', '看看背包:先點一個零件,再點另一個。') };
    const o = Object.values(SPOTS).find(x => x.item === item || x.gives === item);
    if (o.type === 'pickup') return o.under && !F(o.under) ? step(SPOTS[o.under]) : step(o);
    if (F(o.id)) return step(o, say('Take the thing inside.', '拿出裡面的東西。'));
    const L = o.lock || {}, clue = L.clue && SPOTS[L.clue];
    if (L.item) return find(L.item) || step(o, say(`Tap the ${G.items[L.item].name.en} in your bag, then tap here.`, `先點背包裡的${G.items[L.item].name.zh},再點這裡。`));
    return clue && ['clock', 'book'].includes(clue.type) && !F(clue.id) ? step(clue) : step(o, L.hint || say('Open it.', '打開它。'));
  }
  const open = TASK_SPOTS.find(id => !solved(id));
  return (!F(EXIT.id) && find(EXIT.needs)) || step(SPOTS[open] || EXIT);
}
function useHint() {
  if (cur) { if (!cur.done) { markHint(cur); cur.hintFn(); } return; }
  if (modal || !playing) return;
  S.hints++; save(); sfx('click');
  const h = nextStep(); toast(h.tip);
  if (h.bag) { $('#bagbar').classList.add('flash'); return setTimeout(() => $('#bagbar').classList.remove('flash'), 2800); }
  if (!D().ring) return;     // Hard 只有文字提示
  const g = spotEl(h.id); revealSpot(g, true);
  const b = artBox(g), ring = `<circle class="ring" cx="${b.x + b.width / 2}" cy="${b.y + b.height / 2}" r="${Math.max(50, Math.min(b.width, b.height) / 2 + 20)}"/>`;
  g.insertAdjacentHTML('afterend', ring); const r = g.nextElementSibling; g.classList.add('pulse');
  setTimeout(() => { r.remove(); g.classList.remove('pulse'); }, 3000);
}
function onTaskDone() { decorate(); if (tasksDone()) toast(has(EXIT.needs) ? say('All tasks done! Use the key on the door.', '任務完成!用鑰匙打開門吧。') : say('All tasks done! Now find the key.', '任務完成!接著找出鑰匙。')); }

/* ---------- 手機操作:直式時房間放大,可滑動或按左右鈕 ---------- */
const PHONE = matchMedia('(max-width:620px) and (orientation:portrait)');
const scene = $('#scene');
const canPan = () => scene.scrollWidth > scene.clientWidth + 2 && getComputedStyle(scene).overflowX === 'auto';
function updateNav() { $('#roomL').disabled = scene.scrollLeft < 4; $('#roomR').disabled = scene.scrollLeft > scene.scrollWidth - scene.clientWidth - 4; }
function resetView() {
  PHONE.matches ? $('#roomR').before($('#progBadge')) : $('#stage').append($('#progBadge'));
  scene.scrollLeft = 0; $('#roomR').classList.toggle('nudge', PHONE.matches); updateNav();
}
function revealSpot(t, smooth) {
  if (!canPan()) return;
  const a = scene.getBoundingClientRect(), b = t.getBoundingClientRect();
  if (b.left >= a.left + 8 && b.right <= a.right - 8) return;
  scene.scrollTo({ left: scene.scrollLeft + b.left + b.width / 2 - a.left - a.width / 2, behavior: smooth && !REDUCE ? 'smooth' : 'instant' });
}
const pan = (d) => { sfx('click'); scene.scrollBy({ left: d * scene.clientWidth * .5, behavior: REDUCE ? 'instant' : 'smooth' }); };
$('#roomL').onclick = () => pan(-1); $('#roomR').onclick = () => pan(1);
scene.addEventListener('scroll', () => { $('#roomR').classList.remove('nudge'); updateNav(); }, { passive: true });
PHONE.addEventListener('change', () => { if (playing) resetView(); });
scene.addEventListener('click', e => {
  const g = e.target.closest('[data-spot]'); if (!g) return;
  if (!REDUCE) {
    const b = artBox(g); g.insertAdjacentHTML('afterend', `<circle class="ripple" cx="${b.x + b.width / 2}" cy="${b.y + b.height / 2}" r="${Math.min(120, Math.max(b.width, b.height) / 2 + 14)}"/>`);
    const c = g.nextElementSibling; g.classList.add('tapped'); setTimeout(() => { c.remove(); g.classList.remove('tapped'); }, 620);
  }
  onSpot(g.dataset.spot);
});
scene.addEventListener('keydown', e => { const g = e.target.closest('[data-spot]'); if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); onSpot(g.dataset.spot); } });

/* 視差:背景隨滑鼠或手指輕微移動 */
const PAR = { tx: 0, ty: 0, x: 0, y: 0 };
if (!REDUCE) {
  $('#stage').addEventListener('pointermove', e => { const r = e.currentTarget.getBoundingClientRect(); PAR.tx = ((e.clientX - r.left) / r.width - .5) * 2; PAR.ty = ((e.clientY - r.top) / r.height - .5) * 2; });
  requestAnimationFrame(function move() {
    requestAnimationFrame(move); const svg = $('#scene>svg'); if (!svg || !playing) return;
    PAR.x += (PAR.tx - PAR.x) * .07; PAR.y += (PAR.ty - PAR.y) * .07; svg.style.setProperty('--px', PAR.x.toFixed(3)); svg.style.setProperty('--py', PAR.y.toFixed(3));
  });
}

/* ---------- 開始、續玩、離開房間與結算 ---------- */
const show = (id) => { for (const s of ['start', 'game', 'end']) $('#' + s).hidden = s !== id; $('#hud').hidden = id !== 'game'; $('.homebar').hidden = id === 'game'; playing = id === 'game'; scrollTo(0, 0); };
function enterRoom() {
  SEL = null; scene.innerHTML = drawRoom(); show('game');
  $('#ribbon').innerHTML = `<b>${esc(G.room.en)}</b><span>${esc(G.room.zh)}</span>`; $('#goal').innerHTML = `<b>Goal 目標:</b> ${two(G.goal)}`;
  makeParticles($('#particles')); renderHud(); decorate(); resetView(); startMusic();
  const st = $('#stage'); st.classList.add('entering'); setTimeout(() => st.classList.remove('entering'), 1400);
}
function startNew(diff) {
  const order = shuffle(TASK_SPOTS.map((_, i) => i));
  S = freshState({ diff, place: Object.fromEntries(TASK_SPOTS.map((id, i) => [id, order[i]])) }); save(); enterRoom();
  openModal(makeCard({ title: 'The Story 故事', body: `<ul class="howto">${G.story.map(s => `<li><span class="en">${esc(s.en)}</span><br><span class="zh">${esc(s.zh)}</span></li>`).join('')}</ul>`, actions: [okBtn('Begin 開始')] }));
}
function leaveRoom(o) {
  playing = false; save(); sfx('door');
  const d = spotEl(o.id), b = d.getBoundingClientRect(), s = $('#stage').getBoundingClientRect(), k = REDUCE ? .05 : 1;
  d.classList.add('opening');
  setTimeout(() => { scene.style.transformOrigin = `${(b.x + b.width / 2 - s.x) / s.width * 100}% ${(b.y + b.height / 2 - s.y) / s.height * 100}%`; scene.classList.add('zoomin'); }, 950 * k);
  setTimeout(() => $('#flash').classList.add('on'), 1900 * k);
  setTimeout(() => { showEnd(); scene.classList.remove('zoomin'); $('#flash').classList.remove('on'); }, 2350 * k);
}
const accuracy = () => Math.round(S.firstTry / TOTAL * 100) + '%';
function showEnd() {
  S.finished = true; save(); stopSpeak(); show('end'); sfx('win'); burst(innerWidth / 2, innerHeight * .35, 60);
  $('#endArt').innerHTML = itemSvg(EXIT.needs, 170);
  const cell = (l, v) => `<div class="stat2"><small>${l}</small><b>${esc(v)}</b></div>`;
  $('#endStats').innerHTML = cell('Name 暱稱', WHO) + cell('Score 總分', `${S.score} / 100`) + cell('Time 時間', fmt(S.elapsed)) + cell('First try 首次答對', accuracy()) + cell('Hints 提示', S.hints) + cell('Level 難度', `${D().label} ${D().zh}`);
  $('#endReview').innerHTML = `<h3>Review 錯題複習 (${S.mistakes.length})</h3>${S.mistakes.length ? `<ul>${S.mistakes.map(m => `<li>${esc(m.q)}<br>Answer 答案: <b>${esc(m.a)}</b> <span class="zh">${esc(m.zh)}</span></li>`).join('')}</ul>` : '<p class="center">No mistakes. Perfect! 全部一次答對,太厲害了!</p>'}`;
}
function drawCert() {
  const cv = document.createElement('canvas'); cv.width = 1400; cv.height = 990; const g = cv.getContext('2d');
  const text = (t, x, y, size, color, w = 500) => { do { g.font = `${w} ${size}px Fredoka,"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif`; size -= 4; } while (g.measureText(t).width > 1180 && size > 20); g.fillStyle = color; g.fillText(t, x, y); };
  const bg = g.createLinearGradient(0, 0, 0, 990); bg.addColorStop(0, '#0a0e2e'); bg.addColorStop(1, '#3a2685'); g.fillStyle = bg; g.fillRect(0, 0, 1400, 990);
  g.strokeStyle = '#ffd25e'; g.lineWidth = 10; g.strokeRect(36, 36, 1328, 918); g.lineWidth = 3; g.strokeRect(58, 58, 1284, 874); g.textAlign = 'center';
  text('Certificate of Escape', 700, 190, 88, '#ffd25e', 700); text(`${G.title.zh} · 闖關證書`, 700, 256, 46, '#c9b8ff', 700); text('This certificate is proudly given to', 700, 350, 34, '#f4f0ff');
  text(WHO, 700, 480, 112, '#fff', 700); g.fillRect(280, 510, 840, 4); text(`for escaping from ${G.title.en}!`, 700, 580, 38, '#f4f0ff');
  [['Score 總分', `${S.score}/100`], ['Time 時間', fmt(S.elapsed)], ['First try 首次答對', accuracy()]].forEach(([a, b], i) => { const x = 330 + i * 370; g.fillStyle = 'rgba(255,255,255,.1)'; g.fillRect(x - 150, 680, 300, 120); text(a, x, 718, 26, '#c9b8ff'); text(b, x, 776, 52, '#ffd25e', 700); });
  text(`${new Date().toLocaleDateString('en-CA')}  ·  ${D().label} ${D().zh}`, 700, 890, 28, '#c9b8ff');
  return cv.toDataURL('image/png');
}
function openCert() {
  const url = drawCert(), save = btn('Download PNG 下載', 'gold', () => { const a = document.createElement('a'); a.href = url; a.download = `${G.id}-certificate.png`; a.click(); });
  openModal(makeCard({ title: 'Your Certificate 闖關證書', body: `<div class="certbox"><img alt="Certificate 證書" src="${url}"><p class="small center">若沒有開始下載,請長按圖片或按右鍵另存。</p></div>`, actions: [save, btn('Close 關閉', 'ghost', () => closeModal())] }));
}
function showHowTo() {
  const li = (en, zh) => `<li><b>${en}</b><br><span class="zh">${zh}</span></li>`;
  openModal(makeCard({ title: 'How to Play 玩法說明', body: `<ul class="howto">${li('Tap things in the room to find tasks.', '點擊房間裡的物件,尋找任務。閃閃發光的是任務物件。')}${li(`Finish ${TOTAL} tasks AND find the key.`, `完成 ${TOTAL} 個任務,並找出鑰匙,再打開門。`)}${li('Tap an item in your bag, then tap an object to use it.', '先點背包裡的道具,再點場景物件來使用。點另一個道具可以組合。')}${li('On a phone, swipe left and right.', '用手機時,左右滑動可以看完整個房間。')}</ul>`, actions: [okBtn('Got it! 我知道了')] }));
}
function goHome() { const j = loadSave(); $('#contRow').hidden = !j; show('start'); stopMusic(); stopSpeak(); fitTitle(); }

/* ---------- 開始畫面(沿用小狐狸共用版型) ---------- */
function fitTitle() {
  const t = $('.title'), z = $('.t2'); if (!t.clientWidth) return;
  for (let f = 1; f >= .4; f -= .05) { t.style.setProperty('--fit', f.toFixed(2)); if (t.scrollWidth <= t.clientWidth && z.scrollWidth <= z.clientWidth && z.offsetHeight <= parseFloat(getComputedStyle(z).lineHeight) * 2.2) break; }
  const c = $('.titlezh'); c.style.fontSize = '';
  for (let s = parseFloat(getComputedStyle(c).fontSize); c.scrollWidth > c.clientWidth && s > 10;) c.style.fontSize = --s + 'px';
}
document.title = `${G.title.en} ${G.title.zh}`; document.documentElement.style.setProperty('--fox-bg', `url("${$('#castleImg').src}")`);
$('.t1').textContent = G.title.lead; $('.t2').textContent = G.title.en; $('.titlezh span').textContent = G.title.zh;
const mark = () => document.querySelectorAll('.dopt').forEach(l => l.classList.toggle('on', $('input', l).checked));
$('#diffBox').onchange = mark; mark();
const readName = () => { WHO = $('#inNick').value.trim() || 'Explorer'; };
const resume = () => { readName(); S = loadSave(); enterRoom(); toast(say('Welcome back!', '歡迎回來,繼續上次的進度!')); };
$('#nameForm').onsubmit = (e) => {
  e.preventDefault(); const diff = $('input[name=diff]:checked').value;
  if (!loadSave()) { readName(); return startNew(diff); }
  openModal(makeCard({ title: 'Start again? 重新開始?', cls: 'narrow', body: '<p class="center">Your saved game will be cleared.<br><span class="zh">上次的進度會被清除。</span></p>', actions: [btn('Continue 繼續上次進度', 'gold', () => { closeModal(true); resume(); }), btn('New game 重新開始', 'ghost', () => { closeModal(true); readName(); startNew(diff); })] }));
};
$('#btnContinue').onclick = resume;
$('#btnHow').onclick = showHowTo; $('#btnHint').onclick = useHint; $('#bLook').onclick = openLook; $('#bNotes').onclick = openNotes;
$('#btnHome').onclick = () => { if (!modal && playing) { save(); goHome(); } };
$('#btnHome2').onclick = (e) => { if (location.protocol === 'file:') { e.preventDefault(); openModal(makeCard({ title: 'Home 回首頁', cls: 'narrow', body: '<p class="center">試玩檔沒有連到平台。放上網站後,這個按鈕會回到英語冒險島首頁。</p>', actions: [okBtn()] })); } };
$('#btnMusic').onclick = () => { SET.music = !SET.music; store.set(SET_KEY, SET); SET.music ? startMusic() : stopMusic(); renderHud(); };
$('#btnSfx').onclick = () => { SET.sfx = !SET.sfx; store.set(SET_KEY, SET); renderHud(); sfx('click'); };
$('#btnCert').onclick = openCert; $('#btnAgain').onclick = goHome;
document.addEventListener('keydown', e => { if (e.key === 'Escape' && SEL && !modal) { SEL = null; renderBag(); } });
addEventListener('pagehide', () => { if (playing) save(); });
addEventListener('resize', fitTitle);
$('#icTime').innerHTML = IC.clock; $('#icStar').innerHTML = IC.star; $('#btnHint').innerHTML = `${IC.bulb}<span class="lbl">Hint 提示</span>`;
$('#btnMusic').innerHTML = IC.music; $('#btnSfx').innerHTML = IC.sound; $('#btnHome').innerHTML = `${IC.home}<span class="lbl">Home 開始畫面</span>`;
goHome();
