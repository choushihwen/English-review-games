"""Exercise the shared template and the real local homepage. No live services."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT/'skills/english-adventure-game'
chrome = os.environ.get('CHROMIUM_PATH')
with tempfile.TemporaryDirectory() as temp:
    site = Path(temp)
    for name in ('index.html','games.json'):
        shutil.copy(ROOT/name, site/name)
    shutil.copytree(ROOT/'assets',site/'assets')
    trial = site/'trial'
    trial.mkdir()
    sample = SKILL/'assets/sample.json'
    bank = json.loads(sample.read_text(encoding='utf8'))
    bank.update(lead='Here We Go 7 Unit 2',
                title='Escape from the Rainy Weather Mountain School at Midnight',
                zh='逃離下雨天的山中學校大冒險')
    long = site/'long.json'
    long.write_text(json.dumps(bank),encoding='utf8')
    for source, name in [(sample,'sample'),(long,'index')]:
        out = trial/(name+'.html')
        print('Testing',source.name,flush=True)
        subprocess.run([sys.executable,SKILL/'scripts/build.py',source,'--out',out],check=True)
        subprocess.run([sys.executable,SKILL/'scripts/test_game.py',out]+
                       (['--chrome',chrome] if chrome else []),check=True)
    if (SKILL/'scripts/test_images.py').exists():
        from PIL import Image
        image = site/'card.png'
        Image.new('RGB',(160,120),'orange').save(image)
        bank['questions'][0].update(image=image.name,imageAlt='橘色的方塊')
        source = site/'picture.json'
        source.write_text(json.dumps(bank), encoding='utf8')
        subprocess.run([sys.executable,SKILL/'scripts/build.py',source,'--out',trial/'picture.html'],check=True)
        image.unlink()
    with ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=temp)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=chrome)
            page = browser.new_page(viewport={'width':390,'height':899})
            page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
            if (trial/'picture.html').exists():
                page.goto(url+'trial/picture.html')
                page.click('.dopt[data-d=easy]')
                page.click('#btnStart')
                page.wait_for_function('document.querySelector("#pic img")?.naturalWidth === 160')
                assert page.get_attribute('#pic img','alt')=='橘色的方塊'
                print('PASS embedded Easy picture after removing original')
            page.goto(url+'trial/')
            page.click('#btnStart')
            assert not page.is_visible('#btnHome2')
            page.click('#back')
            page.click('#btnHome2')
            page.wait_for_url(url+'index.html')
            assert 'English Adventure Island' in page.title()
            print('PASS Back and Home')
            browser.close()
        server.shutdown()
