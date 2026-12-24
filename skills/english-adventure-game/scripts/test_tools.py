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
        for old, new, name in [("en: 'get up',", "en: 'wake up',", 'DATA'), ("const SCORE_URL = ''", "const SCORE_URL = 'x'", 'SCORE_URL'),
                               ('escapeMagicCastle_v1', 'other_v1', 'SAVE'), ('POINTS_PER_ITEM = 4', 'POINTS_PER_ITEM = 5', 'POINTS')]:
            with self.subTest(name):
                self.assertIn(old, text)
                game.write_text(text.replace(old, new, 1), encoding='utf8')
                code, out = guard()
                self.assertEqual(code, 1)
                self.assertIn(name, out)
                self.assertEqual(guard('--allow', name)[0], 0)


if __name__ == '__main__':
    unittest.main()
