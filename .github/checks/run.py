"""依變更範圍執行檢查,一個指令跑完。範圍對照共用母版 references/workflow.md。

python .github/checks/run.py --base origin/main                自動判斷範圍
python .github/checks/run.py --base origin/main --scope full   發布前完整檢查
範圍:docs 文件、art 美術、bank 題庫、logic 遊戲邏輯或工具、full 全部
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S = 'skills/english-adventure-game/scripts/'
A = 'skills/english-adventure-game/assets/'
LEVEL1 = ('1920x1080', '1366x768', '1180x820', '820x1495', '390x899', '360x640', '844x390', 'easy', 'hard', 'keys', 'art')
IMAGES = ('.png', '.jpg', '.jpeg', '.webp', '.svg')


def scope_of(paths):
    """回傳需要的最大範圍。遊戲 HTML 無法只看檔名判斷,一律視為邏輯改動。"""
    level = 'docs'
    for p in paths:
        if p.endswith('.md') or '/docs/' in p:
            continue
        if p.endswith(IMAGES) or p == 'assets/library/index.json':
            new = 'art'
        elif p.endswith('bank.json') or p in (A + 'sample.json', A + 'lesson.sample.json'):
            new = 'bank'
        else:
            new = 'logic'
        level = max(level, new, key=['docs', 'art', 'bank', 'logic'].index)
    return level


def jobs(scope, base, chrome):
    extra = ['--chrome', chrome] if chrome else []
    quick = {'共用入口': [S + 'check_shared.py'], '連結與個資': ['.github/checks/site.py'], '素材索引': [S + 'asset_index.py']}
    bank = {'圖片題庫': [S + 'test_images.py'], '題庫工具': [S + 'test_bank.py'],
            '教材範例': [S + 'check_bank.py', A + 'lesson.sample.json', A + 'sample.json', '--strict']}
    room = {f'第一關 {part}': ['magic-castle/tests/test_level1.py', '--only', part, *extra] for part in LEVEL1}
    full = {'五關通關(三種難度)': ['magic-castle/tests/test_full.py', *extra]}
    template = {'共用範本與首頁': ['.github/checks/browser.py']}
    guard = {'題庫計分未變': [S + 'guard.py', '--base', base]}
    tools = {'素材與保護工具': [S + 'test_tools.py']}
    return {'docs': (quick, {}), 'art': (quick | guard, room), 'bank': (quick | bank, template | full),
            'logic': (quick | bank | tools | guard, template | room | full),
            'full': (quick | bank | tools | guard, template | room | full)}[scope]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', default='origin/main')
    ap.add_argument('--scope', choices=['auto', 'docs', 'art', 'bank', 'logic', 'full'], default='auto')
    ap.add_argument('--list', action='store_true', help='只列出會執行的項目')
    a = ap.parse_args()
    git = lambda *x: subprocess.run(['git', '-c', 'core.quotePath=false', *x], cwd=ROOT, check=True, capture_output=True,
                                    text=True, encoding='utf8').stdout.splitlines()
    scope = a.scope
    if scope == 'auto':
        changed = git('diff', '--name-only', a.base + '...HEAD') + git('diff', '--name-only', 'HEAD') + git('ls-files', '-o', '--exclude-standard')
        scope = scope_of(changed)
        print(f'與 {a.base} 相比改了 {len(set(changed))} 個檔案,範圍:{scope}')
    quick, browser = jobs(scope, a.base, os.environ.get('CHROMIUM_PATH'))
    if a.list:
        print(*quick, *browser, sep='\n')
        return 0
    env = os.environ | {'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'}

    def go(item):
        name, cmd = item
        start = time.time()
        p = subprocess.run([sys.executable, *cmd], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf8')
        print(f"{'PASS' if not p.returncode else 'FAIL'} {name}({time.time() - start:.0f} 秒)", flush=True)
        if p.returncode or '注意' in p.stdout:
            print('    ' + '\n    '.join(p.stdout.strip().splitlines()[-25:]), flush=True)
        return name if p.returncode else None

    with ThreadPoolExecutor(4) as pool:
        failed = [x for x in pool.map(go, quick.items()) if x]
    with ThreadPoolExecutor(3) as pool:      # 瀏覽器測試較吃資源,最多同時三組
        failed += [x for x in pool.map(go, browser.items()) if x]
    print('未通過:' + '、'.join(failed) if failed else f'全部通過({scope})。實機、Safari、聽力與題意仍須人工確認。')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
