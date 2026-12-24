"""依房間資料自動通關共用引擎的密室。先建置到暫存資料夾,再用瀏覽器照解謎步驟操作。

python3 test_room.py assets/examples/moonlight-room                 全部
python3 test_room.py assets/examples/moonlight-room --only 390x844  單一部分
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.dont_write_bytecode = True
from build_room import check, page as build, without_art

# 尺寸與難度交錯,涵蓋三種難度、直式與橫式手機、平板、電腦
VIEWS = {'1920x1080': 'hard', '1366x768': 'easy', '1180x820': 'normal', '820x1180': 'hard', '390x844': 'normal', '360x640': 'easy', '844x390': 'hard'}
PARTS = (*VIEWS, 'hints', 'save', 'noart')
RULES = {'easy': (2, 0, 3), 'normal': (1, 1, 4), 'hard': (1, 2, 4)}      # 最低分、提示扣分、選項數;以每題 4 分為基準
SMALL = '''() => [...document.querySelectorAll('button,.dopt,a.tool')].filter(e => e.offsetWidth && !e.classList.contains('tile')
  && (e.offsetHeight < 43.5 || e.offsetWidth < 43.5)).map(e => `${e.id || e.className} ${e.offsetWidth}x${e.offsetHeight}`)'''


class Player:
    def __init__(self, browser, url, size, bank, spots, steps, touch=False):
        w, h = map(int, size.split('x'))
        self.where, self.bank, self.spots, self.steps, self.url = size, bank, spots, steps, url
        self.ctx = browser.new_context(viewport=dict(width=w, height=h), reduced_motion='reduce', has_touch=touch)
        self.p = self.ctx.new_page()
        self.p.set_default_timeout(6000)
        self.errors = []
        self.p.on('pageerror', lambda e: self.errors.append(str(e)))
        self.p.on('console', lambda m: m.type == 'error' and self.errors.append(m.text))
        self.p.on('request', lambda r: r.url.startswith(('file:', 'data:', 'blob:')) or self.errors.append('連外 ' + r.url))
        self.p.goto(url)

    def ok(self, value, text):
        assert value, f'{self.where} {text}'

    def state(self):
        return self.p.evaluate('JSON.parse(localStorage.getItem(SAVE_KEY))')

    def start(self, diff, name='Test'):
        self.diff = diff
        self.p.fill('#inCls', '9-9')
        self.p.fill('#inSeat', '99')
        self.p.fill('#inNick', name)
        self.p.click(f'.dopt[data-d={diff}]')
        self.p.click('#btnStart')
        self.p.click('text=Begin 開始')

    def spot(self, i):
        # 上一張卡片關閉後再點;實際滑鼠點擊會檢查物件沒有被其他東西蓋住
        self.p.wait_for_selector('#overlay:not(.show)', state='attached')
        self.p.click(f'#scene [data-spot="{i}"] .area')

    def close(self):
        self.p.click('.card .xbtn')

    def toast(self, text):
        self.p.wait_for_function('t => { const e = document.querySelector("#toast"); return !e.hidden && e.textContent.includes(t); }', arg=text)

    def look_everywhere(self):
        """開始時檢查版面、點擊區大小、每個可觀察物件與所有上鎖狀態。"""
        p = self.p
        self.ok(p.evaluate('document.documentElement.scrollWidth <= innerWidth'), '畫面左右超出')
        small = p.evaluate('''() => [...document.querySelectorAll('#scene [data-spot]')].filter(g => g.style.display !== 'none').map(g => {
          const r = g.querySelector('.area').getBoundingClientRect(); return [g.dataset.spot, r.width, r.height]; }).filter(r => r[1] < 44 || r[2] < 44)''')
        self.ok(not small, f'點擊區不到 44 px:{small}')
        self.ok(not p.evaluate(SMALL), f'按鈕不到 44 px:{p.evaluate(SMALL)}')
        for i, o in self.spots.items():
            if o['type'] == 'look':
                self.spot(i)
                self.toast(o['say']['en'])
            elif o['type'] == 'exit':
                self.spot(i)
                self.ok('locked' in p.inner_text('.card h2'), '門一開始應鎖住')
                self.close()
            elif o['type'] == 'box' and 'item' in o.get('lock', {}):
                self.spot(i)
                self.toast(o['lock']['say']['en'])
            elif o['type'] == 'box' and 'code' in o.get('lock', {}):
                self.spot(i)
                p.click('text=Unlock 開鎖')
                self.ok('Not the code' in p.inner_text('.fb'), '錯誤密碼應提示再試')
                self.close()
            elif o['type'] == 'pickup' and o.get('under'):
                self.ok(not p.is_visible(f'#scene [data-spot="{i}"]'), f'{i} 應該先藏起來')
        self.ok(self.state()['inv'] == [] and self.state()['flags'] == {}, '只觀察不應改變進度')

    def step(self, s):
        p, kind = self.p, s[0]
        if kind == 'look' and self.spots[s[1]]['type'] != 'look':
            self.spot(s[1])
            p.click('.card .actions .gold')
        elif kind in ('look', 'open'):
            self.spot(s[1])
        elif kind == 'code':
            self.spot(s[1])
            for i, n in enumerate(s[2]):
                for _ in range(int(n)):
                    p.click(f'.dial button[data-i="{i}"][data-s="1"]')
            p.click('text=Unlock 開鎖')
        elif kind == 'take':
            self.spot(s[1])
            p.wait_for_selector(f'#bagslots [data-item="{s[2]}"]')
        elif kind == 'use':
            wrong = next((i for i in self.state()['inv'] if i != s[1]), None)
            if wrong:
                p.click(f'#bagslots [data-item="{wrong}"]')
                self.spot(s[2])
                self.toast('does not work')
                p.keyboard.press('Escape')
            p.click(f'#bagslots [data-item="{s[1]}"]')
            self.spot(s[2])
            p.wait_for_selector(f'#bagslots [data-item="{s[1]}"]', state='detached')
        elif kind == 'combine':
            p.click(f'#bagslots [data-item="{s[1]}"]')
            p.click('#bLook')
            p.click('.card .gold')
            p.click(f'#bagslots [data-item="{s[2]}"]')
            p.wait_for_selector(f'#bagslots [data-item="{s[3]}"]')
        elif kind == 'exit':
            self.spot(s[1])
            p.wait_for_selector('#end:not([hidden])')

    def task(self, spot, wrong=False, hint=False):
        p, q = self.p, self.bank['tasks'][self.state()['place'][spot]]
        self.spot(spot)
        self.ok(not p.evaluate(SMALL), f"{q['type']} 按鈕不到 44 px:{p.evaluate(SMALL)}")
        if hint:
            p.click('.card .actions >> text=Hint 提示')
            self.ok(p.inner_text('.fb').strip(), f"{q['type']} 提示沒有內容")
        if 'options' in q:
            count = p.locator('.opts .opt').count()
            self.ok(count == RULES[self.diff][2], f"{q['type']} 選項數 {count}")
            if q['type'] in ('picture', 'listen'):
                self.ok(p.evaluate('[...document.querySelectorAll(".card img")].every(i => i.complete && i.naturalWidth)'), '題目圖片沒有載入')
            if wrong:
                p.locator('.opts .opt:not(:disabled)').locator(f"visible=true").evaluate_all('(es, a) => es.find(e => e.dataset.id !== a).click()', q['answer'])
                self.ok('Not quite' in p.inner_text('.fb'), '答錯應有回饋')
            p.locator('.opts .opt').evaluate_all('(es, a) => { const b = es.find(e => e.dataset.id === a); b.click(); b.click(); }', q['answer'])   # 連點不可重複計分
        else:
            target = list(q['answer']) if q['type'] == 'spell' else re.findall(r"[A-Za-z0-9'’-]+|[.?!,]", q['answer'])

            def fill(order):
                for t in order[p.locator('.slots .fill').count():]:
                    p.locator('.pool .tile:not(:disabled)').filter(has_text=re.compile(f'^{re.escape(t)}$')).first.click()
            if wrong:
                fixed = p.locator('.slots .fill').count()
                fill(target[:fixed] + target[fixed:][::-1])
                p.click('text=Check 檢查')
                self.ok('Not quite' in p.inner_text('.fb'), '答錯應有回饋')
                p.wait_for_function('n => document.querySelectorAll(".slots .fill").length === n', arg=fixed)
            fill(target)
            p.click('text=Check 檢查')
        self.ok('Correct' in p.inner_text('.fb'), f"{q['type']} 正確答案沒有通過")
        p.wait_for_selector('#overlay:not(.show)', state='attached')

    def tasks(self):
        return [i for i, o in self.spots.items() if o['type'] == 'task']

    def play(self, diff):
        """完整走一遍:第 1 個任務先答錯,第 2 個使用提示,其餘一次答對。"""
        self.start(diff)
        self.look_everywhere()
        floor, cost, _ = RULES[diff]
        n, total = len(self.bank['tasks']), 0
        for k, spot in enumerate(self.tasks()):
            i = self.state()['place'][spot]
            self.task(spot, wrong=k == 0, hint=k == 1)
            base = max(floor, 4 - (k == 0) - cost * (k == 1))
            total += int((100 // n + (i < 100 % n)) * base / 4 + .5)
        self.ok(self.state()['score'] == total == int(self.p.inner_text('#hudScore')), f"分數 {self.state()['score']},應為 {total}")
        self.spot(self.tasks()[0])
        self.toast('Done!')
        for s in self.steps:
            self.step(s)
        self.finish(total, 1)

    def finish(self, total, mistakes):
        s, p = self.state(), self.p
        self.ok(s['finished'] and s['score'] == total and len(s['mistakes']) == mistakes, '結算紀錄不符')
        self.ok(f'{total} / 100' in p.inner_text('#endStats') and p.locator('#endReview li').count() == mistakes, '結算畫面不符')
        self.ok(p.evaluate('document.documentElement.scrollWidth <= innerWidth'), '結算畫面左右超出')
        p.click('#btnCert')
        p.wait_for_function('document.querySelector(".certbox img").naturalWidth === 1400')
        self.close()
        p.click('#btnAgain')
        self.ok(p.is_visible('#start') and not p.is_visible('#contRow'), '重玩應回到開始畫面,不保留舊進度')
        self.start('normal', '')
        self.ok(self.state()['score'] == 0 and p.inner_text('#hudScore') == '0' and self.state()['inv'] == [], '重玩應歸零')

    def end(self):
        assert not self.errors, f'{self.where} {self.errors}'
        self.ctx.close()


def by_hints(g):
    """只照提示操作也要能過關:提示不會指到做完或做不到的地方。"""
    g.start('easy')
    todo = [s for s in g.steps]
    for _ in range(60):
        h = g.p.evaluate('() => { const h = nextStep(); return { id: h.id, bag: h.bag, tip: h.tip }; }')
        g.ok(h['tip']['en'] and h['tip']['zh'], '提示沒有文字')
        g.p.wait_for_selector('#overlay:not(.show)', state='attached')
        g.p.click('#btnHint')
        g.toast(h['tip']['en'])
        if h.get('id') in g.tasks():
            g.task(h['id'])
            continue
        # 找出提示所指、目前還沒做的步驟
        hit = next((s for s in todo if (s[0] == 'combine' and h.get('bag')) or (s[0] == 'use' and h.get('id') == s[2]) or (s[0] not in ('use', 'combine') and s[1] == h.get('id'))), None)
        g.ok(hit, f'提示 {h} 不在解謎步驟中')
        g.step(hit)
        todo.remove(hit)
        if hit[0] == 'exit':
            break
    g.ok(not todo, f'照提示做完後仍剩 {todo}')
    g.finish(100, 0)


def saving(g):
    """續玩、隱私、壞掉的存檔、改版後的存檔。"""
    p = g.p
    g.start('normal', 'Secretname')
    g.task(g.tasks()[0], wrong=True)
    half = len(g.steps) // 2
    for s in g.steps[:half]:
        g.step(s)
    before = g.state()
    raw = p.evaluate('JSON.stringify(localStorage)')
    g.ok(not re.search('Secretname|9-9', raw), '存檔不可包含暱稱或班級')
    p.reload()
    g.ok(p.is_visible('#btnContinue'), '應可繼續上次進度')
    p.click('#btnContinue')
    after = g.state()
    g.ok({k: v for k, v in before.items() if k != 'elapsed'} == {k: v for k, v in after.items() if k != 'elapsed'}, '續玩後進度不同')
    g.ok(p.inner_text('#hudScore') == str(before['score']), '續玩後分數不同')
    p.click('#btnHome')
    p.click('#btnStart')
    p.click('.card >> text=Continue 繼續上次進度')
    for spot in g.tasks()[1:]:
        g.task(spot)
    for s in g.steps[half:-1]:
        g.step(s)
    # 開門動畫途中關掉網頁,回來仍能完成
    g.spot(g.steps[-1][1])
    p.reload()
    if p.is_visible('#btnContinue'):
        p.click('#btnContinue')
        g.step(g.steps[-1])
        g.ok(g.state()['finished'], '重新整理後無法完成')
        p.reload()
    g.ok(not p.is_visible('#btnContinue'), '已完成的進度不應續玩')
    for bad in ('{', '[]', 'null', '{"v":1}', json.dumps({**before, 'sig': 'old'})):
        p.evaluate('t => localStorage.setItem(SAVE_KEY, t)', bad)
        p.reload()
        g.ok(p.is_visible('#btnStart') and not p.is_visible('#btnContinue'), f'不應沿用存檔 {bad[:20]}')
    g.start('hard')
    g.ok(g.state()['score'] == 0, '新遊戲應從 0 分開始')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', type=Path)
    ap.add_argument('--chrome')
    ap.add_argument('--only', nargs='+', choices=PARTS, default=PARTS)
    a = ap.parse_args()
    game, bank = [json.loads((a.folder / n).read_text(encoding='utf-8-sig')) for n in ('game.json', 'bank.json')]
    spots, steps = check(game, bank)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        full, bare = Path(tmp) / 'room.html', Path(tmp) / 'noart.html'
        full.write_text(build(game, bank), encoding='utf8')
        bare.write_text(build(without_art(game), bank), encoding='utf8')
        browser = pw.chromium.launch(executable_path=a.chrome)
        for part in a.only:
            size = part if part in VIEWS else '1366x768' if part == 'save' else '390x844'
            g = Player(browser, (bare if part == 'noart' else full).as_uri(), size, bank, spots, steps, touch=int(size.split('x')[0]) < 1000)
            g.where = part
            if part == 'hints':
                by_hints(g)
            elif part == 'save':
                saving(g)
            else:
                g.play(VIEWS.get(part, 'normal'))
            g.end()
            print('PASS', part, VIEWS.get(part, ''), flush=True)
        browser.close()


if __name__ == '__main__':
    main()
