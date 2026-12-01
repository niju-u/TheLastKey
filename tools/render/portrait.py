"""Paints the Keeper's portrait: a lit figure render pushed through an oil-paint pass.

usage: portrait.py ASSETS GEN
"""
import sys
import math
import numpy as np
import bpy
from PIL import Image, ImageFilter, ImageDraw
from scene import Scene, RAD

A, G = sys.argv[1], sys.argv[2]
s = Scene(A, G)
s.sc.world = bpy.data.worlds.new('w')
s.sc.world.use_nodes = True
s.sc.world.node_tree.nodes['Background'].inputs[1].default_value = .02
e, o = s.prop('marble_bust_01', (0, 0, 0), 22, 1)
s.tint_prop('marble_bust_01', (.8, .62, .48))
for m in bpy.data.materials:
    for n in (m.node_tree.nodes if m.use_nodes else ()):
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Specular IOR Level'].default_value = .05
coat = s.mat('coat', (.004, .0035, .003), .95)
shirt = s.mat('shirt', (.5, .46, .38), .8)
s.ball((0, .06, .0), .3, coat, .78)                 # shoulders of a dark frock coat
for sx in (-1, 1):
    s.ball((sx * .2, .07, -.02), .17, coat, .95)
s.ball((.03, -.085, .175), .034, shirt, 1.1)
s.area('key', (-.9, -1.0, 1.1), (0, 0, .35), 14, (1, .72, .42), .4)
s.area('rim', (.9, .7, .7), (0, 0, .35), 4, (.7, .6, .5), .3)
s.camera((0, -1.7, .36), (.01, 0, .33), 105)
s.setup_render(900, 1120, 128)
s.sc.view_settings.exposure = 1.1
s.sc.render.film_transparent = True
s.render(G + '/p_raw.png')
im = Image.open(G + '/p_raw.png').convert('RGBA')
W, H = im.size
rng = np.random.default_rng(2)
small = rng.random((9, 7))
n = np.asarray(Image.fromarray((small * 255).astype('uint8')).resize((W, H), Image.BICUBIC)) / 255
yy, xx = np.mgrid[0:H, 0:W]
v = np.clip(1.15 - np.hypot((xx - W * .42) / W, (yy - H * .38) / H) * 1.6, .1, 1)
bg = np.ones((H, W, 3)) * np.array([66, 48, 30]) * (v * (.55 + .5 * n))[..., None]
a = np.asarray(im).astype(float)
al = a[..., 3:] / 255
p = Image.fromarray(np.clip(a[..., :3] * al + bg * (1 - al), 0, 255).astype('uint8'))
p = p.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.ModeFilter(9)).filter(ImageFilter.SMOOTH)
a = np.asarray(p).astype(float)
st = rng.normal(0, 1, (H, W))
st = np.asarray(Image.fromarray((np.clip(st * 40 + 128, 0, 255)).astype('uint8')).filter(ImageFilter.BoxBlur(2))).astype(float) - 128
a += st[..., None] * .55
hair = np.clip((390 - yy + .25 * np.abs(xx - 400)) / 60, 0, 1) * al[..., 0]
hair = np.asarray(Image.fromarray((hair * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(9))) / 255
a *= (1 - .78 * hair)[..., None]
a *= np.array([1.02, .93, .74])
out = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
d = ImageDraw.Draw(out, 'RGBA')                      # craquelure
for _ in range(420):
    x, y, t = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0, 6.28)
    pts = [(x, y)]
    for _ in range(rng.integers(3, 12)):
        t += rng.normal(0, .5)
        x, y = x + math.cos(t) * 11, y + math.sin(t) * 11
        pts.append((x, y))
    d.line(pts, fill=(8, 6, 4, 80), width=1)
# someone has gouged out the eyes
for cx, cy in ((432, 425), (535, 440)):
    for _ in range(34):
        t, L = rng.normal(.35, .5), rng.uniform(22, 62)
        x, y = cx + rng.normal(0, 13), cy + rng.normal(0, 8)
        q = (x - math.cos(t) * L, y - math.sin(t) * L, x + math.cos(t) * L, y + math.sin(t) * L)
        d.line(q, fill=(14, 9, 6, 235), width=int(rng.integers(3, 8)))
        if rng.random() < .4:
            d.line([q[0] + 2, q[1] + 3, q[2] + 2, q[3] + 3], fill=(120, 96, 62, 130), width=1)
out.save(G + '/portrait.png')
