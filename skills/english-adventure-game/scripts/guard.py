"""確認美術或排版修改沒有動到教學與計分內容。比對目前檔案與指定 Git 版本,唯讀。

python3 guard.py --base origin/main                     任何受保護區塊改變就失敗
python3 guard.py --base origin/main --allow DATA        已獲老師同意的區塊可放行
"""
import argparse
import difflib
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', required=True)
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--allow', nargs='*', default=[], choices=list(BLOCKS), metavar='區塊')
    a = ap.parse_args()
    try:
        old = subprocess.run(['git', '-C', a.root, 'show', '--end-of-options', f'{a.base}:{GAME}'],
                             check=True, capture_output=True).stdout.decode('utf8')
        before, after = blocks(old), blocks((a.root / GAME).read_text(encoding='utf8'))
    except subprocess.CalledProcessError as ex:
        ap.error(ex.stderr.decode('utf8', 'replace').strip())
    except (OSError, ValueError) as ex:
        ap.error(str(ex))
    changed = [n for n in BLOCKS if before[n].replace('\r\n', '\n') != after[n].replace('\r\n', '\n')]
    for n in changed:
        print('已改變' + ('(已放行)' if n in a.allow else ''), n, BLOCKS[n][2])
        lines = difflib.unified_diff(before[n].splitlines(), after[n].splitlines(), lineterm='', n=0)
        for line in [x for x in lines if not x.startswith(('---', '+++', '@@'))][:6]:
            print('   ', line[:160])
    if set(changed) - set(a.allow):
        return 1
    print(f'PASS 受保護內容與 {a.base} 相同' if not changed else 'PASS 其餘受保護內容相同')
    return 0


if __name__ == '__main__':
    sys.exit(main())
