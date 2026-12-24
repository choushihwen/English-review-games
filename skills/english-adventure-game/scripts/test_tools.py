"""素材索引、圖片轉檔與內容保護工具的離線測試。"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def run(script, *args):
    p = subprocess.run([sys.executable, HERE / script, *map(str, args)], capture_output=True, text=True, encoding='utf8')
    return p.returncode, p.stdout + p.stderr


class Tools(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_asset_index(self):
        lib = self.dir / 'assets/library'
        lib.mkdir(parents=True)
        Image.new('RGBA', (40, 30), 'gold').save(lib / 'a.webp')
        entry = dict(id='a', title='測試', kind='prop', tags=['x'], source='自製', files=[dict(path='assets/library/a.webp', role='web')])
        (lib / 'index.json').write_text(json.dumps(dict(kinds=dict(prop='物件'), assets=[entry])), encoding='utf8')
        (self.dir / 'game.html').write_text('<img src="assets/library/a.webp">', encoding='utf8')
        check = lambda *a: run('asset_index.py', '--root', self.dir, *a)
        self.assertEqual(check()[0], 1)
        self.assertEqual(check('--write')[0], 0)
        saved = json.loads((lib / 'index.json').read_text(encoding='utf8'))['assets'][0]['files'][0]
        self.assertEqual((saved['size'], saved['used_by']), ([40, 30], ['game.html']))
        shutil.copy(lib / 'a.webp', lib / 'b.webp')
        self.assertIn('b.webp 尚未登記', check()[1])
        (lib / 'b.webp').unlink()
        Image.new('RGBA', (41, 30), 'red').save(lib / 'a.webp')
        self.assertIn('與索引不符', check()[1])
        (lib / 'a.webp').unlink()
        self.assertIn('找不到檔案', check()[1])

    def test_prepare_art(self):
        src = self.dir / 'src'
        src.mkdir()
        im = Image.new('RGBA', (1200, 1200))
        im.paste('gold', (100, 300, 1100, 800))
        im.save(src / 'box.png')
        code, text = run('prepare_art.py', src, '--out', self.dir / 'out')
        self.assertEqual(code, 0, text)
        with Image.open(self.dir / 'out/box.webp') as done:
            self.assertEqual(done.width, 512)
            self.assertAlmostEqual(done.width / done.height, 1008 / 508, delta=.01)
        self.assertEqual(run('prepare_art.py', src, '--out', self.dir / 'out')[0], 2)   # 不覆蓋
        Image.new('RGB', (300, 300), 'white').save(src / 'box.png')
        code, text = run('prepare_art.py', src, '--out', self.dir / 'out2')
        self.assertEqual(code, 1)
        self.assertIn('去背', text)

    def test_guard(self):
        game = self.dir / 'magic-castle/index.html'
        game.parent.mkdir()
        shutil.copy(ROOT / 'magic-castle/index.html', game)
        shutil.copy(ROOT / 'games.json', self.dir / 'games.json')
        (self.dir / 'old').mkdir()
        (self.dir / 'old/bank.json').write_text('{"a": 1}', encoding='utf8')
        git = lambda *a: subprocess.run(['git', '-C', self.dir, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                                         '-c', 'commit.gpgsign=false', *a], check=True, capture_output=True)
        git('init', '-q')
        git('add', '-A')
        git('commit', '-qm', 'base')
        guard = lambda *a: run('guard.py', '--root', self.dir, '--base', 'HEAD', *a)
        self.assertEqual(guard()[0], 0)
        text = game.read_text(encoding='utf8')
        game.write_text(text.replace('</title>', ' </title>', 1), encoding='utf8')
        self.assertEqual(guard()[0], 0)
        registry = self.dir / 'games.json'
        site = json.loads(registry.read_text(encoding='utf8'))
        for status, want in [('coming', 0), ('ready', 1)]:                        # 登記草稿可以,直接上架要擋下
            registry.write_text(json.dumps(site | {'games': site['games'] + [dict(id='new', status=status)]}), encoding='utf8')
            self.assertEqual(guard()[0], want)
        registry.write_text(json.dumps(site), encoding='utf8')
        (self.dir / 'old/bank.json').write_text('{"a": 2}', encoding='utf8')
        self.assertIn('BANKS', guard()[1])
        (self.dir / 'old/bank.json').write_text('{"a": 1}', encoding='utf8')
        for old, new, name in [("en: 'get up',", "en: 'wake up',", 'DATA'), ("const SCORE_URL = ''", "const SCORE_URL = 'x'", 'SCORE_URL'),
                               ('String(o.id) === String(answer)', 'true', 'TASKS'), ('if (has && T) {', 'if (has) {', 'FLOW'),
                               ('escapeMagicCastle_v1', 'other_v1', 'SAVE'), ('POINTS_PER_ITEM = 4', 'POINTS_PER_ITEM = 5', 'POINTS')]:
            with self.subTest(name):
                self.assertIn(old, text)
                game.write_text(text.replace(old, new, 1), encoding='utf8')
                code, out = guard()
                self.assertEqual(code, 1)
                self.assertIn(name, out)
                self.assertEqual(guard('--allow', name)[0], 0)

    def site(self):
        """建立含首頁清單與素材庫的暫存專案。"""
        shutil.copy(ROOT / 'games.json', self.dir / 'games.json')
        shutil.copytree(ROOT / 'assets/library', self.dir / 'assets/library')
        for name in ('lesson.sample.json', 'sample.json'):
            shutil.copy(HERE.parent / 'assets' / name, self.dir / name)

    def new(self, *a, game='daily'):
        return run('new_game.py', self.dir / 'lesson.sample.json', self.dir / 'sample.json', '--id', game, '--root', self.dir, *a)

    def test_new_game(self):
        self.site()
        games = (self.dir / 'games.json').read_bytes()
        code, text = self.new()
        self.assertEqual(code, 0, text)
        self.assertIn('"status": "coming"', text)
        self.assertEqual((self.dir / 'games.json').read_bytes(), games)          # 不自動登記
        self.assertEqual(sorted(p.name for p in (self.dir / 'daily').iterdir()),
                         ['bank.json', 'get-up.webp', 'go-to-bed.webp', 'have-lunch.webp', 'index.html', 'lesson.json'])
        bank = json.loads((self.dir / 'daily/bank.json').read_text(encoding='utf8'))
        self.assertEqual([q['image'] for q in bank['questions']], ['get-up.webp', 'have-lunch.webp', 'go-to-bed.webp'])
        source = json.loads((self.dir / 'sample.json').read_text(encoding='utf8'))
        self.assertEqual([{k: v for k, v in q.items() if not k.startswith('image')} for q in bank['questions']], source['questions'])
        page = (self.dir / 'daily/index.html').read_bytes()
        code, text = self.new()                                                   # 同名必須停止
        self.assertEqual(code, 2)
        self.assertIn('已經存在', text)
        self.assertEqual((self.dir / 'daily/index.html').read_bytes(), page)
        self.assertEqual(self.new('--no-pictures', game='plain')[0], 0)
        self.assertFalse(list((self.dir / 'plain').glob('*.webp')))

    def test_new_game_refuses(self):
        self.site()
        before = sorted(p.name for p in self.dir.iterdir())
        for game in ('magic-castle', 'assets', '../x', 'Daily', '-x'):
            with self.subTest(game):
                self.assertEqual(self.new(f'--id={game}')[0], 2)
        for name, key, value, message in [('lesson.sample.json', 'question_count', 9, '預定題數'), ('lesson.sample.json', 'unit', 'Unit 9', '沒有'),
                                          ('lesson.sample.json', 'book', 'Here We Go 3', 'Here We Go 7'), ('sample.json', 'title', '', '標題')]:
            with self.subTest(message):
                file = self.dir / name
                old = file.read_text(encoding='utf8')
                file.write_text(json.dumps(json.loads(old) | {key: value}), encoding='utf8')
                code, text = self.new()
                self.assertEqual(code, 2)
                self.assertIn(message, text)
                file.write_text(old, encoding='utf8')
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), before)      # 失敗不留下半成品

    def test_new_game_reports(self):
        self.site()
        file = self.dir / 'sample.json'
        bank = json.loads(file.read_text(encoding='utf8'))
        bank['questions'][0].update(prompt='We ____ books.', answer='read', options=['read', 'eat'], hint='我們 read 書。')
        file.write_text(json.dumps(bank), encoding='utf8')
        code, text = self.new()
        self.assertEqual(code, 0, text)
        self.assertIn('第 1 題提示含完整答案', text)
        self.assertIn('第 1 題沒有合適的圖卡', text)

    def test_run_scopes(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('run_checks', ROOT / '.github/checks/run.py')
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        a = 'skills/english-adventure-game/'
        for paths, want in [(['HANDOFF.md', 'docs/plans/a.md'], {'docs'}), (['magic-castle/index.html'], {'room', 'castle'}),
                            (['magic-castle/assets/images/bedroom/rug.webp'], {'room'}), (['games.json'], {'template'}),
                            ([a + 'engine/core.js', a + 'assets/examples/moonlight-room/bank.json', a + 'scripts/test_room.py'], {'engine'}),
                            (['timekeeper-room/bank.json', 'timekeeper-room/index.html'], {'engine'}),
                            ([a + 'assets/template.html'], {'template', 'games', 'engine'}), ([a + 'scripts/new_game.py'], {'games'}),
                            ([a + 'scripts/guard.py'], {'docs'}), (['unknown/app.js'], set(m.SCOPES)),
                            (['.github/checks/run.py'], set(m.SCOPES)), ([], {'docs'})]:
            with self.subTest(paths):
                self.assertEqual(m.scopes_of(paths), want)


if __name__ == '__main__':
    unittest.main()
