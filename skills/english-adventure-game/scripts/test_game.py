"""Run the bundled quiz UI against its own bank using Chromium."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser()
ap.add_argument('html',type=Path)
ap.add_argument('--chrome')
args=ap.parse_args()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=args.chrome)
    for w,h,mode in [(1920,1080,'easy'),(1366,768,'normal'),(1180,820,'hard'),(820,1495,'normal'),(390,899,'hard')]:
        p=b.new_page(viewport=dict(width=w,height=h),reduced_motion='reduce')
        p.set_default_timeout(5000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(args.html.resolve().as_uri())
        qs=json.loads(p.locator('#bank').text_content())['questions']
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth && document.querySelector("#castleImg").naturalWidth>0')
        cut=p.evaluate('''()=>{const s=document.querySelector('#start').getBoundingClientRect();
          return ['.title','.t2','.titlezh','#btnStart','#btnHome2'].filter(q=>{const e=document.querySelector(q);if(!e)return true;const r=e.getBoundingClientRect();
            return !r.width||q[0]==='.'&&e.scrollWidth>e.clientWidth+1||r.left<s.left-1||r.right>s.right+1||r.top<s.top-1||r.bottom>s.bottom+1})}''')
        assert not cut,f'{w}x{h} 文字或按鈕被切掉：{cut}'
        hit=p.evaluate('''()=>{const a=document.querySelector('#btnHome2').getBoundingClientRect(),b=document.querySelector('.title').getBoundingClientRect();
          return a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top}''')
        assert not hit,f'{w}x{h} 回首頁按鈕蓋住標題'
        assert p.get_attribute('#btnHome2','href')=='../index.html'
        p.click('.dopt[data-d='+mode+']')
        p.click('#btnStart')
        for i,q in enumerate(qs):
            assert p.inner_text('#question')==q['prompt']
            assert bool(p.inner_text('#help'))==(mode=='easy')
            def answer(x):
                if mode=='hard':
                    p.fill('#choices input',x);p.click('#choices button')
                else:p.locator('#choices').get_by_text(x,exact=True).click()
            if not i:
                answer(next(x for x in q['options'] if x!=q['answer']))
                assert 'Try again' in p.inner_text('#msg')
            answer(q['answer'])
            assert 'Correct' in p.inner_text('#msg')
            p.click('#choices button')
        assert p.inner_text('#question')==f'首次答對 {len(qs)-1} / {len(qs)}'
        p.click('#choices button');p.click('#back')
        assert p.is_visible('#start') and not errors,errors
        print('PASS',w,mode,flush=True);p.close()
    b.close()
