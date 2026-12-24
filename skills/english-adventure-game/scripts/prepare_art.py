"""把老師的原圖裁掉透明留白並轉成網站用的 WebP。不重畫、不覆蓋既有檔案。

python3 prepare_art.py 原圖資料夾 --out magic-castle/assets/images/library
python3 prepare_art.py background.png --out 資料夾 --scene     場景背景(不裁切,寬度上限 1920)
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageOps


def prepare(src, out, longest, budget, scene):
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        im = im.convert('RGBA')
    alpha = im.getchannel('A')
    box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    if box is None:
        raise ValueError('整張都是透明的')
    if scene:
        if alpha.getextrema()[0] < 255:
            raise ValueError('場景背景不應有透明區域')
        im = im.convert('RGB')
    else:
        w, h = im.size
        if min(alpha.getpixel(p) for p in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]) > 8:
            raise ValueError('背景不是透明的,請提供真正去背的 PNG')
        # 四邊都被物件碰到,代表原圖可能被切到
        if box[0] == 0 or box[1] == 0 or box[2] == w or box[3] == h:
            print(f'注意 {src.name}:圖案碰到邊界,請確認沒有被切掉')
        pad = 4
        im = im.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad)))
    im.thumbnail((longest, longest), Image.LANCZOS)      # 只縮小,不放大
    im.info.clear()                                      # 不帶出相機或軟體資訊
    target = out / (src.stem + '.webp')
    for quality in (90, 84, 78):
        with target.open('wb') as f:
            im.save(f, format='WEBP', quality=quality, method=6)
        if target.stat().st_size <= budget * 1024:
            break
    size = target.stat().st_size // 1024
    print(f"{'PASS' if size <= budget else '過大'} {target.name} {im.width}x{im.height} {size} KB")
    return size <= budget


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--scene', action='store_true')
    ap.add_argument('--max', type=int, help='長邊像素,物件預設 512,場景預設 1920')
    ap.add_argument('--budget', type=int, help='每張上限 KB,物件預設 200,場景預設 400')
    a = ap.parse_args()
    files = sorted(p for p in a.source.iterdir() if p.suffix.lower() in {'.png', '.webp'}) if a.source.is_dir() else [a.source]
    if not files:
        ap.error('找不到 PNG 或 WebP')
    clash = [p.stem for p in files if (a.out / (p.stem + '.webp')).exists()]
    if clash:
        ap.error('已有同名檔案,請先確認是否要更換:' + '、'.join(clash))
    a.out.mkdir(parents=True, exist_ok=True)
    ok = True
    for p in files:
        try:
            ok &= prepare(p, a.out, a.max or (1920 if a.scene else 512), a.budget or (400 if a.scene else 200), a.scene)
        except (OSError, ValueError) as ex:
            print(f'失敗 {p.name}:{ex}')
            ok = False
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
