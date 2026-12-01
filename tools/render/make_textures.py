"""Paints the original 2D textures (rug, wallpaper, dial, letters).

usage: make_textures.py OUT_DIR HANDWRITING_FONT.ttf
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT, FONT = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(7)


def noise(w, h, cell, octaves=4):
    out, amp, tot = np.zeros((h, w)), 1, 0
    for _ in range(octaves):
        g = rng.random((max(2, int(h / cell) + 2), max(2, int(w / cell) + 2)))
        im = Image.fromarray((g * 255).astype('uint8')).resize((w, h), Image.BICUBIC)
        out += amp * np.asarray(im) / 255
        tot += amp
        amp *= .5
        cell = max(2, cell / 2)
    return out / tot


def rug():
    """One quadrant is drawn and mirrored, the way a rug cartoon is woven."""
    W, H = 900, 640
    RED, NAVY, CREAM, GOLD = (104, 26, 22), (22, 28, 48), (196, 172, 130), (158, 112, 52)
    GREEN, BLACK = (58, 70, 50), (18, 14, 14)
    im = Image.new('RGB', (W, H), RED)
    d = ImageDraw.Draw(im)

    def disc(x, y, r, c):
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)

    def flower(x, y, r, a, b, c, n=8):
        for k in range(n):
            t = k * 2 * np.pi / n
            disc(x + np.cos(t) * r * .62, y + np.sin(t) * r * .62, r * .36, a)
        disc(x, y, r * .55, b)
        disc(x, y, r * .25, c)

    fr = np.random.default_rng(3)
    for gx in range(150, 900, 105):
        for gy in range(150, 640, 92):
            x, y, ang, pts = gx, gy, fr.random() * 6.28, []
            sgn = 1 if (gx + gy) // 7 % 2 else -1
            for i in range(40):
                a = ang + 2.6 * i / 39 * sgn
                x += np.cos(a) * 2.75
                y += np.sin(a) * 2.75
                pts.append((x, y))
            d.line(pts, fill=GOLD, width=4)
            for i in (12, 22, 32):
                px, py = pts[i]
                d.ellipse([px - 9, py - 5, px + 9, py + 5], fill=GREEN)
            flower(x, y, 17, CREAM, RED, NAVY, 6)
            flower(gx, gy, 24, NAVY, CREAM, RED)
            disc(gx + 51, gy + 44, 6, CREAM)
    d.ellipse([-330, -250, 420, 350], fill=NAVY, outline=CREAM, width=6)
    for gx in range(150, 400, 70):
        for gy in range(150, 330, 62):
            if ((gx - 45) / 375) ** 2 + ((gy - 50) / 300) ** 2 < .8:
                flower(gx, gy, 20, GOLD, RED, CREAM, 6)

    def lobes(r, col):
        p = []
        for t in np.linspace(0, 2 * np.pi, 400):
            q = r * (1 + .07 * abs(np.sin(8 * t)))
            p.append((W + np.cos(t) * q * 1.25, H + np.sin(t) * q))
        d.polygon(p, fill=col)

    for r, c in ((390, CREAM), (380, NAVY), (290, GOLD), (282, RED), (190, CREAM), (182, NAVY), (90, GOLD), (78, RED)):
        lobes(r, c)
    for r, n, s, cs in ((335, 28, 21, (RED, CREAM, GOLD)), (238, 20, 20, (CREAM, NAVY, GOLD)), (138, 14, 17, (GOLD, CREAM, RED))):
        for k in range(n):
            t = k * 2 * np.pi / n + .1
            flower(W + np.cos(t) * r * 1.25, H + np.sin(t) * r, s, *cs, 6)
    flower(W, H, 55, CREAM, NAVY, GOLD, 10)
    for w, c in ((138, CREAM), (132, BLACK), (124, GREEN), (106, CREAM), (101, NAVY), (36, CREAM), (31, RED), (14, BLACK)):
        d.rectangle([0, 0, W, w], fill=c)
        d.rectangle([0, 0, w, H], fill=c)
    for i in range(30):
        for x, y in ((40 + i * 62, 68), (68, 68 + i * 62)):
            if i % 2:
                flower(x, y, 25, RED, CREAM, GOLD)
            else:
                flower(x, y, 16, GOLD, GREEN, CREAM, 6)
        for x, y in ((i * 31 + 10, 115), (115, i * 31 + 10), (i * 31 + 5, 22), (22, i * 31 + 5)):
            d.polygon([(x, y - 6), (x + 8, y), (x, y + 6), (x - 8, y)], fill=CREAM)
    q = np.asarray(im)
    full = np.vstack([np.hstack([q, q[:, ::-1]]), np.hstack([q[::-1], q[::-1, ::-1]])]).astype(float)
    h, w = full.shape[:2]
    wear, fine = noise(w, h, 260), noise(w, h, 6, 2)
    full *= (.72 + .5 * wear)[..., None] * (.8 + .4 * fine)[..., None]
    full *= (.88 + .12 * np.sin(np.arange(h) * 2 * np.pi / 3.2))[:, None, None]
    grey = full.mean(2, keepdims=True)
    m = np.clip((wear - .52) * 5, 0, .6)[..., None]
    full = full * (1 - m) + (grey * .8 + np.array([38, 33, 26])) * m
    Image.fromarray(np.clip(full, 0, 255).astype('uint8')).save(f'{OUT}/rug.png')


def wallpaper():
    N = 1024
    im = Image.new('L', (N, N), 0)
    d = ImageDraw.Draw(im)

    def motif(cx, cy, s):
        for k, (r, o) in enumerate(((150, 0), (112, 34), (78, 64))):
            for sgn in (-1, 1):
                p = [(cx + sgn * np.sin(t * np.pi) ** 1.4 * r * s * .8, cy + (t - .5) * 2 * (r + 45) * s + o * s * .4)
                     for t in np.linspace(0, 1, 60)]
                d.line(p, fill=255 - k * 55, width=int(13 * s))
        for a in np.linspace(-1.2, 1.2, 7):
            x, y = cx + np.sin(a) * 70 * s, cy - np.cos(a) * 70 * s + 30 * s
            d.ellipse([x - 17 * s, y - 17 * s, x + 17 * s, y + 17 * s], fill=230)
            d.line([(cx, cy + 60 * s), (x, y)], fill=230, width=int(8 * s))
        for sgn in (-1, 1):
            for j in range(3):
                x, y = cx + sgn * (60 + 38 * j) * s, cy + (100 - 60 * j) * s
                d.arc([x - 40 * s, y - 40 * s, x + 40 * s, y + 40 * s], 0, 300, fill=210, width=int(10 * s))
        d.ellipse([cx - 16 * s, cy + 100 * s, cx + 16 * s, cy + 160 * s], fill=240)

    for x, y in ((256, 256), (768, 768), (256, 1280), (768, -256), (1280, 256), (-256, 768)):
        motif(x, y, 1.15)
    im.filter(ImageFilter.GaussianBlur(2)).save(f'{OUT}/wall_mask.png')


def dial(path, N=1024):
    """Dial plate without hands: hands are real geometry in the scene."""
    im = Image.new('RGB', (N, N), (206, 190, 152))
    d = ImageDraw.Draw(im)
    c = N / 2
    f = ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf', N // 9)
    d.ellipse([8, 8, N - 8, N - 8], outline=(40, 28, 16), width=10)
    d.ellipse([60, 60, N - 60, N - 60], outline=(40, 28, 16), width=4)
    d.ellipse([c - 190, c - 190, c + 190, c + 190], outline=(90, 66, 36), width=4)
    for m in range(60):
        a = m * np.pi / 30
        r0, r1 = c - 60, c - (84 if m % 5 else 100)
        d.line([(c + np.sin(a) * r0, c - np.cos(a) * r0), (c + np.sin(a) * r1, c - np.cos(a) * r1)],
               fill=(30, 22, 14), width=4 if m % 5 else 11)
    for i, s in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()):
        t = Image.new('L', (320, 320), 0)
        ImageDraw.Draw(t).text((160, 160), s, font=f, fill=255, anchor='mm')
        t = t.rotate(-i * 30, resample=Image.BICUBIC)
        a, r = i * np.pi / 6, c - 172
        im.paste((26, 18, 12), (int(c + np.sin(a) * r - 160), int(c - np.cos(a) * r - 160)), t)
    a = np.asarray(im).astype(float) * (.62 + .5 * noise(N, N, 240))[..., None]
    yy, xx = np.mgrid[0:N, 0:N]
    a *= (1.05 - .35 * (np.hypot(xx - c, yy - c) / c) ** 3)[..., None]
    alpha = np.where(np.hypot(xx - c, yy - c) < c - 4, 255, 0)
    Image.fromarray(np.dstack([np.clip(a, 0, 255), alpha]).astype('uint8')).save(path)


def paper(path, lines, size, W=900, H=1100, burnt=False):
    n = noise(W, H, 200)
    a = np.ones((H, W, 3)) * np.array([205, 180, 134]) * (.72 + .42 * n)[..., None] * (.94 + .1 * noise(W, H, 4, 1))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, size)
    y = 190 if not burnt else 70
    for line in lines:
        d.text((95, y), line, font=f, fill=(44, 28, 18))
        y += int(size * 1.55)
    a = np.asarray(im).astype(float)
    a[:, W // 2 - 3:W // 2 + 3] *= .8
    for yy in (H // 3, 2 * H // 3):
        a[yy - 3:yy + 3] *= .8
        a[yy + 3:yy + 6] *= 1.08
    yy, xx = np.mgrid[0:H, 0:W]
    e = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    a *= np.clip(.5 + e / 60, .5, 1)[..., None]
    jag = noise(W, H, 60)
    alpha = np.where(e > 4 + 16 * jag, 255, 0)
    if burnt:
        edge = H * .36 + 170 * jag + 40 * np.sin(xx / 90) - yy
        alpha = np.where(edge < 0, 0, alpha)
        a *= np.clip(edge / 90, .04, 1)[..., None]
    Image.fromarray(np.dstack([np.clip(a, 0, 255), alpha]).astype('uint8'), 'RGBA').save(path)


rug()
wallpaper()
dial(f'{OUT}/dial.png')
paper(f'{OUT}/note.png', ['When the house fell silent,', 'time stopped.', '', 'The old keeper', 'never fixed the clock.'], 62)
paper(f'{OUT}/burnt.png', ['Edmund, forgive me. I have', 'locked the study and stopped', 'every clock but one. It must'], 56, burnt=True)


def blank():
    paper(f'{OUT}/blank.png', ['My dear Edmund,', '', 'the rain has not stopped', 'since they left us here', '', 'and at night I hear it', 'winding, below the floor'], 58)


def sky(W=2048, H=768):
    n = noise(W, H, 300, 6)
    yy = np.linspace(0, 1, H)[:, None]
    a = np.ones((H, W, 3)) * np.array([88, 112, 150]) * ((.25 + 1.1 * n) * (1 - .45 * yy))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(5)

    def branch(x, y, ang, length, w):
        if length < 6 or w < .6:
            return
        x2, y2 = x + np.cos(ang) * length, y - np.sin(ang) * length
        d.line([(x, y), (x2, y2)], fill=(5, 7, 10), width=max(1, int(w)))
        for _ in range(2 if length > 20 else 3):
            branch(x2, y2, ang + r.normal(0, .5), length * r.uniform(.68, .88), w * .66)

    for x in range(40, W, 110):
        branch(x + r.uniform(-30, 30), H, np.pi / 2 + r.normal(0, .12), r.uniform(90, 150), r.uniform(9, 20))
    d.rectangle([0, H - 170, W, H], fill=(5, 7, 10))
    im.filter(ImageFilter.GaussianBlur(1.5)).save(f'{OUT}/sky.png')


blank()
sky()
