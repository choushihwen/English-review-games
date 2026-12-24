"""Run the bundled quiz UI against its own bank using Chromium."""
import argparse,json,re,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser()
ap.add_argument('html',type=Path)
ap.add_argument('--chrome')
args=ap.parse_args()
GENERIC='題目情境圖，請參考中文提示'
SVG="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='600' height='400'%3E%3Crect width='600' height='400' fill='%23fc6'/%3E%3C/svg%3E"
def tall(p,selector):
    """Visible controls must be at least 44 CSS px high."""
    short=p.eval_on_selector_all(selector,'es=>es.filter(e=>e.offsetWidth&&e.offsetHeight<44).map(e=>(e.id||e.className||e.tagName)+" "+e.offsetHeight)')
    assert not short,f'觸控目標高度不足 44px：{short}'
def picture_cases(html,folder):
    """Copy the page with a temporary bank; the bank on disk is never changed."""
    base=dict(hint='看圖想一想。',options=['alpha','beta'],answer='alpha')
    # 名稱、選配欄位、是否顯示圖片、預期替代文字
    cases=[('ok',dict(image=SVG,imageAlt='橘色的方塊'),True,'橘色的方塊'),
           ('no alt',dict(image=SVG),True,GENERIC),
           ('alt leaks answer',dict(image=SVG,imageAlt='這是 Alpha'),True,GENERIC),
           ('no image',{},False,None),
           ('broken image',dict(image='missing-picture.png',imageAlt='缺圖'),False,None),
           ('external image',dict(image='https://example.invalid/a.png'),False,None)]
    bank=dict(lead='Test',title='Pictures',zh='圖片測試',questions=[dict(base,prompt=f'{n} ____',**extra) for n,extra,_,_ in cases])
    text=json.dumps(bank,ensure_ascii=False).replace('<',r'\u003c')
    page,count=re.subn(r'(<script type="application/json" id="bank">).*?(</script>)',lambda m:m[1]+text+m[2],html.read_text(encoding='utf8'),count=1,flags=re.S)
    assert count==1,'找不到題庫區塊'
    out=Path(folder)/'pictures.html'
    out.write_text(page,encoding='utf8')
    return out,cases
def test_pictures(b,html,cases,w,h):
    for mode in ['easy','normal','hard']:
        p=b.new_page(viewport=dict(width=w,height=h),reduced_motion='reduce')
        p.set_default_timeout(5000)
        errors=[];requests=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:requests.append(r.url))
        p.goto(html.resolve().as_uri())
        p.click('.dopt[data-d='+mode+']');p.click('#btnStart')
        for name,_,shown,alt in cases:
            where=f'{w}x{h} {mode} {name}'
            assert p.inner_text('#question')==f'{name} ____',where
            if mode=='easy' and shown:
                p.wait_for_function('()=>{const i=document.querySelector("#pic img");return i&&i.complete&&i.naturalWidth>0}')
                assert p.get_attribute('#pic img','alt')==alt,where
                assert p.evaluate('()=>{const r=document.querySelector("#pic").getBoundingClientRect();return r.height>=140&&r.left>=0&&r.right<=innerWidth}'),where
            else:
                p.wait_for_selector('#pic',state='hidden')
                assert not p.locator('#pic img').count(),where
            assert p.inner_text('#help')==('看圖想一想。' if mode=='easy' else ''),where
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),where
            for x in ['beta','alpha']:
                if mode=='hard':p.fill('#choices input',x);p.click('#choices button')
                else:p.locator('#choices').get_by_text(x,exact=True).click()
                if x=='beta':
                    assert 'Try again' in p.inner_text('#msg'),where
                    assert p.evaluate('()=>{const r=document.querySelector("#msg").getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+1}'),where+' 看不到答錯回饋'
            p.click('#choices button')
        assert p.is_hidden('#pic') and not errors,errors
        assert not any('example.invalid' in u for u in requests),'不應連線到外部圖片'
        assert any('missing-picture' in u for u in requests)==(mode=='easy'),'只有 Easy 應載入圖片'
        p.close()
with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
    b=pw.chromium.launch(executable_path=args.chrome)
    pictures,cases=picture_cases(args.html,tmp)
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
        p.evaluate('document.querySelector("#contRow").hidden=false')
        tall(p,'#start input:not([type=radio]),#start .dopt,#start button,#btnHome2')
        p.evaluate('document.querySelector("#contRow").hidden=true')
        p.click('.dopt[data-d='+mode+']')
        p.click('#btnStart')
        for i,q in enumerate(qs):
            assert p.inner_text('#question')==q['prompt']
            assert bool(p.inner_text('#help'))==(mode=='easy')
            tall(p,'#quiz button,#quiz input')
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
        p.close();test_pictures(b,pictures,cases,w,h)
        print('PASS',w,mode,'+ pictures',flush=True)
    b.close()
