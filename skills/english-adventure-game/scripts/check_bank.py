"""Review a V2 bank alongside a lesson brief. No network or file writes."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

sys.dont_write_bytecode = True
from build import check


def words(s):
    # Keep English next to Chinese visible, without matching 'go' in 'good'.
    clean = unicodedata.normalize('NFKC', s).casefold().replace('’', "'")
    return tuple(re.findall(r"[a-z0-9]+(?:'[a-z]+)?", clean))


def review(lesson, bank):
    check(bank)
    fields = {'grade', 'semester', 'book', 'unit', 'topic',
              'vocabulary', 'patterns', 'question_count'}
    if not isinstance(lesson, dict) or set(lesson) != fields:
        raise ValueError('教材欄位不符，請比對 assets/lesson.sample.json')
    for key, allowed in [('grade', (4, 6)), ('semester', (1, 2))]:
        if type(lesson[key]) is not int or lesson[key] not in allowed:
            raise ValueError(f'{key} 須為 {allowed} 之一')
    for k in ('book', 'unit', 'topic'):
        if not isinstance(lesson[k], str) or not lesson[k].strip():
            raise ValueError(f'{k} 不可留白')
    for key in ('vocabulary', 'patterns'):
        seq = lesson[key]
        if not isinstance(seq, list) or not seq or not all(
                isinstance(v, str) and words(v) for v in seq):
            raise ValueError(f'{key} 需要非空白英文清單')
        if len(set(map(words, seq))) != len(seq):
            raise ValueError(f'{key} 有重複項目')
    qs = bank['questions']
    n = lesson['question_count']
    if type(n) is not int or n != len(qs):
        raise ValueError(f'預定題數 {n}，實際 {len(qs)}')
    missing = {words(v): v for v in lesson['vocabulary']}
    notes = []
    for i, q in enumerate(qs, 1):
        ans = words(q['answer'])
        missing.pop(ans, None)
        if not ans:
            notes.append(f'第 {i} 題請人工核對非英文答案')
        for field, label in [('hint','提示'), ('prompt','題幹')]:
            tokens = words(q[field])
            if ans and any(tokens[j:j+len(ans)] == ans for j in range(len(tokens))):
                notes.append(f'第 {i} 題{label}含完整答案，請確認是否洩題')
        opts = list(map(words, q['options']))
        if len(set(opts)) < len(opts):
            notes.append(f'第 {i} 題有忽略標點後相同的選項')
    if missing:
        notes.append('未當作完整正解的單字或片語：' + '、'.join(missing.values()))
    return notes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('lesson', type=Path)
    ap.add_argument('bank', type=Path)
    ap.add_argument('--strict', action='store_true')
    args = ap.parse_args()
    try:
        lesson, bank = [json.loads(p.read_text(encoding='utf-8-sig'))
                        for p in (args.lesson, args.bank)]
        notes = review(lesson, bank)
    except (OSError, ValueError) as ex:
        ap.error(str(ex))
    print(f"格式通過，共 {len(bank['questions'])} 題，{len(notes)} 項提醒")
    for note in notes:
        print('複核', note)
    print('請逐題代入全部選項，人工確認句型、教材範圍及語意唯一性。')
    return 1 if args.strict and notes else 0


if __name__ == '__main__':
    sys.exit(main())
