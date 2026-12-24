"""檢查並建置共用引擎的單間密室。輸出單一 HTML,不連外、不覆蓋既有檔案。

python3 build_room.py assets/examples/moonlight-room                     只檢查
python3 build_room.py assets/examples/moonlight-room --out room.html     檢查並建置
python3 build_room.py assets/examples/moonlight-room --plan              列出通關步驟
python3 build_room.py ... --no-art --out layout.html                     不放插畫,先試版面與流程

資料夾內需要 game.json(房間、道具、鎖、線索)與 bank.json(題目)。素材以 assets/library/index.json 的 id 指定。
"""
import argparse
import base64
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[1]
W, H = 1600, 900
MIN_HIT = 126           # 360 px 寬手機上房間高 316 px,126 單位約 44 px
MAX_BYTES = 6 * 1024 ** 2
# 題型 → 必填欄位。選項題的 options 含答案共 4 個,錯誤選項由最像排到最不像
TASK_FIELDS = {
    'picture': {'answer', 'options'},
    'choice': {'prompt', 'zh', 'answer', 'options'},
    'spell': {'prompt', 'zh', 'answer'},
    'listen': {'say', 'zh', 'answer', 'options'},
    'order': {'answer', 'zh'},
    'read': {'passage', 'passageZh', 'prompt', 'zh', 'answer', 'options', 'ref'},
}
TASK_EXTRA = {'choice': {'hint'}, 'order': {'extra'}}
SPOT_COMMON = {'id', 'type', 'name', 'hit', 'box', 'art', 'shadow', 'hint', 'face', 'hour'}
SPOT_FIELDS = {     # 種類 → (必填, 選填)
    'task': (set(), set()), 'look': ({'say'}, set()), 'cover': ({'box'}, {'slide', 'clue'}),
    'pickup': ({'box', 'item'}, {'under'}), 'clock': ({'box', 'face', 'hour'}, set()), 'book': ({'pages'}, set()),
    'box': ({'box', 'gives'}, {'open', 'lock', 'clue', 'itemSize'}), 'exit': ({'box', 'needs'}, {'frame', 'lock'}),
}


class Bad(ValueError):
    pass


def need(ok, text):
    if not ok:
        raise Bad(text)


def norm(s):
    return ' '.join(s.casefold().split())


def clean(s):
    return isinstance(s, str) and s.strip() and not re.search(r'https?://|[\w.+-]+@[\w.-]+', s)


def pair(t, where):
    need(isinstance(t, dict) and set(t) == {'en', 'zh'} and clean(t['en']) and clean(t['zh']), f'{where} 需要 en 與 zh 文字,不可含網址或電子郵件')


def fields(obj, must, may, where):
    need(isinstance(obj, dict), f'{where} 格式有誤')
    lack, more = must - set(obj), set(obj) - must - may
    need(not lack, f"{where} 缺少 {'、'.join(sorted(lack))}")
    need(not more, f"{where} 有不認得的欄位 {'、'.join(sorted(more))}")


def rect(r, where):
    need(isinstance(r, list) and len(r) == 4 and all(isinstance(n, (int, float)) for n in r), f'{where} 需要 [x, y, 寬, 高]')
    x, y, w, h = r
    need(w > 0 and h > 0 and x >= 0 and y >= 0 and x + w <= W and y + h <= H, f'{where} 超出 {W}×{H} 的舞台')


def check_bank(bank):
    fields(bank, {'tasks'}, {'words'}, 'bank.json')
    words, tasks = bank.get('words', {}), bank['tasks']
    for w, v in words.items():
        fields(v, {'zh'}, {'picture'}, f'words「{w}」')
        need(clean(v['zh']), f'words「{w}」缺少中文')
    need(isinstance(tasks, list) and 1 <= len(tasks) <= 25, '題目需要 1 到 25 題')
    seen = set()
    for i, q in enumerate(tasks, 1):
        at = f'第 {i} 題'
        need(isinstance(q, dict) and q.get('type') in TASK_FIELDS, f"{at} type 限 {'、'.join(TASK_FIELDS)}")
        kind = q['type']
        fields(q, TASK_FIELDS[kind] | {'type'}, TASK_EXTRA.get(kind, set()), at)
        for k in ('answer', 'prompt', 'zh', 'say', 'passageZh'):
            need(k not in q or clean(q[k]), f'{at} {k} 不可空白,也不可含網址或電子郵件')
        if 'options' in q:
            opts = q['options']
            need(isinstance(opts, list) and len(opts) == 4 and all(map(clean, opts)) and len(set(map(norm, opts))) == 4 and q['answer'] in opts,
                 f'{at} 需要 4 個不同的選項,其中一個與答案完全相同')
        if kind in ('picture', 'listen'):
            for o in q['options'] if kind == 'listen' else [q['answer']]:
                need(words.get(o, {}).get('picture'), f'{at}「{o}」在 words 沒有圖片')
        if kind == 'picture':
            need(all(o in words for o in q['options']), f'{at} 的選項都要寫在 words')
            same = [o for o in q['options'] if o != q['answer'] and words[o].get('picture') == words[q['answer']]['picture']]
            need(not same, f'{at} 有兩個選項使用同一張圖')
        if kind == 'listen':
            need(len({words[o]['picture'] for o in q['options']}) == 4, f'{at} 有兩個選項使用同一張圖')
        if kind in ('choice', 'spell'):
            blanks = len(re.findall(r'_{2,}', q['prompt']))
            need(blanks == 1 or (kind == 'choice' and not blanks), f'{at} prompt 需要一個 ____ 空格')
            need(not blanks or norm(q['answer']) not in norm(q['prompt']).split(), f'{at} 題幹已經出現答案')
        if kind == 'spell':
            need(re.fullmatch(r'[A-Za-z]{2,12}', q['answer']), f'{at} 拼字答案限 2 到 12 個英文字母')
        if kind == 'order':
            n = len(re.findall(r"[A-Za-z0-9'’-]+|[.?!,]", q['answer']))
            need(3 <= n <= 12 and re.fullmatch(r"[A-Za-z0-9'’ .?!,-]+", q['answer']), f'{at} 句子需要 3 到 12 個單字,只能用英文與 . ? ! ,')
        if kind == 'read':
            need(isinstance(q['passage'], list) and all(map(clean, q['passage'])) and q['passage'], f'{at} passage 需要逐句列出')
            need(isinstance(q['ref'], int) and 0 <= q['ref'] < len(q['passage']), f'{at} ref 要指到短文裡的句子,第一句是 0')
        if 'hint' in q:
            pair(q['hint'], at + ' hint')
        key = json.dumps([kind, q.get('prompt'), q.get('say'), q['answer']])
        need(key not in seen, f'{at} 與前面的題目重複')
        seen.add(key)


def check_game(game, bank):
    fields(game, {'id', 'title', 'room', 'goal', 'story', 'items', 'combine', 'scene'}, {'background'}, 'game.json')
    need(re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', str(game['id'])) and len(game['id']) <= 40, 'id 限小寫英文、數字和連字號')
    fields(game['title'], {'lead', 'en', 'zh'}, set(), 'title')
    need(all(map(clean, game['title'].values())), 'title 文字有誤')
    for k in ('room', 'goal'):
        pair(game[k], k)
    need(isinstance(game['story'], list) and game['story'], 'story 至少一句')
    for t in game['story']:
        pair(t, 'story')
    items = game['items']
    for k, it in items.items():
        fields(it, {'name', 'look'}, {'art', 'tilt'}, f'道具 {k}')
        pair(it['name'], f'道具 {k}')
        pair(it['look'], f'道具 {k}')
    spots = {}
    for i, o in enumerate(game['scene'], 1):
        if 'type' not in o:
            need(set(o) == {'rod'} or {'art', 'box'} <= set(o) <= {'art', 'box', 'at', 'flame', 'move'}, f'scene 第 {i} 個裝飾格式有誤')
            need(not o.get('flame') or o.get('at'), f'scene 第 {i} 個裝飾有火焰,需要 at 燭芯位置')
            continue
        need(o['type'] in SPOT_FIELDS, f"scene 第 {i} 個 type 限 {'、'.join(SPOT_FIELDS)}")
        must, may = SPOT_FIELDS[o['type']]
        where = f"物件 {o.get('id', i)}"
        fields(o, {'id', 'type', 'name', 'hit'} | must, SPOT_COMMON | may, where)
        need(re.fullmatch(r'[A-Za-z][A-Za-z0-9]*', o['id']) and o['id'] not in spots, f'{where} 的 id 重複或含特殊符號')
        spots[o['id']] = o
        pair(o['name'], where)
        rect(o['hit'], where + ' hit')
        need(min(o['hit'][2:]) >= MIN_HIT, f'{where} 點擊區太小,手機上不到 44 px。寬高至少 {MIN_HIT}')
        need('box' in o or 'art' not in o, f'{where} 有插畫,需要 box')
        if 'box' in o:
            rect(o['box'], where + ' box')
            x, y, w, h = o['hit']
            cx, cy = o['box'][0] + o['box'][2] / 2, o['box'][1] + o['box'][3] / 2
            need(x <= cx <= x + w and y <= cy <= y + h, f'{where} 的點擊區沒有蓋到圖案中心')
        need(('face' in o) == ('hour' in o) and o.get('hour', 1) in range(1, 13), f'{where} 的 face 與 hour 要一起寫,hour 限 1 到 12')
        for k in ('say', 'clue', 'hint'):
            if k in o:
                pair(o[k], f'{where} {k}')
        for p in o.get('pages', []):
            pair(p, where + ' pages')
    kinds = lambda k: [o for o in spots.values() if o['type'] == k]
    need(len(kinds('exit')) == 1, '需要剛好一個 exit 出口')
    need(len(kinds('task')) == len(bank['tasks']), f"任務物件 {len(kinds('task'))} 個,題目 {len(bank['tasks'])} 題,數量要相同")
    # 點擊區不重疊。地毯下的道具例外,地毯移開後才會出現
    names = list(spots)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            p, q = spots[a], spots[b]
            if p.get('under') == b or q.get('under') == a:
                continue
            (x1, y1, w1, h1), (x2, y2, w2, h2) = p['hit'], q['hit']
            need(x1 + w1 <= x2 or x2 + w2 <= x1 or y1 + h1 <= y2 or y2 + h2 <= y1, f'{a} 與 {b} 的點擊區重疊')
    # 道具來源唯一,用途正確
    source = {}
    for o in spots.values():
        for k in ('item', 'gives', 'needs'):
            need(k not in o or o[k] in items, f"物件 {o['id']} 的道具 {o.get(k)} 不在 items")
        got = o.get('item') or o.get('gives')
        if got:
            need(got not in source, f'道具 {got} 有兩個來源')
            source[got] = o['id']
        if 'under' in o:
            need(spots.get(o['under'], {}).get('type') == 'cover', f"物件 {o['id']} 的 under 要指到 cover")
        lock = o.get('lock') if o['type'] == 'box' else None
        if lock is None:
            continue
        need(isinstance(lock, dict) and ('code' in lock) != ('item' in lock), f"物件 {o['id']} 的鎖要用 code 或 item 其中一種")
        if 'item' in lock:
            fields(lock, {'item', 'say'}, set(), f"物件 {o['id']} 的鎖")
            pair(lock['say'], f"物件 {o['id']} 的鎖")
            need(lock['item'] in items, f"物件 {o['id']} 的鎖需要不存在的道具 {lock['item']}")
            continue
        fields(lock, {'code', 'clue', 'ask', 'hint'}, {'sentence'}, f"物件 {o['id']} 的鎖")
        need(re.fullmatch(r'\d{1,4}', str(lock['code'])) and isinstance(lock['code'], str), f"物件 {o['id']} 的密碼限 1 到 4 個數字,並加上引號")
        need(set(lock['code']) != {'0'}, f"物件 {o['id']} 的密碼不可全是 0,密碼盤一打開就是 0")
        pair(lock['ask'], f"物件 {o['id']} 的鎖")
        pair(lock['hint'], f"物件 {o['id']} 的鎖")
        clue = spots.get(lock['clue'], {})
        need(clue.get('type') in ('clock', 'book', 'look'), f"物件 {o['id']} 的鎖沒有線索,clue 要指到時鐘、書或可觀察的物件")
        told = [clue['hour']] if clue['type'] == 'clock' else re.findall(r'\d', ' '.join(t['en'] for t in clue.get('pages', [clue.get('say')])))
        need(''.join(map(str, told)) == lock['code'], f"物件 {o['id']} 的密碼 {lock['code']} 和線索 {clue['id']} 對不上")
        need(lock['code'] not in re.findall(r'\d+', lock['ask']['en'] + lock['hint']['en'] + lock['ask']['zh'] + lock['hint']['zh']), f"物件 {o['id']} 的提示直接寫出密碼")
        need(all(int(n) < len(lock['code']) for n in re.findall(r'\{(\d)\}', lock.get('sentence', ''))), f"物件 {o['id']} 的 sentence 數字位置有誤")
    seen = set()
    for c in game['combine']:
        fields(c, {'of', 'gives', 'say'}, set(), 'combine')
        pair(c['say'], 'combine')
        need(isinstance(c['of'], list) and len(set(c['of'])) == 2 and all(x in items for x in [*c['of'], c['gives']]), 'combine 需要兩個不同的道具,且都寫在 items')
        need(c['gives'] not in source, f"道具 {c['gives']} 有兩個來源")
        source[c['gives']] = 'combine'
        need(not seen & set(c['of']), 'combine 的材料只能用在一種組合')
        seen |= set(c['of'])
    lost = set(items) - set(source)
    need(not lost, f"道具拿不到:{'、'.join(sorted(lost))}")
    used = seen | {o['needs'] for o in kinds('exit')}
    for o in kinds('box'):
        item = o.get('lock', {}).get('item')
        need(not item or item not in used, f'道具 {item} 只能使用一次,卻有兩個用途')
        used |= {item} if item else set()
    idle = set(items) - used
    need(not idle, f"道具沒有用途:{'、'.join(sorted(idle))}")
    return spots


def solve(game, spots):
    """實際走一遍解謎,回傳步驟。走不到出口就是死路。測試照這份步驟操作網頁。"""
    done, bag, steps = set(), set(), []
    left = {k: o for k, o in spots.items() if o['type'] in ('cover', 'pickup', 'box')}
    moved = True
    while moved:
        moved = False
        for k, o in list(left.items()):
            lock = o.get('lock', {})
            if o['type'] == 'pickup' and o.get('under') and o['under'] not in done:
                continue
            if lock.get('item') and lock['item'] not in bag:
                continue
            if lock.get('code'):
                steps += [['look', lock['clue']], ['code', k, lock['code']]]
            elif lock.get('item'):
                bag.discard(lock['item'])
                steps.append(['use', lock['item'], k])
            elif o['type'] != 'pickup':
                steps.append(['open', k])
            item = o.get('item') or o.get('gives')
            if item:
                bag.add(item)
                steps.append(['take', k, item])
            done.add(k)
            del left[k]
            moved = True
        for c in game['combine']:
            if set(c['of']) <= bag:
                bag = bag - set(c['of']) | {c['gives']}
                steps.append(['combine', *c['of'], c['gives']])
                moved = True
    door = next(o for o in spots.values() if o['type'] == 'exit')
    need(door['needs'] in bag and not left, f"密室走不完,打不開:{'、'.join(left) or door['id']}")
    return steps + [['exit', door['id']]]


def check(game, bank):
    check_bank(bank)
    spots = check_game(game, bank)
    return spots, solve(game, spots)


def art_ids(game, bank):
    out = {game['background']} if 'background' in game else set()
    for o in [*game['scene'], *game['items'].values()]:
        out |= {x['art'] for x in (o, o.get('frame', {}), o.get('lock', {})) if 'art' in x}
    return out | {w['picture'] for w in bank.get('words', {}).values() if 'picture' in w}


def without_art(game):
    game = copy.deepcopy(game)
    game.pop('background', None)
    game['scene'] = [o for o in game['scene'] if 'type' in o]
    for o in [*game['scene'], *game['items'].values()]:
        for x in (o, o.get('lock', {})):
            x.pop('art', None)
        o.pop('frame', None)
    return game


def data_uri(path):
    kind = {'.svg': 'svg+xml', '.webp': 'webp', '.png': 'png', '.jpg': 'jpeg'}[path.suffix]
    return f'data:image/{kind};base64,' + base64.b64encode(path.read_bytes()).decode()


def load_art(ids, root):
    library = {a['id']: a for a in json.loads((root / 'assets/library/index.json').read_text(encoding='utf8'))['assets']}
    out = {}
    for i in sorted(ids):
        need(i in library, f'素材庫沒有 {i},請用 asset_index.py --find 查詢')
        f = next((f for f in library[i]['files'] if f['role'] == 'web'), None)
        need(f, f'素材 {i} 沒有網頁用圖檔')
        out[i] = {'src': data_uri(root / f['path']), 'w': f['size'][0], 'h': f['size'][1]}
    return out


def one(pattern, text, what):
    found = re.findall(pattern, text, re.S)
    need(len(found) == 1, f'共用範本找不到{what},請檢查 assets/template.html')
    return found[0]


def page(game, bank, root=ROOT):
    """外觀與開始畫面取自共用範本,換掉題目區;引擎三個程式依序合成。"""
    template = (SKILL / 'assets/template.html').read_text(encoding='utf8')
    engine = {n: (SKILL / 'engine' / n).read_text(encoding='utf8') for n in ('engine.css', 'shell.html', 'core.js', 'tasks.js', 'room.js')}
    start = one(r'(<section id="start".*?</section>)', template, '開始畫面')
    for old, new in [('src="magic-castle-night.webp"', f'src="{data_uri(SKILL / "assets/magic-castle-night.webp")}"'),
                     ('Type the answer<br>拼寫答案', 'Fewer hints<br>提示較少'),
                     ('資料可留白，關閉後不保存。 Optional. No data is uploaded.', '進度只存在這台裝置，不保存班級、座號與暱稱，也不會上傳。 Progress stays on this device.')]:
        need(start.count(old) == 1, f'共用範本的開始畫面已改變,找不到「{old}」')
        start = start.replace(old, new)
    shell = engine['shell.html'].replace('__HOMEBAR__', one(r'(<div class="homebar".*?</div>)', template, '回首頁按鈕'))
    shell = shell.replace('__ROOM__', game['room']['en'].replace('&', '&amp;').replace('<', '&lt;')).replace('__START__', start)
    data = {'game': game, 'bank': bank, 'art': load_art(art_ids(game, bank), root),
            'sig': hashlib.sha256(json.dumps([game, bank], sort_keys=True).encode()).hexdigest()[:12]}
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    js = '\n'.join(engine[n] for n in ('core.js', 'tasks.js', 'room.js'))
    return ('<!doctype html>\n<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<title>Little Fox</title>\n<style>\n{one(r"<style>(.*?)</style>.*?</head>", template, "樣式")}\n</style>\n<style>\n{engine["engine.css"]}</style>\n</head>\n'
            f'<body><div id="app">\n{shell}</div>\n<div id="overlay" role="dialog" aria-modal="true"></div><div id="fx" aria-hidden="true"></div>\n'
            f'<script type="application/json" id="room">{text}</script>\n<script>\n{js}</script>\n</body></html>\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', type=Path)
    ap.add_argument('--out', type=Path, help='輸出的 .html,不可已存在')
    ap.add_argument('--plan', action='store_true', help='列出通關步驟')
    ap.add_argument('--no-art', action='store_true', help='不放插畫,物件以名牌代替')
    a = ap.parse_args()
    try:
        game, bank = [json.loads((a.folder / n).read_text(encoding='utf-8-sig')) for n in ('game.json', 'bank.json')]
        spots, steps = check(game, bank)
        load_art(art_ids(game, bank), ROOT)
        print(f"PASS {game['id']}:{len(bank['tasks'])} 題,{len(spots)} 個可點物件,{len(steps)} 個解謎步驟")
        if a.plan:
            print(*(' '.join(s) for s in steps), sep='\n')
        if a.out:
            need(a.out.suffix == '.html', '輸出限 .html')
            html = page(without_art(game) if a.no_art else game, bank)
            size = len(html.encode())
            need(size <= MAX_BYTES, f'檔案 {size / 1e6:.1f} MB,超過 {MAX_BYTES / 1024 ** 2:.0f} MB')
            with a.out.open('x', encoding='utf8') as f:
                f.write(html)
            print(f'已建立 {a.out}({size / 1e6:.1f} MB)。請逐題人工確認題意、答案唯一與聽力。')
    except FileExistsError:
        ap.error(f'{a.out} 已存在,為避免覆蓋已停止')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        ap.error(str(ex) or '資料格式有誤')
    return 0


if __name__ == '__main__':
    sys.exit(main())
