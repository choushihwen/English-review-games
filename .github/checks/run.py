"""依改到的地方選擇檢查,一個指令跑完。範圍對照共用母版 references/workflow.md。

python .github/checks/run.py --base origin/main                自動判斷
python .github/checks/run.py --base origin/main --scope full   發布前完整檢查
python .github/checks/run.py --base origin/main --list         只列出會執行的項目
範圍可手動指定,多個以空格分開:docs 文件、room 第一關畫面、castle 五關通關、
template 共用範本與首頁、games 用範本產生的遊戲、engine 共用密室引擎、full 全部
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = 'skills/english-adventure-game/'
S = SKILL + 'scripts/'
A = SKILL + 'assets/'
LEVEL1 = ('1920x1080', '1366x768', '1180x820', '820x1495', '390x899', '360x640', '844x390', 'easy', 'hard', 'keys', 'art')
IMAGES = ('.png', '.jpg', '.jpeg', '.webp', '.svg', '.gif')
SCOPES = ('docs', 'room', 'castle', 'template', 'games', 'engine')
# 用共用引擎建置的密室:名稱 → 資料夾。正式密室放在專案根目錄
ROOMS = {'moonlight-room': A + 'examples/moonlight-room', 'layout-room': A + 'examples/layout-room', 'timekeeper-room': 'timekeeper-room'}
ROOM_PARTS = ('1920x1080 1366x768', '1180x820 820x1180', '390x844 360x640', '844x390 hints', 'save noart')
# 這些工具有自己的快速測試,改動時不必開瀏覽器
OFFLINE = {S + n for n in ('asset_index.py', 'guard.py', 'prepare_art.py', 'handoff.py', 'check_bank.py', 'check_shared.py',
                           'test_bank.py', 'test_images.py', 'test_tools.py', 'test_engine.py')} | {'.github/checks/site.py'}


def quests(root=ROOT):
    """用共用範本產生的遊戲:資料夾內同時有題庫與頁面。有 game.json 的是密室,另外測試。"""
    return sorted(p.parent.name for p in root.glob('*/bank.json') if (p.parent / 'index.html').is_file() and not (p.parent / 'game.json').is_file())


def scopes_of(paths):
    """依路徑回傳需要的瀏覽器測試。認不得的檔案一律做完整檢查。"""
    out = set()
    for p in paths:
        top = p.split('/')[0]
        if p.endswith('.md') or p.startswith('docs/') or '/docs/' in p:
            out.add('docs')
        elif p in OFFLINE or p.startswith('assets/library/') or p.endswith('.gs') or p in (A + 'lesson.sample.json',):
            out.add('docs')                 # 快速檢查已涵蓋
        elif p == 'magic-castle/tests/test_level1.py':
            out.add('room')
        elif p == 'magic-castle/tests/test_full.py':
            out.add('castle')
        elif top == 'magic-castle':
            out |= {'room'} if p.endswith(IMAGES) else {'room', 'castle'}
        elif p in ('index.html', 'games.json', '.github/checks/browser.py') or p.startswith('assets/images/'):
            out.add('template')
        elif p.startswith((SKILL + 'engine/', *(f'{folder}/' for folder in ROOMS.values()))) or p in (S + 'build_room.py', S + 'test_room.py'):
            out.add('engine')
        elif p == A + 'template.html':
            out |= {'template', 'games', 'engine'}     # 引擎的外觀與開始畫面取自共用範本
        elif p.startswith(A) or p in (S + 'build.py', S + 'test_game.py'):
            out |= {'template', 'games'}
        elif p == S + 'new_game.py' or (ROOT / top / 'bank.json').is_file():
            out.add('games')
        else:
            return set(SCOPES)
    return out or {'docs'}


def jobs(scopes, base, chrome):
    extra = ['--chrome', chrome] if chrome else []
    quick = {'共用入口': [S + 'check_shared.py'], '連結與個資': ['.github/checks/site.py'], '素材索引': [S + 'asset_index.py'],
             '受保護內容未變': [S + 'guard.py', '--base', base]}
    if scopes != {'docs'}:
        quick |= {'圖片題庫': [S + 'test_images.py'], '題庫工具': [S + 'test_bank.py'], '素材、保護與產生工具': [S + 'test_tools.py'],
                  '密室資料檢查': [S + 'test_engine.py'],
                  '教材範例': [S + 'check_bank.py', A + 'lesson.sample.json', A + 'sample.json', '--strict']}
        quick |= {f'題庫 {g}': [S + 'check_bank.py', f'{g}/lesson.json', f'{g}/bank.json']
                  for g in quests() if (ROOT / g / 'lesson.json').is_file()}
    browser = {}
    if 'castle' in scopes:
        browser['五關通關(三種難度)'] = ['magic-castle/tests/test_full.py', *extra]
    if 'template' in scopes:
        browser['共用範本與首頁'] = ['.github/checks/browser.py']
    if 'room' in scopes:
        browser |= {f'第一關 {part}': ['magic-castle/tests/test_level1.py', '--only', part, *extra] for part in LEVEL1}
    if 'engine' in scopes:
        browser |= {f'密室 {r} {part}': [S + 'test_room.py', folder, '--only', *part.split(), *extra] for r, folder in ROOMS.items() for part in ROOM_PARTS}
    if 'games' in scopes:
        browser |= {f'遊戲 {g}': [S + 'test_game.py', f'{g}/index.html', *extra] for g in quests()}
    return quick, browser


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', default='origin/main')
    ap.add_argument('--scope', nargs='+', choices=['auto', 'full', *SCOPES], default=['auto'])
    ap.add_argument('--list', action='store_true', help='只列出會執行的項目')
    a = ap.parse_args()

    def git(*args):
        p = subprocess.run(['git', '-c', 'core.quotePath=false', *args], cwd=ROOT, capture_output=True, text=True, encoding='utf8')
        if p.returncode:
            ap.error(p.stderr.strip())
        return p.stdout.splitlines()
    scopes = set(a.scope)
    if 'auto' in scopes:
        # --no-renames 讓搬移的檔案同時列出新舊位置
        changed = set(git('diff', '--no-renames', '--name-only', a.base + '...HEAD') + git('diff', '--no-renames', '--name-only', 'HEAD')
                      + git('ls-files', '-o', '--exclude-standard'))
        scopes = scopes_of(changed)
        print(f"與 {a.base} 相比改了 {len(changed)} 個檔案,範圍:{' '.join(sorted(scopes))}")
    if 'full' in scopes:
        scopes = set(SCOPES)
    quick, browser = jobs(scopes, a.base, os.environ.get('CHROMIUM_PATH'))
    if a.list:
        print(*quick, *browser, sep='\n')
        return 0
    env = os.environ | {'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'}

    def go(item):
        name, cmd = item
        start = time.time()
        p = subprocess.run([sys.executable, *cmd], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf8')
        lines = p.stdout.strip().splitlines()
        lines = lines[-25:] if p.returncode else [x for x in lines if x.strip().startswith(('注意', '複核'))]
        print('\n    '.join([f"{'PASS' if not p.returncode else 'FAIL'} {name}({time.time() - start:.0f} 秒)", *lines]), flush=True)
        return name if p.returncode else None

    with ThreadPoolExecutor(4) as pool:
        failed = [x for x in pool.map(go, quick.items()) if x]
    with ThreadPoolExecutor(3) as pool:      # 瀏覽器測試較吃資源,最多同時三組
        failed += [x for x in pool.map(go, browser.items()) if x]
    print('未通過:' + '、'.join(failed) if failed else '全部通過。實機、Safari、聽力與題意仍須人工確認。')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
