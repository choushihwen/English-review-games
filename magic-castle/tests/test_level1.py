"""第 1 關「月光魔法臥室」實機流程模擬:真的點擊畫面座標,解完謎題並開門進入第 2 關。

用法(從專案根目錄):
    python magic-castle/tests/test_level1.py [--chrome /path/to/chromium] [--shots 資料夾] [--only 390x899]
需要 Playwright。只使用虛構暱稱,不連外部網站。
"""
import argparse
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SIZES = [(1920, 1080), (1366, 768), (1180, 820), (820, 1495), (390, 899)]
EXTRA = [(360, 640), (844, 390)]   # 較小的手機與手機橫放
TOUCH = {(1180, 820), (820, 1495), (390, 899), (360, 640), (844, 390)}
TASKS = ['t0', 't1', 't2', 't3', 't4']
PUZZLE = ['p_clock', 'p_rug', 'p_rug_item', 'p_drawer', 'door']
DECOYS = ['d_window', 'd_painting', 'd_teddy', 'd_books', 'd_plant', 'd_slippers']

# 在點擊區內取 5×5 個點,回傳點到別的物件的數量,以及點擊區的實際像素大小
PROBE = """id => {
  const h = document.querySelector(`#scene [data-spot="${id}"] .r1hit`), b = h.getBoundingClientRect();
  const s = document.querySelector('#stage').getBoundingClientRect();
  let miss = [];
  for (let i = 1; i <= 5; i++) for (let j = 1; j <= 5; j++) {
    const x = b.x + b.width * i / 6, y = b.y + b.height * j / 6;
    if (x < s.x || x > s.right || y < s.y || y > s.bottom) { miss.push('outside'); continue; }
    const g = document.elementFromPoint(x, y)?.closest('[data-spot]');
    if (!g || g.dataset.spot !== id) miss.push(g ? g.dataset.spot : 'none');
  }
  return { miss, w: Math.round(b.width), h: Math.round(b.height) };
}"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start(page, url, diff='normal'):
    page.goto(url)
    page.fill('#inNick', 'Test Fox')
    page.click(f'.dopt[data-d={diff}]')
    page.click('#nameForm button[type=submit]')
    page.evaluate('closeModal(true); renderLevel(1)')
    page.wait_for_timeout(1500)   # 等進場動畫與插畫載入


def play(page, size, shots, diff='normal'):
    name = f'{size[0]}x{size[1]}' + ('' if diff == 'normal' else '-' + diff)

    def look(spot):                        # 手機版房間比螢幕寬:先用左右鈕捲到看得見的位置
        page.evaluate("""() => { const b = document.querySelector('#stage').getBoundingClientRect(); if (b.bottom > innerHeight || b.top < 0) scrollBy({ top: b.top - 4, behavior: 'instant' }); }""")
        for _ in range(6):
            side = page.evaluate("""id => { const b = document.querySelector(`#scene [data-spot="${id}"] .r1hit`).getBoundingClientRect(), a = document.querySelector('#scene').getBoundingClientRect();
              return !canPan() ? 0 : b.left < a.left - 1 && document.querySelector('#scene').scrollLeft > 4 ? -1 : b.right > a.right + 1 ? 1 : 0; }""", spot)
            if not side or page.is_disabled('#roomL' if side < 0 else '#roomR'):
                return
            page.click('#roomL' if side < 0 else '#roomR')
            page.wait_for_timeout(700)

    def tap(spot, fx=.5, fy=.5):
        look(spot)
        b = page.locator(f'#scene [data-spot="{spot}"] .r1hit').bounding_box()
        x, y = b['x'] + b['width'] * fx, b['y'] + b['height'] * fy
        page.touchscreen.tap(x, y) if size in TOUCH else page.mouse.click(x, y)

    def shot(step):
        if shots:
            page.screenshot(path=str(shots / f'{name}-{step}.png'))

    def modal(on=True):
        page.wait_for_function(f'!!modal === {str(on).lower()}')

    def probe(ids):
        out = {}
        for i in ids:
            look(i)
            r = page.evaluate(PROBE, i)
            assert not r['miss'], f'{name} {i} 點到別的物件: {r["miss"]}'
            assert min(r['w'], r['h']) >= 44, f"{name} {i} 點擊區小於 44px: {r['w']}x{r['h']}"
            out[i] = f"{r['w']}x{r['h']}"
        return out

    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'{name} 出現水平捲動'
    shot('1-start')
    # 進度標籤不可遮住掛畫
    assert page.evaluate("""() => { const a = document.querySelector('#progBadge').getBoundingClientRect(), b = document.querySelector('[data-spot=d_painting] .r1hit').getBoundingClientRect();
      return a.width > 0 && (a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom); }"""), '進度標籤遮住掛畫'
    px = probe(TASKS + ['p_clock', 'p_rug', 'p_drawer', 'door'] + DECOYS)
    assert not page.is_visible('#scene [data-spot="p_rug_item"]'), '地毯移開前不應看到鑰匙零件'

    for d in DECOYS:                       # 裝飾物件:只出現英文提示
        page.evaluate("document.querySelector('#toast').hidden = true")
        tap(d)
        assert page.is_visible('#toast'), d
    if page.evaluate('canPan()'):          # 直式手機:手指滑動會移動房間,且不會誤觸物件
        page.evaluate("document.querySelector('#toast').hidden = true; document.querySelector('#scene').scrollLeft = 0")
        look('p_clock')
        b, cdp = page.locator('#scene').bounding_box(), page.context.new_cdp_session(page)
        x, y = b['x'] + b['width'] * .9, b['y'] + b['height'] * .5
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
        for i in range(1, 13):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x - 15 * i, 'y': y}]})
            page.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        page.wait_for_timeout(500)
        assert page.evaluate("document.querySelector('#scene').scrollLeft > 100 && !modal && document.querySelector('#toast').hidden"), f'{name} 滑動失敗或誤觸'
    tap('door')                            # 還沒解謎:門要鎖著
    modal()
    page.evaluate('closeModal()')

    # 難度差異:Hard 只給文字提示,不畫提示圈,物件也不閃光
    assert page.evaluate('S.diff') == diff
    page.click('#btnHint')
    page.wait_for_timeout(100)
    assert page.is_visible('#toast') and page.locator('#scene .ring').count() == (0 if diff == 'hard' else 1)
    page.wait_for_timeout(900)
    tap('p_rug', .2, .5)                   # 地毯 → 鑰匙頭
    page.wait_for_timeout(1400)
    shot('2-rug')
    page.wait_for_function("!document.querySelector('.lens')", timeout=6000)
    px.update(probe(['p_rug_item', 't1', 'p_drawer', 'd_slippers']))
    tap('p_rug_item')
    page.wait_for_function("S.inv.includes('keyHead')")

    tap('p_clock')                         # 時鐘 → 數字鎖
    modal()
    page.evaluate('closeModal()')
    tap('p_drawer')
    modal()
    assert page.is_visible('.card .fb.tip') == (diff == 'easy')       # Easy 直接給線索
    assert (page.locator('#dsent').count() == 1) == (diff != 'hard')  # Hard 沒有句子輔助
    page.click('.card .btn.gold')          # 密碼 0 必須失敗
    assert page.is_visible('.fb.no') and not page.evaluate("F('drawer1')")
    for _ in range(7):
        page.click('.dial button[data-s="1"]')
    page.click('.card .btn.gold')
    modal(False)
    page.wait_for_timeout(1500)
    shot('3-drawer')
    page.wait_for_function("!document.querySelector('.lens')", timeout=6000)
    tap('p_drawer')
    page.wait_for_function("S.inv.includes('keyShaft')")

    page.click('#bagslots button:nth-child(1)')   # 組合兩個零件
    page.click('#bagslots button:nth-child(2)')
    page.wait_for_function("S.inv.includes('gkey')")
    tap('door')                            # 有鑰匙但任務未完成:仍不能開
    page.wait_for_timeout(200)
    assert not page.evaluate('S.keys[0]')

    for i, t in enumerate(TASKS):
        tap(t, (.15, .5, .85, .5, .5)[i], (.5, .15, .5, .85, .5)[i])   # 刻意點在邊緣
        modal()
        opts = page.locator('.card .opt')
        assert opts.count() == (3 if diff == 'easy' else 4)
        assert (opts.first.locator('.zh').count() == 1) == (diff == 'easy')   # 只有 Easy 的選項附中文
        if i == 0 and diff != 'normal':     # 答錯一次:可重試,扣 1 分
            page.evaluate("[...document.querySelectorAll('.card .opt')].find(b => b.dataset.id !== cur.answer).click()")
            assert page.is_visible('.card .fb.no')
        page.evaluate("[...document.querySelectorAll('.card .opt')].find(b => b.dataset.id === cur.answer).click()")
        modal(False)
        if i == 1:                         # 中途重新整理,進度要留著
            page.reload()
            page.click('#btnContinue')
            page.wait_for_timeout(1500)
            assert page.evaluate("S.solved[1].length === 2 && S.inv.includes('gkey')"), '續玩後進度遺失'
    assert page.evaluate('S.solved[1].length') == 5
    page.wait_for_timeout(300)
    shot('4-done')
    score = page.evaluate('S.score')
    tap('door')                            # 開門 → 第 2 關
    modal()
    assert page.evaluate('S.keys[0]')
    page.click('.card .btn.gold')
    page.wait_for_function('S.cur === 2', timeout=6000)
    assert page.evaluate("!canPan() && !document.querySelector('#game').classList.contains('room1') && document.querySelector('#progBadge').parentNode.id === 'stage'"), '第 2 關版面受到影響'
    page.wait_for_timeout(1700)
    shot('5-level2')
    assert score == (20 if diff == 'normal' else 19), score
    return px


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chrome')
    ap.add_argument('--shots', type=Path)
    ap.add_argument('--only', help='390x899、easy、hard、keys 或 art')
    a = ap.parse_args()
    if a.shots:
        a.shots.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}/'
    url = base + 'magic-castle/index.html'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=a.chrome)

        def new(size, **kw):
            ctx = browser.new_context(viewport={'width': size[0], 'height': size[1]}, has_touch=size in TOUCH, **kw)
            page = ctx.new_page()
            page.errors = []
            page.on('pageerror', lambda e: page.errors.append(str(e)))
            page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            page.on('response', lambda r: page.errors.append(r.url) if r.status >= 400 and ('/bedroom/' in r.url or '/items/' in r.url) else None)
            return page

        for size in SIZES + EXTRA:
            if a.only and a.only != f'{size[0]}x{size[1]}':
                continue
            page = new(size)
            start(page, url)
            px = play(page, size, a.shots)
            assert not page.errors, page.errors
            print('PASS', f'{size[0]}x{size[1]}', px, flush=True)
            page.context.close()

        for diff in ('easy', 'hard'):
            if not a.only or a.only == diff:
                for size in ((1366, 768), (390, 899)):
                    page = new(size)
                    start(page, url, diff)
                    play(page, size, a.shots, diff)
                    assert not page.errors, page.errors
                    page.context.close()
                    print('PASS', diff, f'{size[0]}x{size[1]}', flush=True)

        if not a.only or a.only == 'keys':     # 五關共用金鑰匙:背包、飛入動畫、查看卡片、過關卡片
            page = new((1366, 768))
            start(page, url)
            seen = lambda sel: page.evaluate("s => { const n = document.querySelector(s + ' image'); const b = n && n.getBoundingClientRect(); return !!n && b.width > 10 && n.getAttribute('href').includes('/items/'); }", sel)
            for n in range(1, 6):
                page.evaluate("n => { S.inv = []; S.unlocked = 5; renderLevel(n); giveItem('gkey', document.querySelector('#scene .hot')); }", n)
                assert seen('#fx .fly'), f'第 {n} 關拾取動畫'
                assert seen('#bagslots .slotb'), f'第 {n} 關背包'
                page.click('#bagslots button:nth-child(1)')
                page.click('#bLook')
                assert seen('.lookbig'), f'第 {n} 關查看卡片'
                page.evaluate('closeModal(true); awardKey(S.cur)')
                assert seen('.keyimg'), f'第 {n} 關過關卡片'
                assert page.locator('#hudKeys image').count() == 0, '計分列應維持原圖示'
                page.evaluate('closeModal(true)')
            assert not page.errors, page.errors
            page.context.close()
            print('PASS keys', flush=True)

        if not a.only or a.only == 'art':
            page = new((1366, 768), reduced_motion='reduce')   # 減少動態效果
            start(page, url)
            assert page.evaluate("getComputedStyle(document.querySelector('.r1mote')).display") == 'none'
            assert page.evaluate("document.getAnimations().filter(x => x.effect.getTiming().iterations === Infinity && x.effect.target?.closest?.('.r1')).length") == 0
            page.context.close()
            print('PASS reduced motion', flush=True)

            # 正式插畫:每張都載入成功,且原型圖已隱藏
            page = new((1366, 768))
            start(page, url)
            names = page.evaluate("Object.values(ROOM1).flatMap(o => [o.img, o.frame, o.lock]).filter(Boolean)")
            assert len(names) == 17, names
            loaded = page.evaluate("[...document.querySelectorAll('#scene .r1img')].map(n => [n.dataset.src, n.parentNode.classList.contains('ok') && getComputedStyle(n).display !== 'none' && getComputedStyle(n.parentNode.querySelector('.r1proto')).display === 'none'])")
            assert {n for n, ok in loaded if ok} == set(names) and all(ok for _, ok in loaded), loaded
            # 點擊回饋的光圈要落在被點的物件上
            for i in ['d_window', 'd_teddy', 't1', 'door']:
                ok = page.evaluate("""id => { const h = document.querySelector(`#scene [data-spot="${id}"] .r1hit`), b = h.getBoundingClientRect();
                  h.dispatchEvent(new MouseEvent('click', { bubbles: true })); const r = document.querySelector('.r1ripple');
                  const x = +r.getAttribute('cx'), y = +r.getAttribute('cy'), a = ROOM1[id].hit; r.remove(); closeModal(true);
                  return x > a[0] && x < a[0] + a[2] && y > a[1] && y < a[1] + a[3]; }""", i)
                assert ok, f'{i} 光圈位置錯誤'
            page.context.close()
            print('PASS art loaded', len(names), flush=True)

            # 插畫全部載入失敗:退回原型,仍可點擊
            page = new((1366, 768))
            page.route('**/bedroom/*', lambda r: r.abort())
            page.route('**/items/*', lambda r: r.abort())
            start(page, url)
            assert page.evaluate("!document.querySelector('.r1slot.ok') && getComputedStyle(document.querySelector('.r1bg .r1proto')).display !== 'none'")
            for i in TASKS + DECOYS:
                assert not page.evaluate(PROBE, i)['miss'], i
            page.context.close()
            print('PASS fallback', flush=True)
        browser.close()
    server.shutdown()


if __name__ == '__main__':
    main()
