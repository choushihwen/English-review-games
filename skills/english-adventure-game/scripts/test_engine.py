"""共用密室引擎的離線測試:資料檢查能擋下走不完、點不到、洩漏答案的房間。"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
import build_room as R

EXAMPLES = R.SKILL / 'assets/examples'
ROOMS = ('moonlight-room', 'layout-room')


def load(name='moonlight-room'):
    return [json.loads((EXAMPLES / name / f).read_text(encoding='utf8')) for f in ('game.json', 'bank.json')]


def spot(game, i):
    return next(o for o in game['scene'] if o.get('id') == i)


class Engine(unittest.TestCase):
    def bad(self, text, change):
        game, bank = load()
        change(game, bank)
        with self.assertRaisesRegex(R.Bad, text):
            R.check(game, bank)

    def test_examples(self):
        for name in ROOMS:
            _, steps = R.check(*load(name))
            self.assertEqual(steps[-1], ['exit', 'door'])

    def test_published_rooms(self):
        """根目錄的正式密室:資料可通關,而且 index.html 是用目前的資料、引擎與素材建置的。"""
        rooms = [p.parent for p in R.ROOT.glob('*/game.json')]
        self.assertTrue(rooms)
        for room in rooms:
            with self.subTest(room.name):
                game, bank = [json.loads((room / f).read_text(encoding='utf8')) for f in ('game.json', 'bank.json')]
                R.check(game, bank)
                self.assertEqual(game['id'], room.name)
                self.assertTrue((room / 'index.html').read_text(encoding='utf8') == R.page(game, bank),
                                f'{room.name}/index.html 不是最新的,請刪除後用 build_room.py 重新建置')

    def test_puzzle(self):
        self.bad('沒有線索', lambda g, b: spot(g, 'drawer')['lock'].update(clue='rug'))
        self.bad('對不上', lambda g, b: spot(g, 'wallClock').update(hour=9))
        self.bad('直接寫出密碼', lambda g, b: spot(g, 'drawer')['lock']['hint'].update(en='Turn it to 8.'))
        self.bad('全是 0', lambda g, b: spot(g, 'drawer')['lock'].update(code='0'))
        self.bad('拿不到', lambda g, b: g['scene'].remove(spot(g, 'rugKey')))
        self.bad('兩個來源', lambda g, b: spot(g, 'lunchBox').update(gives='keyHead'))
        self.bad('沒有用途', lambda g, b: spot(g, 'lunchBox').pop('lock'))
        self.bad('不存在的道具', lambda g, b: spot(g, 'lunchBox')['lock'].update(item='ruby'))

        def circle(g, b):       # 銀鑰匙鎖在需要銀鑰匙的盒子裡
            spot(g, 'drawer')['gives'], spot(g, 'lunchBox')['gives'] = 'keyShaft', 'silverKey'
        self.bad('走不完', circle)

    def test_layout(self):
        self.bad('重疊', lambda g, b: spot(g, 'books').update(hit=[1100, 215, 180, 172]))
        self.bad('44 px', lambda g, b: spot(g, 'slippers').update(hit=[285, 762, 180, 120]))
        self.bad('超出', lambda g, b: spot(g, 'door').update(hit=[1420, 232, 206, 440]))
        self.bad('圖案中心', lambda g, b: spot(g, 'towel').update(box=[600, 198, 151, 190]))
        self.bad('不認得的欄位', lambda g, b: spot(g, 'rug').update(colour='red'))
        self.bad('出口', lambda g, b: g['scene'].remove(spot(g, 'door')))

    def test_bank(self):
        self.bad('數量要相同', lambda g, b: b['tasks'].pop())
        self.bad('4 個不同的選項', lambda g, b: b['tasks'][4]['options'].__setitem__(1, 'Does'))
        self.bad('已經出現答案', lambda g, b: b['tasks'][1].update(prompt='I eat lunch for ____.'))
        self.bad('沒有圖片', lambda g, b: b['words']['go to bed'].pop('picture'))
        self.bad('同一張圖', lambda g, b: b['words']['go to bed'].update(picture='activity-get-up'))
        self.bad('重複', lambda g, b: b['tasks'].__setitem__(0, copy.deepcopy(b['tasks'][1])))
        self.bad('網址或電子郵件', lambda g, b: b['tasks'][1].update(zh='請看 https://example.com'))
        self.bad('短文裡的句子', lambda g, b: b['tasks'][5].update(ref=4))

    def test_page(self):
        game, bank = load()
        game['story'][0]['en'] = '</script><b>x</b>'
        html = R.page(R.without_art(game), bank)
        self.assertNotIn('</script><b>x', html)
        for mark in ('__ROOM__', '__START__', '__HOMEBAR__', 'escapeMagicCastle', 'script.google.com', 'http://localhost'):
            self.assertNotIn(mark, html)
        game['background'] = 'no-such-art'
        with self.assertRaisesRegex(R.Bad, '素材庫沒有'):
            R.page(game, bank)

    def test_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'room.html'
            go = lambda: subprocess.run([sys.executable, R.SKILL / 'scripts/build_room.py', EXAMPLES / 'layout-room', '--out', out], capture_output=True, text=True, encoding='utf8')
            self.assertEqual(go().returncode, 0)
            first = out.read_bytes()
            again = go()
            self.assertEqual((again.returncode, out.read_bytes()), (2, first))      # 不覆蓋
            self.assertIn('已存在', again.stderr)


if __name__ == '__main__':
    unittest.main()
