"""Validate a game bank and optionally build a portable HTML game."""
import argparse,base64,json,re
from pathlib import Path

def norm(s):
    return ' '.join(s.casefold().split())

def picture(q, i):
    import unicodedata
    name, alt = q.get('image'), q.get('imageAlt')
    if not isinstance(name, str) or not re.fullmatch(r'[^/\\:\x00-\x1f?#]+\.(?:png|jpe?g|webp)', name, re.I) or name.startswith('.'):
        raise ValueError(f'第 {i} 題 image 限題庫同目錄的 PNG、JPG 或 WebP 檔名')
    if not isinstance(alt,str) or not re.search(r'[\u3400-\u9fff]',alt):
        raise ValueError(f'第 {i} 題需要中文 imageAlt')
    def tokens(s):
        return ' ' + ' '.join(re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKC',s).casefold())) + ' '
    answer=tokens(q['answer'])
    if answer.strip() and answer in tokens(alt):
        raise ValueError(f'第 {i} 題 imageAlt 含英文答案')


def embed_images(bank, folder):
    from io import BytesIO
    total=0
    for i,q in enumerate(bank['questions'],1):
        if 'image' not in q:
            continue
        path=folder/q['image']
        if path.is_symlink() or not path.is_file() or path.resolve().parent!=folder.resolve():
            raise ValueError(f'第 {i} 題找不到同目錄圖片，不能使用連結')
        size=path.stat().st_size
        if size>2*1024**2:
            raise ValueError(f'第 {i} 題圖片超過 2 MiB')
        total+=size
        if total>10*1024**2:
            raise ValueError('題庫圖片合計超過 10 MiB')
        try:
            from PIL import Image
        except ImportError:
            raise ValueError('含圖題庫需要安裝 Pillow，請執行 python -m pip install Pillow')
        raw=path.read_bytes()
        fmt=path.suffix[1:].lower().replace('jpg','jpeg')
        try:
            with Image.open(BytesIO(raw),formats=[fmt.upper()]) as im:
                if im.width*im.height>16000000 or getattr(im,'is_animated',False):
                    raise ValueError('限 1600 萬像素以下靜態圖片')
                im.load()
                # Re-encode to avoid carrying camera metadata into student files.
                clean=im.convert('RGB' if fmt=='jpeg' else 'RGBA')
                clean.info.clear()
                output=BytesIO()
                clean.save(output,format=fmt.upper(),quality=90)
                data=output.getvalue()
        except (OSError,ValueError,Image.DecompressionBombError) as exc:
            raise ValueError(f'第 {i} 題圖片損壞、格式不符或尺寸不適用') from exc
        total+=max(0,len(data)-size)
        if len(data)>2*1024**2 or total>10*1024**2:
            raise ValueError(f'第 {i} 題轉檔後超過圖片容量限制')
        q['image']='data:image/'+fmt+';base64,'+base64.b64encode(data).decode()


def check(obj):
    if not isinstance(obj,dict) or set(obj)!={'title','lead','zh','questions'}:
        raise ValueError('需要 title、lead、zh、questions 四個欄位')
    valid=lambda x:isinstance(x,str) and x.strip() and not re.search(r'https?://|[\w.+-]+@[\w.-]+',x)
    if not all(valid(obj[k]) for k in ['title','lead','zh']):
        raise ValueError('標題不可空白或含網址、電子郵件')
    qs=obj['questions']
    if not isinstance(qs,list) or not qs:raise ValueError('題庫不可空白')
    seen=set()
    for i,q in enumerate(qs,1):
        if not isinstance(q,dict) or set(q)-{'image','imageAlt'}!={'prompt','hint','answer','options'} or not all(valid(q[k]) for k in ['prompt','hint','answer']):
            raise ValueError(f'第 {i} 題欄位或文字有誤')
        if 'image' in q or 'imageAlt' in q:picture(q,i)
        a=q['options']
        if not isinstance(a,list) or not 2<=len(a)<=5 or not all(map(valid,a)) or len(set(map(norm,a)))!=len(a) or q['answer'] not in a:
            raise ValueError(f'第 {i} 題須有 2–5 個不同選項及一個完全相符的答案')
        key=norm(q['prompt'])
        if key in seen:raise ValueError(f'第 {i} 題題幹重複')
        seen.add(key)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('bank',type=Path)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    try:
        d=json.loads(a.bank.read_text(encoding='utf-8-sig'));check(d)
        embed_images(d,a.bank.parent)
        print('PASS',len(d['questions']))
        if a.out:
            if a.out.suffix.lower()!='.html':raise ValueError('輸出限 .html')
            root=Path(__file__).resolve().parents[1]/'assets'
            h=(root/'template.html').read_text(encoding='utf8')
            img='data:image/webp;base64,'+base64.b64encode((root/'magic-castle-night.webp').read_bytes()).decode()
            h=h.replace('magic-castle-night.webp',img).replace('__BANK__',json.dumps(d,ensure_ascii=False).replace('<',r'\u003c'))
            with a.out.open('x',encoding='utf8') as f:f.write(h)
    except (OSError,ValueError) as e:p.error(str(e))
