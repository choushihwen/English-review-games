/* 共用引擎二:題型。題目全部由 bank.json 傳入,build(c, q) 回傳一張卡片。
 * 新增題型時,在 TASKS 加一個函式,並在 build_room.py 的 TASK_FIELDS 登記欄位。 */
const W = B.words || {};
const zhOf = (t) => W[t] && W[t].zh;
const picOf = (t) => `<img class="pic" alt="" src="${ART[W[t].picture].src}">`;
const hintBtn = () => btn(`${IC.bulb} Hint 提示`, 'ghost', useHint);
const tip = (fb, t) => { fb.className = 'fb tip'; fb.innerHTML = two(t); };
const TRY = 'Not quite. Try again! <span class="zh">不對喔,再試一次!</span>';
const FB = '<div class="fb" aria-live="polite"></div>';
const blank = (s) => esc(s).replace(/_{2,}/, '<u>&nbsp;</u>');

/* 依難度挑選項。題庫的錯誤選項由最像排到最不像,Hard 取最像的 */
function pickOptions(q) {
  const wrong = q.options.filter(o => o !== q.answer);
  return shuffle([q.answer, ...(D().near ? wrong : shuffle(wrong)).slice(0, D().opts - 1)]);
}
function choices(c, card, q, html, kind = '') {
  const fb = $('.fb', card), box = $('.opts', card);
  const btns = pickOptions(q).map(o => {
    const b = el(`<button type="button" class="opt ${kind}" data-id="${esc(o)}" ${kind ? 'aria-label="Picture option 圖片選項"' : ''}>${html(o)}</button>`);
    b.onclick = () => {
      if (c.done) return;
      if (o === q.answer) {
        b.classList.add('ok'); btns.forEach(x => { x.disabled = true; if (x !== b) x.classList.add('dim'); });
        fb.className = 'fb good'; fb.textContent = 'Correct! 答對了!'; return finishTask(c);
      }
      b.classList.add('bad'); b.disabled = true; noteWrong(c); fb.className = 'fb no'; fb.innerHTML = TRY;
    };
    box.append(b); return b;
  });
  c.eliminate = () => { const x = btns.find(b => !b.disabled && b.dataset.id !== q.answer); if (x) { x.disabled = true; x.classList.add('dim'); } };
}
const withZh = (o) => esc(o) + (D().showZh && zhOf(o) ? `<br><span class="zh optzh">${esc(zhOf(o))}</span>` : '');

/* 排序:依序點字母或單字。目標與題庫答案一致,干擾字不會組成第二個答案 */
function orderUI(c, tokens, target, join, fb) {
  const N = target.length, PRE = Math.min(D().pre, N - 1), goal = join(target);
  const scramble = (list) => shuffleDiff(list, p => join(p.map(x => x.t)) === goal);
  let pool = scramble(tokens.map(t => ({ t, used: false }))), placed = [];
  const wrap = el('<div class="ord"><div class="slots"></div><div class="pool"></div><div class="actions"></div></div>');
  const slots = $('.slots', wrap), poolEl = $('.pool', wrap);
  const take = (i) => { pool[i].used = true; placed.push(i); };
  function reset() { pool.forEach(p => { p.used = false; }); placed = []; for (let k = 0; k < PRE; k++) take(pool.findIndex(p => !p.used && p.t === target[k])); render(); }
  const act = (icon, label, cls, fn) => btn(`${icon} ${label}`, cls, () => { if (!c.done) fn(); });
  const bUndo = act(IC.undo, 'Undo 退回', 'ghost', () => { if (placed.length > PRE) pool[placed.pop()].used = false; render(); });
  const bCheck = act(IC.check, 'Check 檢查', 'gold', check);
  $('.actions', wrap).append(bUndo, act(IC.clear, 'Clear 清除', 'ghost', reset), act(IC.shuf, 'Shuffle 重新排列', 'ghost', () => { pool = scramble(pool); reset(); }), bCheck);
  function render() {
    slots.className = 'slots';
    slots.innerHTML = placed.map((i, k) => `<span class="slot fill${k < PRE ? ' lock' : ''}">${esc(pool[i].t)}</span>`).join('') || '<span class="slot" aria-hidden="true">&nbsp;</span>';
    poolEl.replaceChildren(...pool.map((p, i) => { const b = el(`<button type="button" class="tile" ${p.used ? 'disabled' : ''}>${esc(p.t)}</button>`); b.onclick = () => { if (c.done || p.used || placed.length >= N) return; take(i); sfx('click'); render(); }; return b; }));
    bCheck.disabled = placed.length !== N; bUndo.disabled = placed.length <= PRE;
  }
  function check() {
    if (placed.length !== N || slots.classList.contains('wrong')) return;
    if (join(placed.map(i => pool[i].t)) === goal) { slots.classList.add('right'); fb.className = 'fb good'; fb.textContent = 'Correct! 答對了!'; return finishTask(c); }
    slots.classList.add('wrong'); noteWrong(c); fb.className = 'fb no'; fb.innerHTML = TRY;
    setTimeout(() => { if (!c.done) reset(); }, 900);
  }
  c.glowNext = () => {
    if (!placed.every((i, k) => pool[i].t === target[k])) return false;
    const i = pool.findIndex(p => !p.used && p.t === target[placed.length]), b = poolEl.children[i];
    if (b) { b.classList.add('glow'); setTimeout(() => b.classList.remove('glow'), 2400); }
    return true;
  };
  reset(); return wrap;
}
const orderHint = (c, fb, t) => () => tip(fb, c.glowNext() ? t : say('Press Undo first.', '先按「退回」再試試。'));
const sentJoin = (t) => t.join(' ').replace(/ ([.?!,])/g, '$1');
const sentTokens = (s) => s.match(/[A-Za-z0-9'’-]+|[.?!,]/g);

const TASKS = {
  /* 看圖選字 */
  picture(c, q) {
    const card = makeCard({ title: 'What is this? 這是什麼?', sub: 'Look and choose. 看圖片,選出正確的英文。', body: `<div class="media">${picOf(q.answer)}</div><div class="opts"></div>${FB}`, actions: [hintBtn()] });
    c.review = { q: `Picture 圖片:${zhOf(q.answer)}`, a: q.answer, zh: '' };
    choices(c, card, q, withZh);
    c.hintFn = () => { if (S.diff !== 'hard') c.eliminate(); tip($('.fb', card), say(`It starts with "${q.answer[0]}".`, `開頭是「${q.answer[0]}」。`)); };
    return card;
  },
  /* 選擇填空或問答 */
  choice(c, q) {
    const card = makeCard({ title: 'Choose 選一選', sub: 'Read and choose. 讀一讀,選出答案。', body: `<p class="sentence">${blank(q.prompt)}</p>${D().showZh ? `<p class="zh center">${esc(q.zh)}</p>` : ''}<div class="opts"></div>${FB}`, actions: [hintBtn()] });
    c.review = { q: q.prompt, a: q.answer, zh: q.zh };
    choices(c, card, q, withZh);
    c.hintFn = () => { if (S.diff !== 'hard') c.eliminate(); tip($('.fb', card), q.hint || say('Read the sentence again.', q.zh)); };
    return card;
  },
  /* 字母拼字 */
  spell(c, q) {
    const word = [...q.answer], abc = shuffle([...'abcdefghijklmnopqrstuvwxyz'].filter(l => !q.answer.toLowerCase().includes(l)));
    const card = makeCard({ title: 'Magic Spelling 魔法拼字', sub: 'Tap the letters in order. 依序點字母,拼出單字。', body: `${W[q.answer] && W[q.answer].picture && S.diff !== 'hard' ? `<div class="media">${picOf(q.answer)}</div>` : ''}<p class="sentence">${blank(q.prompt)}</p>${S.diff !== 'hard' ? `<p class="zh center">${esc(q.zh)}</p>` : ''}${FB}`, actions: [hintBtn()] });
    const fb = $('.fb', card); fb.before(orderUI(c, [...word, ...abc.slice(0, D().letters)], word, t => t.join(''), fb));
    c.review = { q: q.prompt, a: q.answer, zh: q.zh };
    c.hintFn = orderHint(c, fb, say('Look at the glowing letter.', '看看發光的字母,它是下一個!'));
    return card;
  },
  /* 聽力選圖 */
  listen(c, q) {
    const card = makeCard({
      title: 'Listen and choose 聽一聽,選圖片', sub: 'Press play. Choose the picture you hear. 按播放鍵,選出你聽到的圖片。',
      body: `<div class="audio"><button type="button" class="abtn">${IC.play} Play 播放</button><button type="button" class="abtn slow">${IC.slow} Slow 慢速</button></div><div class="speechtext" hidden><span class="en">${esc(q.say)}</span><br><span class="zh">${esc(q.zh)}</span></div><div class="opts"></div>${FB}`,
      actions: [hintBtn(), btn('Show text 聽不到?看文字', 'ghost showtext', () => { if (c.done) return; if (!c.hinted) markHint(c); showText(); })]
    });
    const [bPlay, bSlow] = card.querySelectorAll('.abtn');
    function showText() { $('.speechtext', card).hidden = false; $('.showtext', card).hidden = true; }
    const play = (rate, b) => { b.classList.add('on'); if (!speak(q.say, rate, () => b.classList.remove('on'))) showText(); };
    bPlay.onclick = () => play(.9, bPlay); bSlow.onclick = () => play(.55, bSlow);
    c.review = { q: `Listen 聽力:${q.say}`, a: q.answer, zh: q.zh };
    choices(c, card, q, picOf, 'pic-opt');
    c.hintFn = () => { play(.55, bSlow); if (S.diff !== 'hard') c.eliminate(); tip($('.fb', card), say('Listen again slowly.', '再慢慢聽一次。')); };
    if (!TTS.ok || D().showText) showText();
    setTimeout(() => { if (cur === c && !c.done && TTS.ok) play(D().rate, D().rate < .8 ? bSlow : bPlay); }, 450);
    return card;
  },
  /* 句子重組 */
  order(c, q) {
    const target = sentTokens(q.answer), have = target.map(t => t.toLowerCase());
    const more = (q.extra || []).filter(w => !have.includes(w.toLowerCase())).slice(0, D().words);
    const card = makeCard({ title: 'Magic Sentence 魔法句子', sub: 'Tap the words in order. 依序點單字,組成句子。', body: `${D().showZh ? `<p class="zh center">${esc(q.zh)}</p>` : ''}${FB}`, actions: [hintBtn()] });
    const fb = $('.fb', card); fb.before(orderUI(c, [...target, ...more], target, sentJoin, fb));
    c.review = { q: `Order the words 句子重組`, a: q.answer, zh: q.zh };
    c.hintFn = orderHint(c, fb, say('Look at the glowing word.', S.diff === 'hard' ? '看看發光的單字,它是下一個!' : `${q.zh} 看看發光的單字!`));
    return card;
  },
  /* 短文閱讀 */
  read(c, q) {
    const card = makeCard({
      title: 'Read and answer 讀一讀', sub: 'Read the story. Answer the question. 讀短文,回答問題。',
      body: `<div class="read"><div class="paper"><div class="ptxt">${q.passage.map(s => `<span>${esc(s)}</span>`).join(' ')}</div><div class="pzh" ${D().showZh ? '' : 'hidden'}>${esc(q.passageZh)}</div></div>
      <div><p class="sentence">${esc(q.prompt)}</p>${S.diff !== 'hard' ? `<p class="zh center">${esc(q.zh)}</p>` : ''}<div class="opts"></div>${FB}</div></div>`,
      actions: [btn(`${IC.play} Listen 朗讀`, 'ghost', () => speak(q.passage.join(' '), .85)), hintBtn()]
    });
    c.review = { q: q.prompt, a: q.answer, zh: q.zh };
    choices(c, card, q, withZh);
    c.hintFn = () => {
      if (S.diff !== 'hard') c.eliminate();
      const s = card.querySelectorAll('.ptxt>span')[q.ref]; if (!$('mark', s)) s.innerHTML = `<mark>${s.innerHTML}</mark>`;
      s.scrollIntoView({ block: 'nearest' }); tip($('.fb', card), say('Read the yellow sentence.', '看看黃色標記的句子。'));
    };
    return card;
  }
};
function startTask(i) {
  sfx('click'); cur = newCur(i);
  openModal(TASKS[B.tasks[i].type](cur, B.tasks[i]), { onClose: () => { cur = null; } });
}
