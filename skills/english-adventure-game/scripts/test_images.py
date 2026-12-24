"""Offline image builder regression tests."""
import base64
import json
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
from build import check, embed_images

class Pictures(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.bank = json.loads((Path(__file__).resolve().parents[1]/'assets/sample.json').read_text(encoding='utf8'))
        self.q = self.bank['questions'][0]
        self.q.update(image='morning.png',imageAlt='太陽升起')
        self.pic = self.folder/'morning.png'
        Image.new('RGB',(64,48),'orange').save(self.pic)

    def validate(self):
        check(self.bank)
        embed_images(self.bank,self.folder)

    def test_formats(self):
        for ext in ('png','jpg','jpeg','webp'):
            with self.subTest(ext=ext):
                self.q['image']='圖.'+ext
                Image.new('RGB',(64,48),'blue').save(self.folder/self.q['image'])
                self.validate()
                encoded=self.q['image'].split(',',1)[1]
                with Image.open(BytesIO(base64.b64decode(encoded))) as im:
                    self.assertEqual(im.size,(64,48))

    def test_bad_fields(self):
        for k,v in [('imageAlt','get up'),('imageAlt','小朋友 GET UP！'),('imageAlt',''),
                    ('image','../morning.png'),('image','https://example.org/morning.png'),
                    ('image','missing.png'),('image','a.svg'),('unknown','extra')]:
            with self.subTest(k=k,v=v):
                old=self.q.copy()
                self.q[k]=v
                self.assertRaises(ValueError,self.validate)
                self.q.clear()
                self.q.update(old)

    def test_require_pair(self):
        for field in ('image','imageAlt'):
            val=self.q.pop(field)
            self.assertRaises(ValueError,self.validate)
            self.q[field]=val

    def test_bad_file(self):
        for raw in (b'not an image',bytes(2*1024**2+1)):
            self.pic.write_bytes(raw)
            self.assertRaises(ValueError,self.validate)

    def test_portable(self):
        source=self.folder/'bank.json'
        source.write_text(json.dumps(self.bank),encoding='utf8')
        out=self.folder/'game.html'
        subprocess.run([sys.executable,Path(__file__).with_name('build.py'),source,'--out',out],check=True)
        self.pic.unlink()
        html=out.read_text(encoding='utf8')
        self.assertIn('data:image/png;base64,',html)
        self.assertNotIn('morning.png',html)

if __name__=='__main__':
    unittest.main()
