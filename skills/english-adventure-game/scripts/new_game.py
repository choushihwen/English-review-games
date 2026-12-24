"""由教材與題庫產生快速闖關遊戲草稿。只建立新資料夾,不覆蓋、不上架、不推送。

python3 new_game.py lesson.json bank.json --id daily-routines

流程:檢查教材與題庫 → 依英文從共用素材庫配圖(只在 Easy 顯示)→ 建立 <id>/ → 印出首頁登記內容。
題庫已有 image 的題目會保留原圖。加 --no-pictures 可關閉自動配圖。含圖題庫需要 Pillow。
"""
import argparse
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from build import check, picture
from check_bank import review, words

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[1]
RESERVED = {'assets', 'docs', 'skills', 'node_modules'}


def contains(seq, part):
    return bool(part) and any(seq[i:i + len(part)] == part for i in range(len(seq) - len(part) + 1))


def choose_pictures(root, bank):
    """依「填入答案後的完整句子」找圖卡。剛好符合一張才使用,避免配錯圖。"""
    library = json.loads((root / 'assets/library/index.json').read_text(encoding='utf8'))['assets']
    cards = [a for a in library if a['kind'] == 'activity']
    used, notes = {}, []
    for i, q in enumerate(bank['questions'], 1):
        if 'image' in q:
            continue
        filled = words(re.sub(r'_{2,}', f" {q['answer']} ", q['prompt'])) + ('|',) + words(q['answer'])
        hits = [a for a in cards if any(contains(filled, words(e)) for e in a['english'])]
        if len(hits) != 1:
            notes.append(f'第 {i} 題' + ('沒有合適的圖卡' if not hits else '符合多張圖卡,請人工選圖')
                         + ',Easy 只顯示中文提示')
            continue
        card = hits[0]
        source = next(root / f['path'] for f in card['files'] if f['path'].endswith('.webp'))
        trial = dict(q, image=source.name, imageAlt=card['alt'])
        try:
            picture(trial, i)
        except ValueError as ex:
            notes.append(f'{ex},未配圖')
            continue
        q.update(image=source.name, imageAlt=card['alt'])
        used[source.name] = source
    return used, notes


def check_place(root, game_id, lesson):
    if not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', game_id) or len(game_id) > 40:
        raise ValueError('--id 限小寫英文、數字和連字號,例如 daily-routines')
    if game_id in RESERVED:
        raise ValueError(f'{game_id} 是專案保留的資料夾名稱')
    if (root / game_id).exists() or (root / game_id).is_symlink():
        raise ValueError(f'{game_id}/ 已經存在,為避免覆蓋已停止。請換一個 --id')
    site = json.loads((root / 'games.json').read_text(encoding='utf8'))
    if any(g['id'] == game_id for g in site['games']):
        raise ValueError(f'games.json 已有 {game_id},請換一個 --id')
    if lesson['unit'] not in [u['id'] for u in site['units']]:
        raise ValueError(f"首頁沒有「{lesson['unit']}」這個單元")
    term = next(t for g in site['grades'] if g['grade'] == lesson['grade'] for t in g['terms'] if t['term'] == lesson['semester'])
    if term['book'] != lesson['book']:
        raise ValueError(f"{lesson['grade']} 年級第 {lesson['semester']} 學期在首頁是 {term['book']},教材寫的是 {lesson['book']}")


def entry(game_id, lesson, bank):
    """首頁登記草稿。coming 不會顯示給學生。"""
    return {'id': game_id, 'titleEn': bank['title'], 'titleZh': bank['zh'],
            'descEn': f"Read, choose and spell! {len(bank['questions'])} questions about {lesson['topic']}.",
            'descZh': f"讀一讀、選一選、拼一拼,共 {len(bank['questions'])} 題。",
            'typeEn': 'Quick Quest', 'typeZh': '快速闖關', 'grade': lesson['grade'], 'term': lesson['semester'],
            'book': lesson['book'], 'unit': lesson['unit'], 'icon': 'castle', 'path': f'./{game_id}/index.html',
            'featured': False, 'status': 'coming'}


def make(root, lesson_file, bank_file, game_id, pictures=True):
    lesson, bank = [json.loads(p.read_text(encoding='utf-8-sig')) for p in (lesson_file, bank_file)]
    notes = ['複核 ' + n for n in review(lesson, bank)]
    check_place(root, game_id, lesson)
    bank = copy.deepcopy(bank)
    files = {}
    for i, q in enumerate(bank['questions'], 1):
        if 'image' in q:
            source = bank_file.parent / q['image']
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"第 {i} 題找不到圖片 {q['image']},請放在題庫旁邊")
            files[q['image']] = source
    if pictures:
        found, more = choose_pictures(root, bank)
        clash = [n for n in found if n in files and files[n].read_bytes() != found[n].read_bytes()]
        if clash:
            raise ValueError('題庫圖片與素材庫圖卡同名但內容不同,請改檔名:' + '、'.join(clash))
        files.update(found)
        notes += ['配圖 ' + n for n in more]
    check(bank)
    # 先在暫存資料夾做完整份,成功才移進專案;失敗時不留下半成品
    with tempfile.TemporaryDirectory(dir=root, prefix='.new-game-') as tmp:
        work = Path(tmp) / game_id
        work.mkdir()
        for name, source in files.items():
            shutil.copyfile(source, work / name)
        for name, data in (('lesson.json', lesson), ('bank.json', bank)):
            (work / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        built = subprocess.run([sys.executable, SKILL / 'scripts/build.py', work / 'bank.json', '--out', work / 'index.html'],
                               capture_output=True, text=True, encoding='utf8')
        if built.returncode:
            raise ValueError(built.stderr.strip().splitlines()[-1])
        if (root / game_id).exists():
            raise ValueError(f'{game_id}/ 已經存在,已停止')
        work.rename(root / game_id)
    return entry(game_id, lesson, bank), notes, sum('image' in q for q in bank['questions'])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('lesson', type=Path)
    ap.add_argument('bank', type=Path)
    ap.add_argument('--id', required=True, help='資料夾名稱,例如 daily-routines')
    ap.add_argument('--root', type=Path, default=ROOT, help='專案根目錄')
    ap.add_argument('--no-pictures', action='store_true')
    a = ap.parse_args()
    try:
        card, notes, count = make(a.root.resolve(), a.lesson, a.bank, a.id, not a.no_pictures)
    except (OSError, ValueError, KeyError, StopIteration) as ex:
        ap.error(str(ex) or '教材欄位不完整')
    print(f'已建立 {a.id}/,{count} 題有圖片。直接開啟 {a.id}/index.html 試玩')
    if notes:
        print(*notes, sep='\n')
    print('請逐題代入全部選項,人工確認答案唯一、教材範圍與圖片是否合適。Hard 要打字,留意是否有其他合理答案。')
    print('\n首頁尚未登記。老師同意後,把下面這段加入 games.json 的 games,正式開放時再把 status 改成 ready:')
    print(json.dumps(card, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
