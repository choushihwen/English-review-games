"""魔法城堡五關完整通關:依遊戲自己的提示順序,用滑鼠或觸控點擊畫面,從登記卡玩到結算。

用法(從專案根目錄):
    python magic-castle/tests/test_full.py [--chrome /path/to/chromium] [--only easy]
三種難度同時執行。只使用虛構暱稱,不連外部網站。聽力只驗證答題流程,不驗證發音。
"""
import argparse
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
RUNS = {'easy': (820, 1180, True), 'normal': (1366, 768, False), 'hard': (390, 899, True)}

# 題庫與場景的對應關係:換單字或句型時最容易漏改的地方
DATA_CHECK = """() => {
  const bad = [], need = (ok, msg) => { if (!ok) bad.push(msg); };
  const vocab = Object.keys(DATA.vocab), both = o => o && o.en && o.zh;
  vocab.forEach(k => { need(ACT[k], `單字 ${k} 沒有圖示`); need(both(DATA.vocab[k]), `單字 ${k} 缺英文或中文`); });
  Object.entries(SIMILAR).forEach(([k, list]) => [k, ...list].forEach(x => need(vocab.includes(x), `SIMILAR 用到不存在的單字 ${x}`)));
  DATA.level1.forEach(q => need(vocab.includes(q.vocab), `第 1 關單字 ${q.vocab} 不存在`));
  DATA.level2.forEach(q => { need(ACT[q.icon], `第 2 關 ${q.word} 沒有圖示`); need(q.sentence.split('____').length === 2, `第 2 關 ${q.word} 需要一個 ____`); });
  DATA.level3.forEach(q => need(q.type === 'icon' ? ACT[q.answer] : q.type === 'clock' && q.answer >= 1 && q.answer <= 12 && q.say.at(-1).includes(NUM_WORD[q.answer]), `第 3 關「${q.say}」答案不符`));
  DATA.level4.forEach(q => need(sentJoin(q.sentence.match(/[A-Za-z']+|[.?!,]/g)) === q.sentence, `第 4 關「${q.sentence}」拆字後無法還原`));
  const Q = DATA.level5.questions, texts = { easy: PASSAGES.easy, normal: { passage: DATA.level5.passage, refs: Q.map(q => q.ref) }, hard: PASSAGES.hard };
  need(Q.map(q => q.slot).sort().join() === '0,1,2,3', '第 5 關密碼位置重複或缺漏');
  Q.forEach((q, i) => {
    need(new Set(q.options).size === q.options.length && q.options.includes(q.answer), `第 5 關第 ${i + 1} 題選項有誤`);
    need(NUM_WORD[q.digit] === q.answer, `第 5 關第 ${i + 1} 題數字與答案不符`);
    Object.entries(texts).forEach(([d, t]) => need((t.passage[t.refs[i]] || '').includes(' ' + q.answer), `${d} 短文的提示句沒有第 ${i + 1} 題答案`));
  });
  need(EXPLORE.l1.clock.h === EXPLORE.l1.drawer.answer, '第 1 關時鐘與抽屜密碼不符');
  need(EXPLORE.l2.page.lines.map(l => NUM_WORD.findIndex((w, i) => i && l.en.includes(' ' + w))).join('') === EXPLORE.l2.chest.code, '第 2 關書頁與寶箱密碼不符');
  EXPLORE.combos.forEach(c => [c.a, c.b, c.out].forEach(x => need(EXPLORE.items[x], `組合用到不存在的道具 ${x}`)));
  Object.keys(EXPLORE.items).forEach(k => need(ITEM_ART[k], `道具 ${k} 沒有圖示`));
  for (let n = 1; n <= 5; n++) {
    const box = document.createElement('div'); box.innerHTML = SCENES[n]();
    const spots = [...box.querySelectorAll('[data-spot]')].map(e => e.dataset.spot);
    need(new Set(spots).size === spots.length, `第 ${n} 關場景物件 ID 重複`);
    Object.keys(PROPS[n]).forEach(id => need(spots.includes(id), `第 ${n} 關場景缺少 ${id}`));
    spots.filter(id => id.startsWith('d_')).forEach(id => need(DATA.levels[n].tips[id], `第 ${n} 關 ${id} 沒有英文介紹`));
    if (n < 5) DATA['level' + n].forEach((_, i) => need(spots.includes('t' + i), `第 ${n} 關場景缺少任務 t${i}`));
  }
  return bad;
}"""

# 找出真的點得到該物件的畫面座標;被其他物件蓋住時回傳 null
POINT = """id => {
  const g = document.querySelector(`#scene [data-spot="${id}"]`); if (!g) return null;
  g.scrollIntoView({ block: 'center', behavior: 'instant' });
  const b = g.getBoundingClientRect();
  for (const fy of [.5, .3, .7, .15, .85, .05, .95]) for (const fx of [.5, .3, .7, .15, .85, .05, .95]) {
    const x = b.x + b.width * fx, y = b.y + b.height * fy;
    if (document.elementFromPoint(x, y)?.closest('[data-spot]') === g) return [x, y];
  }
  return null;
}"""
STATE = "JSON.stringify([S.cur, S.keys, S.inv, S.flags, S.solved, S.lockSolved, S.finished, !!modal])"
# 遊戲會延遲約 1 秒才收起答對的卡片、發出道具或打開書頁,等這些完成再走下一步
SETTLED = """() => !(cur && cur.done) && ![
  [2, F('float2'), 'pageR'], [2, F('chest2'), 'gkey'], [4, F('owl4'), 'gkey'], [5, S.lockSolved, 'gkey']
].some(([n, ready, item]) => S.cur === n && ready && !got(item))
  && !(S.cur === 2 && got('fullPage') && !S.notes.some(x => x.en.startsWith(EXPLORE.l2.page.title)))"""
USE = {(3, 'p_drawer'): 'silverKey', (4, 'd_cauldron'): 'bottle', (4, 'd_owl'): 'elixir'}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    def handle_error(self, *args):             # 換頁時瀏覽器中斷下載,不是測試錯誤
        pass


def play(page, touch):
    def changed(before, timeout=9000):
        page.wait_for_function(f'b => {STATE} !== b', arg=before, timeout=timeout)

    def tap(spot):
        # 等放大鏡收起、物件動畫停止後再點
        page.wait_for_function("!document.querySelector('.lens,.cluebub')", timeout=9000)
        page.evaluate('id => typeof revealSpot === "function" && revealSpot(document.querySelector(`#scene [data-spot="${id}"]`))', spot)
        page.wait_for_timeout(350)
        for _ in range(12):
            p = page.evaluate(POINT, spot)
            if p:
                return page.touchscreen.tap(*p) if touch else page.mouse.click(*p)
            page.wait_for_timeout(250)
        raise AssertionError(f"第 {page.evaluate('S.cur')} 關 {spot} 點不到")

    def bag(item):
        page.locator('#bagslots button').nth(page.evaluate('i => S.inv.indexOf(i)', item)).click()

    def dial(code):
        for i, d in enumerate(code):
            for _ in range(int(d)):
                page.click(f'.dial button[data-d="{i}"][data-s="1"]')
        page.click('.card .btn.gold')

    def solve():
        """依目前任務作答;第一題先故意答錯一次,驗證扣分與錯題紀錄。"""
        n = page.evaluate('S.cur')
        kind = page.evaluate("cur && (cur.qi === 'lock' ? 'lock' : cur.expected ? 'order' : 'choice')")
        if kind == 'lock':
            return dial(page.evaluate('cur.answer'))
        if kind == 'order':
            tokens = page.evaluate("S.cur === 2 ? DATA.level2[cur.qi].word.split('') : DATA.level4[cur.qi].sentence.match(/[A-Za-z']+|[.?!,]/g)")
            for t in tokens[page.locator('.slots .fill').count():]:
                page.locator('.tile:not([disabled])').evaluate_all('(b, t) => b.find(x => x.textContent === t).click()', t)
            return page.click('.card .btn.gold')
        if n == 1 and not page.evaluate('S.mistakes.length'):
            page.evaluate("[...document.querySelectorAll('.card .opt')].find(b => b.dataset.id !== cur.answer).click()")
            assert page.is_visible('.fb.no') and page.evaluate('S.mistakes.length') == 1
        page.evaluate("[...document.querySelectorAll('.card .opt')].find(b => b.dataset.id === cur.answer).click()")

    def card(step):
        """處理目前開啟的卡片。"""
        n = page.evaluate('S.cur')
        if page.evaluate('!!cur'):
            solve()
        elif page.locator('.card .lockbox').count():
            dial(page.evaluate('n => n === 1 ? String(EXPLORE.l1.drawer.answer) : EXPLORE.l2.chest.code', n))
        elif page.locator('.card .bookwrap').count():
            for _ in range(5):
                if page.locator('.card .corner').count():
                    page.click('.card .corner')
                if page.is_disabled('#bNext'):
                    break
                page.click('#bNext')
            page.evaluate('closeModal()')
        elif page.locator('.card .btn.gold').count():
            page.click('.card .btn.gold')      # 過關、關卡說明、時鐘、查看
        elif step not in ('door', 'gate') and page.locator('.card .howto').count() and len(missed) < 8:
            missed.append(f'第 {n} 關 {step}')   # 小螢幕上點物件卻開到旁邊的門:學生會關掉再點一次
            page.evaluate('closeModal()')
        else:
            raise AssertionError('沒有預期到的卡片:' + page.inner_text('.card') + page.evaluate(STATE))

    seen, missed, step = set(), [], None
    for _ in range(160):
        page.wait_for_function(SETTLED, timeout=9000)
        if page.evaluate('S.finished'):
            return missed
        level, before = page.evaluate('S.cur'), page.evaluate(STATE)
        if level not in seen:
            seen.add(level)
            print(f'  第 {level} 關', flush=True)
        if page.evaluate('!!modal'):
            card(step)
            changed(before)
            continue
        step = page.evaluate('hintStep(S.cur).id')
        if step is None:                       # 提示說要在背包組合
            a, b = page.evaluate('(c => [c.a, c.b])(EXPLORE.combos.find(c => S.inv.includes(c.a) && S.inv.includes(c.b)))')
            bag(a)
            bag(b)
        else:
            item = USE.get((level, step))
            if item and page.evaluate('i => S.inv.includes(i)', item):
                bag(item)
            tap(step)
            try:
                changed(before, 3000)
            except PlaywrightTimeout:          # 小螢幕上物件會晃動,可能點空:學生會再點一次
                missed.append(f'第 {level} 關 {step}')
                assert len(missed) < 8, '多次點擊沒有反應:' + '、'.join(missed)
            continue
        changed(before)
        page.wait_for_timeout(150)
    raise AssertionError('步驟過多,可能卡關')


def run(mode, chrome):
    w, h, touch = RUNS[mode]
    server = Server(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome)
        page = browser.new_context(viewport={'width': w, 'height': h}, has_touch=touch).new_page()
        page.set_default_timeout(9000)
        errors, sent = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: sent.append(r.url) if 'script.google.com' in r.url else None)
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        page.goto(base + 'magic-castle/index.html')
        bad = page.evaluate(DATA_CHECK)
        assert not bad, '\n'.join(bad)
        page.click(f'.dopt[data-d={mode}]')
        page.fill('#inNick', 'Test Fox')
        page.click('#btnStart')
        page.wait_for_function('!!modal')
        page.evaluate('closeModal(true); if (document.querySelector("#game").hidden) renderLevel(1)')
        missed = play(page, touch)
        page.wait_for_selector('#end:not([hidden])')
        got = page.evaluate('({ diff: S.diff, score: S.score, items: S.items, first: S.firstTry, wrong: S.mistakes.length, keys: S.keys.filter(Boolean).length })')
        assert got == dict(diff=mode, score=99, items=25, first=24, wrong=1, keys=5), got
        page.reload()                          # 通關紀錄要留著,再玩一次要歸零
        page.click('#btnContinue')
        page.wait_for_selector('#end:not([hidden])')
        page.click('#btnAgain')
        assert page.evaluate("S.score === 0 && S.cur === 1 && !S.inv.length && S.nick === 'Test Fox'")
        assert not errors, errors
        assert not sent, '測試期間不應傳送成績'
        browser.close()
    server.shutdown()
    print(f'PASS {mode} {w}x{h}:5 關、25 題、99 分', flush=True)
    if missed:
        print('  注意:目標太小,曾點空或誤點到門:' + '、'.join(missed), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chrome')
    ap.add_argument('--only', choices=RUNS)
    a = ap.parse_args()
    if a.only:
        return run(a.only, a.chrome)
    extra = ['--chrome', a.chrome] if a.chrome else []
    jobs = {m: subprocess.Popen([sys.executable, __file__, '--only', m, *extra], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, encoding='utf8') for m in RUNS}
    failed = []
    for mode, job in jobs.items():
        text = job.communicate()[0]
        print(text, end='', flush=True)
        if job.returncode:
            failed.append(mode)
    if failed:
        sys.exit('未通過:' + '、'.join(failed))


if __name__ == '__main__':
    main()
