"""確認修改沒有動到教學、計分、存檔與已上架內容。比對目前檔案與指定 Git 版本,唯讀。

魔法城堡逐段比對;另外比對 games.json、共用範本計分、成績收集程式,以及既有遊戲的題庫。
新遊戲以 coming 登記不算改變,直接設成 ready 會被擋下。

python3 guard.py --base origin/main                     任何受保護區塊改變就失敗
python3 guard.py --base origin/main --allow DATA        已獲老師同意的區塊可放行
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GAME = 'magic-castle/index.html'
# 名稱 → (起點, 終點);終點是起點之後第一個符合的位置
BLOCKS = {
    'DATA': (r'^const DATA = \{', r'^\};', '單字、句型、故事與題目'),
    'SCORE_URL': (r'^const SCORE_URL', r';', '成績回傳網址'),
    'DIFFICULTY': (r'^const DIFFICULTY = \{', r'^\};', '三種難度與扣分'),
    'SIMILAR': (r'^const SIMILAR = \{', r'^\};', 'Hard 干擾選項'),
    'PASSAGES': (r'^const PASSAGES = \{', r'^\};', '第 5 關短文'),
    'EXPLORE': (r'^const EXPLORE = \{', r'^\};', '道具、線索與密碼'),
    'POINTS': (r'^const POINTS_PER_ITEM', r'^const NUM_WORD', '每題分數與總題數'),
    'SAVE': (r'^const SAVE_KEY', r'^let SET\b', '存檔鍵與存檔欄位'),
    'SCORING': (r'^function noteWrong', r'^const hintBtn', '答錯與計分'),
    'SEND': (r'^function sendScore', r'^\}', '成績傳送'),
    'TASKS': (r'^function setupChoices', r'^function awardKey', '五關出題、答案判定與密碼鎖'),
    'FLOW': (r'^function doorClick', r'^\}', '過關條件'),
    'HINTS': (r'^function hintStep', r'^\}', '提示順序'),
    'RESET': (r'^function startNew', r'^let tickBusy', '開始、續玩與重玩'),
    'PROPS': (r'^const PROPS = \{', r'^\};', '解謎流程'),
}


def blocks(text):
    out = {}
    for name, (start, end, _) in BLOCKS.items():
        found = list(re.finditer(start, text, re.M))
        if len(found) != 1:
            raise ValueError(f'{name} 找到 {len(found)} 處,應為 1 處')
        stop = re.compile(end, re.M).search(text, found[0].end())
        if not stop:
            raise ValueError(f'{name} 找不到結尾')
        out[name] = text[found[0].start():stop.end()]
    return out



# 魔法城堡以外的受保護內容
OTHERS = {'GAMES': 'games.json 既有遊戲與上架狀態', 'TEMPLATE': '共用範本的出題與計分',
          'GAS': '成績收集程式', 'BANKS': '既有遊戲的教材與題庫'}
TEMPLATE = 'skills/english-adventure-game/assets/template.html'


def others(read, paths):
    """read(path) 回傳檔案文字。"""
    out = {k: '' for k in OTHERS}
    if 'games.json' in paths:
        site = json.loads(read('games.json'))
        ready = [g for g in site['games'] if g.get('status') == 'ready']
        out['GAMES'] = json.dumps([site['units'], site['grades'], ready], ensure_ascii=False, indent=1)
    if TEMPLATE in paths:
        found = re.search(r'^const norm=.*?(?=^</script>|</script></body>)', read(TEMPLATE), re.M | re.S)
        if not found:
            raise ValueError('共用範本找不到計分區塊')
        out['TEMPLATE'] = found[0]
    out['GAS'] = '\n'.join(p + '\n' + read(p) for p in sorted(paths) if p.endswith('.gs'))
    return out


def snapshot(read, paths):
    return blocks(read(GAME)) | others(read, paths)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', required=True)
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--allow', nargs='*', default=[], choices=[*BLOCKS, *OTHERS], metavar='區塊')
    a = ap.parse_args()
    names = {k: v[2] for k, v in BLOCKS.items()} | OTHERS

    def git(*args):
        return subprocess.run(['git', '-C', a.root, '-c', 'core.quotePath=false', *args],
                              check=True, capture_output=True).stdout.decode('utf8')
    try:
        commit = git('rev-parse', '--verify', '--end-of-options', a.base + '^{commit}').strip()
        old_paths = set(git('ls-tree', '-r', '--name-only', commit).splitlines())
        new_paths = {p.relative_to(a.root).as_posix() for p in a.root.rglob('*') if p.is_file() and '.git' not in p.parts}
        read_old = lambda p: git('show', f'{commit}:{p}')
        read_new = lambda p: (a.root / p).read_text(encoding='utf8')
        before, after = snapshot(read_old, old_paths), snapshot(read_new, new_paths)
        # 只看起點就有的題庫;新遊戲的題庫不算改變,刪除既有題庫則算
        banks = sorted(p for p in old_paths if re.fullmatch(r'[^/]+/(?:lesson|bank|[^/]+\.bank)\.json', p))
        before['BANKS'] = '\n'.join(p + '\n' + read_old(p) for p in banks)
        after['BANKS'] = '\n'.join(p + '\n' + (read_new(p) if p in new_paths else '(已刪除)') for p in banks)
    except subprocess.CalledProcessError as ex:
        ap.error(ex.stderr.decode('utf8', 'replace').strip())
    except (OSError, ValueError, KeyError) as ex:
        ap.error(str(ex))
    changed = [n for n in names if before[n].replace('\r\n', '\n') != after[n].replace('\r\n', '\n')]
    for n in changed:
        print('已改變' + ('(已放行)' if n in a.allow else ''), n, names[n])
        lines = difflib.unified_diff(before[n].splitlines(), after[n].splitlines(), lineterm='', n=0)
        for line in [x for x in lines if not x.startswith(('---', '+++', '@@'))][:6]:
            print('   ', line[:160])
    if set(changed) - set(a.allow):
        return 1
    print(f'PASS 受保護內容與 {a.base} 相同' if not changed else 'PASS 其餘受保護內容相同')
    return 0


if __name__ == '__main__':
    sys.exit(main())
