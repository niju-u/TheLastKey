"""Renders every image the game uses.

usage: render.py ASSETS GEN OUT [job,job,...] [--draft]
"""
import os
import sys
from scene import *

A, G, OUT = sys.argv[1:4]
ONLY = sys.argv[4].split(',') if len(sys.argv) > 4 and not sys.argv[4].startswith('-') else None
DRAFT = '--draft' in sys.argv
os.makedirs(OUT, exist_ok=True)
s = Scene(A, G)
s.build()
C = s.clock_M
want = lambda n: ONLY is None or n in ONLY


def local(x, y, z):
    return tuple(C @ Vector((x, s.clock_yf + y, z)))


# room plates: one per light mode, plus one per changed object state
PLATES = {'room': {}, 'rug': {'rug': True}, 'clock': {'clock': True}, 'door': {'door': True}}
for pname, st in PLATES.items():
    if not want('plate_' + pname):
        continue
    s.state(**st)
    s.main_camera()
    s.setup_render(*((1280, 720, 48) if DRAFT else (2560, 1440, 420)))
    for mode in ('base',) if DRAFT else ('base', 'dim', 'flash'):
        s.light_mode(mode)
        s.render(f'{OUT}/plate_{pname}_{mode}.png')
s.light_mode('base')
if want('plate_flash'):
    s.state()
    s.main_camera()
    s.setup_render(1280, 720, 48)
    s.light_mode('flash')
    s.render(f'{OUT}/plate_flash.jpg')
    s.light_mode('base')

F = FIRE_X
kx, ky = -1.33, 4.36
# name: (state, camera position, look-at, lens, exposure)
SHOTS = {
    'clock': ({}, local(.28, -1.75, 1.42), local(0, 0, 1.36), 42, 1.8),
    'clock-locked': ({}, local(.2, -.75, 1.1), local(0, 0, 1.05), 50, 1.9),
    'clock-open': ({'clock': True}, local(.1, -.62, 1.06), local(-.015, 0, 1.03), 55, 2.0),
    'carpet': ({}, (-.9, 2.6, 1.0), (-1.0, 3.9, 0), 32, 1.3),
    'carpet-key': ({'rug': True, 'key': True}, (kx + .16, ky - .36, .36), (kx + .0, ky + .0, .02), 48, 1.9),
    'carpet-folded': ({'rug': True}, (kx + .16, ky - .36, .36), (kx + .0, ky + .0, .02), 48, 1.9),
    'portrait': ({}, (F + .22, 3.7, 1.95), (F, BACK, 2.12), 44, 1.1),
    'sofa': ({}, (.35, 2.0, 1.2), (1.75, 2.9, .4), 34, 1.8),
    'sofa-note': ({'note': True}, (1.2, 2.3, .95), (1.7, 2.8, .48), 45, 1.9),
    'fireplace': ({}, (F + .25, 3.5, .95), (F, BACK, .42), 40, .1),
    'table': ({}, (2.25, 3.2, 1.45), (2.72, 4.45, .98), 46, .8),
    'door': ({}, (1.45, 3.6, 1.35), (1.62, BACK, 1.2), 34, 1.3),
    'lock': ({}, (1.5, 4.5, 1.12), (1.33, BACK, 1.04), 48, 1.7),
    'window': ({}, (-1.5, 2.75, 1.5), (LEFT, 3.75, 1.5), 38, 1.7),
    'study': ({'door': True}, (1.5, 3.95, 1.5), (1.5, BACK + 2, 1.25), 34, 1.2),
}
for name, (st, loc, look, lens, ev) in SHOTS.items():
    if not want(name):
        continue
    st = dict(st)
    key, note = st.pop('key', False), st.pop('note', False)
    s.state(**st)
    if 'tempkey' not in s.groups:
        s.key(Matrix.Translation((kx, ky, .006)) @ Matrix.Rotation(RAD(35), 4, 'Z') @ Matrix.Rotation(RAD(90), 4, 'X'), 'tempkey')
        n = s.plane_img((0, 0, 0), .13, .16, f'{G}/note.png', flat=True, alpha=True, group='tempnote')
        n.location, n.rotation_euler = (1.66, 2.78, .52), (RAD(28), RAD(12), RAD(-50))
    s.show('tempkey', key)
    s.show('tempnote', note)
    s.camera(loc, look, lens)
    s.setup_render(*((640, 480, 40) if DRAFT else (1440, 1080, 320)))
    s.sc.view_settings.exposure = ev
    s.air.hide_render = True
    s.render(f'{OUT}/{name}.jpg')
    s.air.hide_render = False
