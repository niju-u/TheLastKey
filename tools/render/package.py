"""Turns raw renders into the game's WebP files. usage: package.py RENDERS GAME_ROOT"""
import glob
import json
import os
import sys
import numpy as np
from PIL import Image, ImageFilter

R, ROOT = sys.argv[1:3]
D = f'{ROOT}/assets/img/living-room'
room = json.load(open(f'{ROOT}/data/rooms/living-room.json', encoding='utf8'))
K = 1920 / room['size'][0]
for mode in ('base', 'dim', 'flash'):
    base = Image.open(f'{R}/plate_room_{mode}.png').convert('RGB')
    base.resize((1920, 1080), Image.LANCZOS).save(f'{D}/room-{mode}.webp', quality=86, method=6)
    for p in room['patches']:
        im = Image.open(f'{R}/plate_{p["id"]}_{mode}.png').convert('RGB').resize((1920, 1080), Image.LANCZOS)
        x, y, w, h = (round(v * K) for v in p['rect'])
        crop = im.crop((x, y, x + w, y + h))
        yy, xx = np.mgrid[0:h, 0:w]
        e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        crop.putalpha(Image.fromarray((np.clip(e / 22, 0, 1) * 255).astype('uint8')))
        crop.save(f'{D}/patch-{p["id"]}-{mode}.webp', quality=88, method=6)
for f in glob.glob(f'{R}/*.jpg'):
    n = os.path.basename(f)[:-4]
    if n.startswith(('plate', '_')):
        continue
    Image.open(f).resize((1120, 840), Image.LANCZOS).save(f'{D}/{n}.webp', quality=83, method=6)
for n in ('brass-key', 'note'):
    im = Image.open(f'{R}/icon_{n}.png')
    im = im.crop(im.getbbox())
    s = max(im.size) + 24
    o = Image.new('RGBA', (s, s))
    o.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    o.resize((384, 384), Image.LANCZOS).save(f'{ROOT}/assets/img/items/{n}.webp', quality=88)
