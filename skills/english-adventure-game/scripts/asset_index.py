"""檢查、更新及查詢共用素材索引 assets/library/index.json。不連網、不移動圖片。

python3 asset_index.py                   檢查索引與實際檔案是否一致(CI 使用)
python3 asset_index.py --write           換圖後更新尺寸、大小、指紋與使用位置
python3 asset_index.py --find 鑰匙       依名稱、標籤或路徑查素材
python3 asset_index.py --sheet 圖卡.html  產生可直接開啟的素材圖卡(勿提交)
"""
import argparse
import base64
import hashlib
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INDEX = 'assets/library/index.json'
EXTS = {'.png', '.jpg', '.jpeg', '.webp', '.svg', '.gif'}
SKIP = {'.git', 'node_modules', 'docs'}      # docs/ 是說明用截圖,不是遊戲素材
WEB_LIMIT = 700 * 1024                       # 學生實際下載的單張圖上限
MIME = {'.svg': 'svg+xml', '.jpg': 'jpeg'}


def images(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob('*')
                  if p.is_file() and p.suffix.lower() in EXTS
                  and not SKIP & set(p.relative_to(root).parts))


def measure(path):
    raw = path.read_bytes()
    if path.suffix.lower() == '.svg':
        box = re.search(rb'viewBox="0 0 ([\d.]+) ([\d.]+)"', raw)
        if not box:
            raise ValueError(f'{path.name} 缺少 viewBox')
        size = [float(v) for v in box.groups()]
        size = [int(v) if v.is_integer() else v for v in size]
    else:
        from PIL import Image
        with Image.open(path) as im:
            size = list(im.size)
    return {'size': size, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def usage(root, paths):
    """列出提到各圖檔名的網頁與工具。只比對檔名,同名檔案需人工確認。"""
    code = [p for p in root.rglob('*') if p.suffix in {'.html', '.css', '.js', '.py'} and p.is_file()
            and not SKIP & set(p.relative_to(root).parts) and 'tests' not in p.parts]
    texts = {p.relative_to(root).as_posix(): p.read_text(encoding='utf8') for p in code}
    out = {}
    for path in paths:
        name = re.compile(r'(?<![\w-])' + re.escape(Path(path).name) + r'(?![\w-])')
        top = path.split('/')[0]            # 遊戲專屬素材只看自己的資料夾
        out[path] = [f for f, t in texts.items() if name.search(t)
                     and (top == 'assets' or f.startswith(top + '/'))]
    return out


def load(root):
    data = json.loads((root / INDEX).read_text(encoding='utf8'))
    ids = [a['id'] for a in data['assets']]
    if len(set(ids)) != len(ids):
        raise ValueError('素材 id 重複')
    for a in data['assets']:
        for key in ('id', 'title', 'kind', 'tags', 'source', 'files'):
            if not a.get(key):
                raise ValueError(f"{a.get('id')} 缺少 {key}")
    return data


def check(root):
    data = load(root)
    issues, seen, prints = [], {}, {}
    found = set(images(root))
    for a in data['assets']:
        for f in a['files']:
            path = f['path']
            if path in seen:
                issues.append(f'{path} 重複登記')
            seen[path] = f
            if path not in found:
                issues.append(f'{path} 已登記但找不到檔案')
                continue
            if any(f.get(k) != v for k, v in measure(root / path).items()):
                issues.append(f'{path} 與索引不符,確認換圖無誤後執行 --write')
            if f['role'] == 'web' and f.get('bytes', 0) > WEB_LIMIT:
                issues.append(f"{path} 有 {f['bytes'] // 1024} KB,超過 {WEB_LIMIT // 1024} KB")
            if f['role'] != 'copy' and f.get('sha256') in prints:
                issues.append(f"{path} 與 {prints[f['sha256']]} 完全相同,請重用或標為 copy")
            prints.setdefault(f.get('sha256'), path)
    for p in sorted(found - set(seen)):
        # 遊戲資料夾裡、題庫旁邊的圖卡複本不必登記;內容必須和素材庫完全相同
        if (root / p).parent.joinpath('bank.json').is_file() and measure(root / p)['sha256'] in prints:
            continue
        issues.append(f'{p} 尚未登記')
    return data, issues


def write(root):
    data = load(root)
    paths = [f['path'] for a in data['assets'] for f in a['files'] if (root / f['path']).is_file()]
    used = usage(root, paths)
    for a in data['assets']:
        for f in a['files']:
            if f['path'] in used:
                f.update(measure(root / f['path']), used_by=used[f['path']])
    text = json.dumps(data, ensure_ascii=False, indent=1)
    text = re.sub(r'\[\s+([^\[\]{}]*?)\s+\]', lambda m: '[' + re.sub(r'\s*\n\s*', ' ', m[1]) + ']', text)
    (root / INDEX).write_text(text + '\n', encoding='utf8')


def sheet(root, data, out):
    cards = []
    for a in data['assets']:
        f = min((f for f in a['files'] if f['role'] != 'copy'), key=lambda f: f['bytes'])
        p = root / f['path']
        ext = p.suffix.lower()
        src = f"data:image/{MIME.get(ext, ext[1:])};base64,{base64.b64encode(p.read_bytes()).decode()}"
        cards.append((a['kind'], f"<figure><img src='{src}' alt=''><figcaption><b>{html.escape(a['title'])}</b>"
                      f"<code>{html.escape(a['id'])}</code><small>{html.escape(f['path'])}</small></figcaption></figure>"))
    body = ''.join(f"<h2>{html.escape(name)}</h2><div class=g>{''.join(c for k, c in cards if k == kind)}</div>"
                   for kind, name in data['kinds'].items() if any(k == kind for k, _ in cards))
    out.write_text("<!doctype html><html lang=zh-Hant><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                   "<title>英語冒險島素材圖卡</title><style>body{font:16px/1.5 system-ui,'Noto Sans TC',sans-serif;margin:24px;"
                   "background:#f6ead0;color:#43301c}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px}"
                   "figure{margin:0;padding:10px;background:#fffaf0;border:1px solid #c9a45a;border-radius:12px}"
                   "img{display:block;width:100%;height:140px;object-fit:contain}b,code,small{display:block;overflow-wrap:anywhere}"
                   f"small{{color:#7a5f3c}}</style><h1>英語冒險島素材圖卡</h1>{body}</html>", encoding='utf8')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--find')
    ap.add_argument('--sheet', type=Path)
    a = ap.parse_args()
    root = a.root.resolve()
    try:
        if a.find:
            word = a.find.casefold()
            hits = [x for x in load(root)['assets'] if word in json.dumps(x, ensure_ascii=False).casefold()]
            for x in hits:
                print(x['id'], x['title'], *(f['path'] for f in x['files']), sep='\n  ')
            return 0 if hits else 1
        if a.write:
            write(root)
        data, issues = check(root)
        if a.sheet and not issues:
            sheet(root, data, a.sheet)
    except (OSError, ValueError, KeyError) as ex:
        ap.error(str(ex))
    if issues:
        print('\n'.join(issues))
        return 1
    print(f"PASS 素材索引:{len(data['assets'])} 項,{sum(len(x['files']) for x in data['assets'])} 個檔案")
    return 0


if __name__ == '__main__':
    sys.exit(main())
