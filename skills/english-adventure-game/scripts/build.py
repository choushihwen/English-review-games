"""Validate a game bank and optionally build a portable HTML game."""
import argparse,base64,json,re
from pathlib import Path

def norm(s):
    return ' '.join(s.casefold().split())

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
        if not isinstance(q,dict) or set(q)!={'prompt','hint','answer','options'} or not all(valid(q[k]) for k in ['prompt','hint','answer']):
            raise ValueError(f'第 {i} 題欄位或文字有誤')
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
        print('PASS',len(d['questions']))
        if a.out:
            if a.out.suffix.lower()!='.html':raise ValueError('輸出限 .html')
            root=Path(__file__).resolve().parents[1]/'assets'
            h=(root/'template.html').read_text(encoding='utf8')
            img='data:image/webp;base64,'+base64.b64encode((root/'magic-castle-night.webp').read_bytes()).decode()
            h=h.replace('magic-castle-night.webp',img).replace('__BANK__',json.dumps(d,ensure_ascii=False).replace('<',r'\u003c'))
            with a.out.open('x',encoding='utf8') as f:f.write(h)
    except (OSError,ValueError) as e:p.error(str(e))
