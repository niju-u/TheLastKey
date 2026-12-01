"""Transparent inventory icons. usage: icons.py ASSETS GEN OUT"""
import sys
from scene import *
A, G, OUT = sys.argv[1:4]
s = Scene(A, G)
s.sc.world = bpy.data.worlds.new('w')
s.sc.world.use_nodes = True
s.sc.world.node_tree.nodes['Background'].inputs[1].default_value = .25
s.mat('brass', (.55, .36, .13), .28, 1)
s.key(Matrix.Rotation(RAD(-40), 4, 'Y') @ Matrix.Rotation(RAD(8), 4, 'X'), 'k')
n = s.plane_img((0, 0, 0), .09, .11, G + '/note.png', alpha=True, group='n')
n.rotation_euler = (0, RAD(9), RAD(14))
s.area('a', (-.25, -.35, .4), (0, 0, 0), 3.2, (1, .8, .55), .22)
s.area('b', (.35, -.2, -.1), (0, 0, 0), .8, (.6, .75, 1), .2)
s.camera((0, -.4, 0), (-.0, 0, 0), 120)
s.setup_render(512, 512, 128)
s.sc.view_settings.exposure = .5
s.sc.render.film_transparent = True
for name, g in (('brass-key', 'k'), ('note', 'n')):
    s.show('k', g == 'k'); s.show('n', g == 'n')
    s.render(f'{OUT}/icon_{name}.png')
