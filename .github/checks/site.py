"""Static checks for game registry, bundled files and common accidental disclosures."""
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[2]
skill = root/'skills/english-adventure-game'
issues = []

def fail(path, why):
    issues.append(f'{path.relative_to(root)}: {why}')

def local(page, url, required=False):
    u = urlsplit(url.strip())
    if u.scheme or u.netloc or not u.path:
        if required:
            fail(page,'ready game needs a local path')
        return None
    path = unquote(u.path)
    target = ((root if path.startswith('/') else page.parent)/path.lstrip('/')).resolve()
    if target.is_dir():
        target = (target/'index.html').resolve()
    if not target.is_relative_to(root) or not target.is_file() or not target.stat().st_size:
        fail(page,'missing or invalid local link: '+path[:120])
        return None
    return target

class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if value and key in ('src','href','poster'):
                local(self.page,value)
            if value and key=='srcset' and not value.startswith('data:'):
                for src in value.split(','):
                    if src.strip():
                        local(self.page,src.split()[0])

registry = root/'games.json'
data = json.loads(registry.read_text(encoding='utf8'))
seen = set()
for game in data['games']:
    if not game.get('id') or game['id'] in seen:
        fail(registry,'missing or duplicate game ID')
    seen.add(game.get('id'))
    if game.get('status') not in ('ready','coming'):
        fail(registry,'unknown game status')
    if game.get('status')=='ready':
        target = local(registry,game.get('path',''),True)
        if target and target.suffix!='.html':
            fail(registry,'ready game must link to HTML')
if not seen:
    fail(registry,'empty games list')

for p in root.rglob('*'):
    if '.git' in p.parts or not p.is_file():
        continue
    if p.is_symlink():
        fail(p,'review symbolic link')
        continue
    if p.name in {'.env','.env.local','.env.production','id_rsa'} or p.suffix in {'.pem','.p12'}:
        fail(p,'possible private file')
    if p.suffix not in {'.html','.css','.js','.json','.gs','.md','.py','.yml','.yaml','.txt','.csv'}:
        continue
    s = p.read_text(encoding='utf-8-sig')
    if re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[\w]{40,}|AIza[\w-]{35}|sk-[\w-]{32,}',s):
        fail(p,'possible secret, value withheld')
    if p.suffix in {'.html','.js','.json','.gs'} and re.search(r'https://script\.google\.com/macros/s/[\w-]{20,}/exec',s):
        fail(p,'review public score endpoint')
    if p.suffix in {'.html','.js'} and re.search(r"""\bSCORE_URL\s*=(?!=)\s*(?!\s*['"]{2})""",s):
        fail(p,'review score transmission configuration')
    if p.suffix=='.html' and p!=skill/'assets/template.html':
        parser=Links()
        parser.page=p
        parser.feed(s)
        parser.close()
    if p.suffix in {'.css','.html'}:
        for ref in re.findall(r"""url\(\s*['"]?([^'")\s]+)""",s):
            if not ref.startswith(('data:','#','%23','var(','$')):
                local(p,ref)
    if p.name=='bank.json' or p.name.endswith('.bank.json'):
        # 同資料夾有 game.json 的是共用引擎的密室,題庫格式不同
        room=p.name=='bank.json' and (p.parent/'game.json').is_file()
        subprocess.run([sys.executable,skill/'scripts'/('build_room.py' if room else 'build.py'),p.parent if room else p],check=True)
if issues:
    sys.exit('\n'.join(issues))
print('PASS registry, local HTML links, CSS assets and privacy patterns')
