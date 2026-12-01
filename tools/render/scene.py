"""Builds the Living Room in Blender (bpy). Imported by render.py.

Units are metres. The camera looks along +Y; the back wall is at y = BACK.
"""
import math
import os
import bpy
from mathutils import Vector, Matrix

BACK, LEFT, RIGHT, FRONT, TOP = 5.2, -3.2, 3.2, -2.2, 3.5
DOOR_X0, DOOR_X1, DOOR_H = 1.22, 2.18, 2.2
FIRE_X, FIRE_W, FIRE_H = -0.35, 0.5, 0.95      # centre, half width, height
RAD = math.radians


class Scene:
    def __init__(self, assets, gen):
        self.A, self.G = assets, gen
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.use_scripts_auto_execute = False
        self.sc = bpy.context.scene
        self.mats, self.lights, self.groups = {}, {}, {}

    # ---------------------------------------------------------------- helpers
    def link(self, o, group=None):
        self.sc.collection.objects.link(o)
        if group:
            self.groups.setdefault(group, []).append(o)
        return o

    def img(self, path):
        return bpy.data.images.load(path, check_existing=True)

    def mat(self, name, color=(.5, .5, .5), rough=.6, metal=0, emit=None, strength=1):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*color, 1)
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if emit:
            b.inputs['Emission Color'].default_value = (*emit, 1)
            b.inputs['Emission Strength'].default_value = strength
        self.mats[name] = m
        return m

    def tex_mat(self, name, tex, scale=1, tint=(1, 1, 1), rough=None, bump=.3, rot=(0, 0, 0), coat=0, uv=False):
        """Photo-scanned texture, box-projected in world space so no unwrapping is needed."""
        m = self.mat(name)
        nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
        N, L = nt.nodes.new, nt.links.new
        tc, mp = N('ShaderNodeTexCoord'), N('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / scale,) * 3
        mp.inputs['Rotation'].default_value = rot
        L(tc.outputs['UV' if uv else 'Object'], mp.inputs[0])

        def tnode(kind, colorspace):
            t = N('ShaderNodeTexImage')
            p = f'{self.A}/tex/{tex}_{kind}.jpg'
            t.image = self.img(p)
            t.image.colorspace_settings.name = colorspace
            if not uv:
                t.projection, t.projection_blend = 'BOX', .2
            L(mp.outputs[0], t.inputs[0])
            return t
        d = tnode('Diffuse', 'sRGB')
        mix = N('ShaderNodeMix')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        L(d.outputs[0], mix.inputs['A'])
        mix.inputs['B'].default_value = (*tint, 1)
        L(mix.outputs['Result'], b.inputs['Base Color'])
        if rough is not None:
            b.inputs['Roughness'].default_value = rough
        elif os.path.exists(f'{self.A}/tex/{tex}_Rough.jpg'):
            L(tnode('Rough', 'Non-Color').outputs[0], b.inputs['Roughness'])
        bp = N('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = .01
        L(d.outputs[0], bp.inputs['Height'])
        L(bp.outputs[0], b.inputs['Normal'])
        b.inputs['Coat Weight'].default_value = coat
        return m

    def mesh(self, name, verts, faces, mat, uvs=None, smooth=False, group=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.materials.append(mat)
        if uvs:
            lay = me.uv_layers.new()
            for lp in me.loops:
                lay.data[lp.index].uv = uvs[lp.vertex_index]
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        return self.link(bpy.data.objects.new(name, me), group)

    def box(self, x0, x1, y0, y1, z0, z1, mat, bevel=.004, name='box', group=None):
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        o = self.mesh(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, group=group)
        if bevel:
            b = o.modifiers.new('b', 'BEVEL')
            b.width, b.segments = bevel, 2
        return o

    def cyl(self, p, q, r, mat, seg=24, group=None, r2=None):
        p, q = Vector(p), Vector(q)
        ax = (q - p).normalized()
        u = ax.orthogonal().normalized()
        w = ax.cross(u)
        r2 = r if r2 is None else r2
        v, f = [], []
        for i in range(seg):
            t = i * 2 * math.pi / seg
            k = u * math.cos(t) + w * math.sin(t)
            v += [p + k * r, q + k * r2]
        for i in range(seg):
            j = (i + 1) % seg
            f.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
        f += [tuple(range(0, 2 * seg, 2))[::-1], tuple(range(1, 2 * seg, 2))]
        o = self.mesh('cyl', v, f, mat, smooth=False, group=group)
        for pl in o.data.polygons:
            pl.use_smooth = len(pl.vertices) == 4
        return o

    def torus(self, c, R, r, mat, axis='Y', group=None):
        v, f, n, m = [], [], 48, 12
        for i in range(n):
            a = i * 2 * math.pi / n
            for j in range(m):
                b = j * 2 * math.pi / m
                x, y, z = (R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a)
                v.append(Vector(c) + Vector((x, y, z) if axis == 'Y' else (x, z, y)))
                f.append((i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m))
        return self.mesh('torus', v, f, mat, smooth=True, group=group)

    def ball(self, c, r, mat, sz=1, group=None):
        v, f, n, m = [], [], 24, 14
        for i in range(m + 1):
            p = i * math.pi / m
            for j in range(n):
                t = j * 2 * math.pi / n
                v.append((c[0] + r * math.sin(p) * math.cos(t), c[1] + r * math.sin(p) * math.sin(t), c[2] + r * sz * math.cos(p)))
                if i < m:
                    f.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
        return self.mesh('ball', v, f, mat, smooth=True, group=group)

    def plane_img(self, c, w, h, path, mat_rough=.7, group=None, flat=False, alpha=False):
        """Textured card facing -Y (or lying on the floor when flat)."""
        key = 'img_' + os.path.basename(path)
        m = self.mats.get(key)
        if not m:
            m = self.mat(key, rough=mat_rough)
            nt = m.node_tree
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image = self.img(path)
            b = nt.nodes['Principled BSDF']
            nt.links.new(t.outputs[0], b.inputs['Base Color'])
            if alpha:
                nt.links.new(t.outputs[1], b.inputs['Alpha'])
        x, y, z = c
        if flat:
            v = [(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)]
        else:
            v = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
        return self.mesh('card', v, [(0, 1, 2, 3)], m, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], group=group)

    def prop(self, name, loc, rot=0, scale=1, only=None, skip=(), group=None):
        """Append a Poly Haven model under one empty so it can be placed as a unit."""
        f = f'{self.A}/models/{name}/{name}.blend'
        with bpy.data.libraries.load(f) as (a, b):
            b.objects = [o for o in a.objects if not o.startswith('wdg') and 'stash' not in o]
        e = self.link(bpy.data.objects.new('E_' + name, None))
        objs = {}
        for o in b.objects:
            if o.type not in ('MESH', 'ARMATURE') or (only and o.name.split('.')[0] not in only and o.type == 'MESH') \
                    or any(s in o.name for s in skip):
                continue
            self.link(o, group)
            objs[o.name.split('.')[0]] = o
        bpy.context.view_layer.update()
        for o in objs.values():
            if not o.parent or o.parent not in objs.values():
                w = o.matrix_world.copy()
                o.parent = e
                o.matrix_parent_inverse = Matrix()
                o.matrix_world = w
        e.location, e.rotation_euler, e.scale = loc, (0, 0, RAD(rot)), (scale,) * 3
        bpy.context.view_layer.update()
        return e, objs

    def area(self, name, loc, target, power, color, sx, sy=None):
        l = bpy.data.lights.new(name, 'AREA')
        l.energy, l.color, l.shape, l.size, l.size_y = power, color, 'RECTANGLE', sx, sy or sx
        o = self.link(bpy.data.objects.new(name, l))
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        o.visible_camera = o.visible_transmission = False
        self.lights[name] = (l, power)
        return o

    def point(self, name, loc, power, color, r=.02):
        l = bpy.data.lights.new(name, 'POINT')
        l.energy, l.color, l.shadow_soft_size = power, color, r
        o = self.link(bpy.data.objects.new(name, l))
        o.location = loc
        self.lights[name] = (l, power)
        return o

    def show(self, group, on):
        for o in self.groups.get(group, []):
            o.hide_render = not on

    def tint_prop(self, mat_name, color, fac=1.0, rough=None):
        """Multiply a library material's colour, e.g. re-upholster a chair."""
        for m in bpy.data.materials:
            if m.name.split('.')[0] != mat_name or not m.use_nodes:
                continue
            nt = m.node_tree
            b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b or not b.inputs['Base Color'].links:
                continue
            src = b.inputs['Base Color'].links[0].from_socket
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
            mix.inputs['Factor'].default_value = fac
            nt.links.new(src, mix.inputs['A'])
            mix.inputs['B'].default_value = (*color, 1)
            nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])

    # ------------------------------------------------------------------- room
    def materials(self):
        self.tex_mat('floor', 'old_wood_floor', 2.0, (.62, .5, .42), bump=.6, rot=(0, 0, RAD(90)), coat=.12)
        self.tex_mat('wood', 'black_walnut_veneer_01', 1.2, (.17, .095, .055), rough=.38, bump=.15, coat=.2)
        self.tex_mat('woodv', 'black_walnut_veneer_01', 1.2, (.15, .085, .05), rough=.42, bump=.15, rot=(0, RAD(90), 0), coat=.2)
        self.tex_mat('plaster', 'worn_plaster_wall', 2.4, (.42, .38, .32), bump=.4)
        self.tex_mat('marble', 'worn_plaster_wall', 3, (.2, .19, .185), rough=.3, bump=.05, coat=.3)
        self.tex_mat('brick', 'dark_brick_wall', 1.1, (.3, .22, .18), bump=1)
        self.tex_mat('curtain', 'velour_velvet', .7, (.11, .052, .04), rough=.9, bump=.2)
        self.tex_mat('lace', 'rough_linen', .5, (.3, .28, .25), rough=.9)
        self.mat('brass', (.5, .33, .12), .32, 1)
        self.mat('darkbrass', (.2, .125, .05), .42, 1)
        self.mat('iron', (.03, .028, .026), .55, .8)
        self.mat('soot', (.012, .011, .01), .95)
        self.mat('ash', (.1, .095, .09), 1)
        self.mat('blacksteel', (.02, .02, .02), .4, 1)
        self.mat('ivory', (.55, .46, .3), .4)
        g = self.mat('glass', (.9, .95, 1), .08)
        gb = g.node_tree.nodes['Principled BSDF']
        gb.inputs['Transmission Weight'].default_value = 1
        gb.inputs['IOR'].default_value = 1.1
        # rain on the panes: streaky bump
        N, L = g.node_tree.nodes.new, g.node_tree.links.new
        tc, mp, no, bu = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexNoise'), N('ShaderNodeBump')
        mp.inputs['Scale'].default_value = (1, 70, 14)
        L(tc.outputs['Object'], mp.inputs[0])
        L(mp.outputs[0], no.inputs['Vector'])
        L(no.outputs[0], bu.inputs['Height'])
        bu.inputs['Strength'].default_value = .5
        L(bu.outputs[0], gb.inputs['Normal'])

        # wallpaper: damask mask over aged plaster
        m = self.tex_mat('paper', 'worn_plaster_wall', 2.6, (.15, .15, .125), rough=.55, bump=.25)
        nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
        N, L = nt.nodes.new, nt.links.new
        base = b.inputs['Base Color'].links[0].from_socket
        tc, mp, t = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexImage')
        t.image = self.img(f'{self.G}/wall_mask.png')
        t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'
        mp.inputs['Scale'].default_value = (1 / .62,) * 3
        L(tc.outputs['Object'], mp.inputs[0])
        L(mp.outputs[0], t.inputs[0])
        mix = N('ShaderNodeMix')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        L(t.outputs[0], mix.inputs['Factor'])
        L(base, mix.inputs['A'])
        mix.inputs['B'].default_value = (4.6, 3.5, 2.0, 1)
        L(mix.outputs['Result'], b.inputs['Base Color'])

    def shell(self):
        M = self.mats
        paper, wood, woodv = M['paper'], M['wood'], M['woodv']
        self.box(LEFT - 1, RIGHT + 1, FRONT, BACK + 4, -.1, 0, M['floor'], 0)
        self.box(LEFT - .2, RIGHT + .2, FRONT, BACK + .2, TOP, TOP + .1, M['plaster'], 0)
        # back wall, with holes for the fireplace and door
        T = BACK + .16
        fx0, fx1 = FIRE_X - FIRE_W, FIRE_X + FIRE_W
        for x0, x1, z0, z1 in ((LEFT, fx0, 0, TOP), (fx0, fx1, FIRE_H, TOP), (fx1, DOOR_X0, 0, TOP), (DOOR_X0, DOOR_X1, DOOR_H, TOP), (DOOR_X1, RIGHT, 0, TOP)):
            self.box(x0, x1, BACK, T, z0, z1, paper, 0)
        self.box(RIGHT, RIGHT + .2, FRONT, T, 0, TOP, paper, 0)
        self.box(LEFT, RIGHT, FRONT - .1, FRONT, 0, TOP, paper, 0)
        # left wall with two windows
        self.windows = ((1.55, 2.55), (3.3, 4.3))
        W0, W1, WZ0, WZ1 = LEFT - .25, LEFT, .5, 2.95
        ys = [FRONT, *[y for w in self.windows for y in w], T]
        for i in range(0, 6, 2):
            self.box(W0, W1, ys[i], ys[i + 1], 0, TOP, paper, 0)
        for y0, y1 in self.windows:
            self.box(W0, W1, y0, y1, 0, WZ0, paper, 0)
            self.box(W0, W1, y0, y1, WZ1, TOP, paper, 0)
            self.box(W0, W1 + .09, y0 - .08, y1 + .08, WZ0 - .04, WZ0 + .02, wood)
            for a, b, c, d in ((y0 - .1, y0, WZ0, WZ1 + .1), (y1, y1 + .1, WZ0, WZ1 + .1), (y0 - .14, y1 + .14, WZ1, WZ1 + .14)):
                self.box(W1 - .02, W1 + .035, a, b, c, d, woodv)
            gx = LEFT - .15
            for k in range(5):
                y = y0 + (y1 - y0) * k / 4
                w = .035 if k in (0, 2, 4) else .014
                self.box(gx - .02, gx + .02, y - w, y + w, WZ0, WZ1, woodv, .003)
            for k in range(7):
                z = WZ0 + (WZ1 - WZ0) * k / 6
                w = .035 if k in (0, 3, 6) else .013
                self.box(gx - .02, gx + .02, y0, y1, z - w, z + w, woodv, .003)
            self.mesh('pane', [(gx, y0, WZ0), (gx, y1, WZ0), (gx, y1, WZ1), (gx, y0, WZ1)], [(0, 1, 2, 3)], M['glass']).visible_shadow = False
            self.curtain(y0, y1)
        # wainscot, rails, crown
        def wains(x0, x1, along='x', side=0):
            L = x1 - x0
            n = max(1, round(L / .55))
            put = (lambda a, b, d, z0, z1, m: self.box(a, b, BACK - d, BACK, z0, z1, m)) if along == 'x' else \
                  (lambda a, b, d, z0, z1, m: self.box(*(sorted((side, side - d if side > 0 else side + d))), a, b, z0, z1, m))
            put(x0, x1, .012, 0, .95, woodv)
            put(x0, x1, .035, 0, .2, wood)
            put(x0, x1, .05, 0, .03, wood)
            put(x0, x1, .05, .95, .99, wood)
            put(x0, x1, .03, .88, .95, wood)
            for k in range(n + 1):
                c = x0 + L * k / n
                put(max(x0, c - .045), min(x1, c + .045), .028, .2, .88, woodv)
            for k in range(n):
                a, b = x0 + L * k / n + .09, x0 + L * (k + 1) / n - .09
                if b - a > .05:
                    put(a, b, .022, .28, .8, woodv)
        wains(LEFT, fx0 - .3)
        wains(fx1 + .3, DOOR_X0 - .14)
        wains(DOOR_X1 + .14, RIGHT)
        wains(FRONT, BACK, 'y', RIGHT)
        wains(ys[0], ys[1] - .1, 'y', LEFT)
        wains(ys[2] + .1, ys[3] - .1, 'y', LEFT)
        wains(ys[4] + .1, BACK, 'y', LEFT)
        for y0, y1 in self.windows:
            self.box(LEFT, LEFT + .035, y0 - .1, y1 + .1, 0, .2, wood)
        for d, z in ((.16, 0), (.11, .05), (.06, .1), (.03, .17)):
            self.box(LEFT, RIGHT, BACK - d, BACK, TOP - z - .06, TOP - z, wood)
            self.box(RIGHT - d, RIGHT, FRONT, BACK, TOP - z - .06, TOP - z, wood)
            self.box(LEFT, LEFT + d, FRONT, BACK, TOP - z - .06, TOP - z, wood)
        for x in (-1.6, 0, 1.6):
            self.box(x - .07, x + .07, FRONT, BACK, TOP - .13, TOP, wood)
        for y in (0, 1.8, 3.6):
            self.box(LEFT, RIGHT, y - .07, y + .07, TOP - .13, TOP, wood)

    def curtain(self, y0, y1):
        yc = (y0 + y1) / 2
        self.cyl((LEFT + .14, y0 - .3, 3.12), (LEFT + .14, y1 + .3, 3.12), .02, self.mats['darkbrass'])
        self.ball((LEFT + .14, y0 - .32, 3.12), .04, self.mats['darkbrass'])
        self.ball((LEFT + .14, y1 + .32, 3.12), .04, self.mats['darkbrass'])
        for sgn, edge in ((-1, y0 - .24), (1, y1 + .24)):
            v, f, nu, nz = [], [], 130, 70
            for j in range(nz + 1):
                z = .02 + 3.1 * j / nz
                # gathered at the tie-back, spread at rod and floor
                pinch = math.exp(-((z - 1.05) / .33) ** 2)
                top = max(0, (z - 1.05) / 2.05)
                w = (.2 + .36 * top ** .7 + (.12 if z < 1.05 else 0) * min(1, (1.05 - z) / .6)) * (1 - .45 * pinch)
                for i in range(nu + 1):
                    u = i / nu
                    ph = u * 15 * math.pi
                    amp = .045 * (1 - .5 * pinch) * (1 + .4 * math.sin(u * 7 + z * 1.3))
                    y = edge - sgn * u * w
                    x = LEFT + .14 + amp * math.sin(ph + .5 * math.sin(z * 2 + u * 4)) + .02 * math.sin(z * 3 + u * 9) - .02 * pinch
                    v.append((x, y, z + (.02 * math.sin(u * 20) if j == 0 else 0)))
            for j in range(nz):
                for i in range(nu):
                    a = j * (nu + 1) + i
                    f.append((a, a + 1, a + nu + 2, a + nu + 1))
            self.mesh('curtain', v, f, self.mats['curtain'], smooth=True)
            self.cyl((LEFT + .05, edge, 1.12), (LEFT + .2, edge - sgn * .22, 1.02), .018, self.mats['darkbrass'])
        # limp lace behind
        v, f, nu, nz = [], [], 120, 8
        for j in range(nz + 1):
            for i in range(nu + 1):
                u = i / nu
                v.append((LEFT + .02 + .015 * math.sin(u * 60), y0 + (y1 - y0) * u, 2.3 + .65 * j / nz - .12 * math.sin(u * math.pi) * (1 - j / nz)))
        for j in range(nz):
            for i in range(nu):
                a = j * (nu + 1) + i
                f.append((a, a + 1, a + nu + 2, a + nu + 1))
        self.mesh('lace', v, f, self.mats['curtain'], smooth=True)

    def fireplace(self):
        M = self.mats
        mar = M['marble']
        x, w, h = FIRE_X, FIRE_W, FIRE_H
        # firebox
        self.box(x - w, x + w, BACK + .5, BACK + .6, 0, 1.6, M['brick'], 0)
        self.box(x - w - .1, x - w, BACK, BACK + .6, 0, 1.6, M['brick'], 0)
        self.box(x + w, x + w + .1, BACK, BACK + .6, 0, 1.6, M['brick'], 0)
        self.box(x - w, x + w, BACK + .05, BACK + .6, 1.35, 1.6, M['soot'], 0)
        self.box(x - w - .5, x + w + .5, BACK - .5, BACK + .6, 0, .045, mar, .008)
        for s in (-1, 1):
            a, b = sorted((x + s * w, x + s * (w + .3)))
            self.box(a, b, BACK - .1, BACK + .02, .045, 1.28, mar, .006)
            self.box(a - .02, b + .02, BACK - .17, BACK, .045, .24, mar, .008)
            self.box(a + .04, b - .04, BACK - .13, BACK, .3, .98, mar, .006)
            for k in range(4):
                c = a + .075 + k * .05
                self.cyl((c, BACK - .132, .34), (c, BACK - .132, .94), .016, mar)
            self.box(a - .02, b + .02, BACK - .17, BACK, 1.02, 1.07, mar, .008)
            self.torus(((a + b) / 2, BACK - .12, 1.17), .06, .016, mar)
            self.ball(((a + b) / 2, BACK - .11, 1.17), .032, mar)
        self.box(x - w, x + w, BACK - .1, BACK + .06, h, 1.28, mar, .006)
        self.box(x - w + .06, x + w - .06, BACK - .12, BACK, h + .07, 1.22, mar, .01)
        for k in range(-3, 4):
            self.torus((x + k * .115, BACK - .12, 1.115), .045, .009, mar)
        for d, z, g in ((.16, 1.28, .33), (.22, 1.315, .37), (.31, 1.35, .43)):
            self.box(x - w - g, x + w + g, BACK - d, BACK, z, z + .04, mar, .008)
        # overmantel panel that frames the portrait
        for a, b, d in ((-.62, -.5, .06), (.5, .62, .06)):
            self.box(x + a, x + b, BACK - d, BACK, 1.39, 3.1, M['woodv'])
            self.box(x + a - .02, x + b + .02, BACK - d - .03, BACK, 1.39, 1.5, M['wood'])
            self.box(x + a - .02, x + b + .02, BACK - d - .03, BACK, 2.98, 3.1, M['wood'])
        self.box(x - .5, x + .5, BACK - .025, BACK, 1.39, 3.1, M['woodv'])
        for d, z in ((.1, 3.1), (.14, 3.14), (.2, 3.18)):
            self.box(x - .62 - d / 2, x + .62 + d / 2, BACK - d, BACK, z, z + .05, M['wood'])
        # grate, charred logs, embers
        for k in range(9):
            a = x - .32 + k * .08
            self.cyl((a, BACK + .02, .1), (a, BACK + .02, .27), .009, M['iron'])
        for z in (.12, .26):
            self.cyl((x - .36, BACK + .02, z), (x + .36, BACK + .02, z), .011, M['iron'])
        for s in (-1, 1):
            self.cyl((x + s * .36, BACK + .0, .045), (x + s * .36, BACK + .0, .42), .015, M['iron'])
            self.ball((x + s * .36, BACK + .0, .45), .035, M['darkbrass'])
        em = self.mat('ember', (.02, .01, .008), 1)
        nt, b = em.node_tree, em.node_tree.nodes['Principled BSDF']
        N, L = nt.nodes.new, nt.links.new
        no, ra = N('ShaderNodeTexNoise'), N('ShaderNodeValToRGB')
        no.inputs['Scale'].default_value = 22
        no.inputs['Detail'].default_value = 6
        tc = N('ShaderNodeTexCoord')
        L(tc.outputs['Object'], no.inputs['Vector'])
        ra.color_ramp.elements[0].position = .5
        ra.color_ramp.elements[0].color = (0, 0, 0, 1)
        ra.color_ramp.elements[1].position = .72
        ra.color_ramp.elements[1].color = (1, .3, .03, 1)
        k = ra.color_ramp.elements.new(.6)
        k.color = (.5, .04, .004, 1)
        L(no.outputs[0], ra.inputs[0])
        L(ra.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 5
        self.ember = b
        import random
        r = random.Random(4)
        for _ in range(130):
            q = r.uniform(.016, .042)
            self.ball((x + r.gauss(0, .15), BACK + .22 + r.gauss(0, .07), .07 + abs(r.gauss(0, .035))), q, em, .7)
        for _ in range(70):
            self.ball((x + r.uniform(-.42, .42), BACK + r.uniform(.05, .42), .045), r.uniform(.02, .06), M['ash'], .5)
        for p, q, rr in (((x - .34, BACK + .16, .15), (x + .26, BACK + .28, .2), .055), ((x - .2, BACK + .3, .16), (x + .35, BACK + .16, .24), .05),
                         ((x - .1, BACK + .12, .27), (x + .18, BACK + .34, .3), .04)):
            self.cyl(p, q, rr, em, 12, r2=rr * .8)
        self.plane_img((x + .14, BACK - .16, .052), .2, .25, f'{self.G}/burnt.png', group='burnt', flat=True, alpha=True)

    def door(self):
        """Panelled door, hinged on its right edge; the lock is four brass wheels."""
        M = self.mats
        x0, x1, h = DOOR_X0, DOOR_X1, DOOR_H
        for a, b, z0, z1, d in ((x0 - .14, x0, 0, h + .02, .05), (x1, x1 + .14, 0, h + .02, .05), (x0 - .16, x1 + .16, h, h + .14, .06),
                                (x0 - .2, x1 + .2, h + .14, h + .19, .11), (x0 - .06, x1 + .06, h + .19, h + .36, .04), (x0 - .1, x1 + .1, h + .36, h + .41, .09)):
            self.box(a, b, BACK - d, BACK + .16, z0, z1, M['woodv'])
        for s in (x0 - .14, x1):
            for k in (.03, .07, .11):
                self.cyl((s + k, BACK - .052, .25), (s + k, BACK - .052, h - .05), .012, M['woodv'])
            self.box(s - .01, s + .15, BACK - .075, BACK, 0, .24, M['wood'])
        g = 'doorparts'
        y = BACK + .03
        W = x1 - x0
        w, wv, br, db = M['wood'], M['woodv'], M['brass'], M['darkbrass']
        # built relative to the hinge at (0,0): door spans x in [-W, 0]
        self.box(-W + .004, -.004, .014, .05, .005, h - .004, wv, .002, group=g)
        for a, b in ((-W + .004, -W + .13), (-.13, -.004), (-W / 2 - .05, -W / 2 + .05)):
            self.box(a, b, 0, .02, .005, h - .004, wv, group=g)
        for a, b in ((.005, .24), (.82, 1.06), (1.6, 1.7), (h - .14, h - .004)):
            self.box(-W + .004, -.004, .001, .02, a, b, w, group=g)
        for a, b in ((-W + .16, -W / 2 - .08), (-W / 2 + .08, -.16)):
            for c, d in ((.27, .79), (1.09, 1.57), (1.73, h - .17)):
                self.box(a, b, .004, .03, c, d, wv, .012, group=g)
        # lock plate on the latch side
        c = -W + .105
        self.box(c - .07, c + .07, -.012, .004, .78, 1.24, db, .006, group=g)
        self.box(c - .058, c + .058, -.018, 0, .985, 1.225, M['blacksteel'], .004, group=g)
        for k in range(4):
            z = 1.195 - k * .06
            self.cyl((c - .04, -.02, z), (c + .04, -.02, z), .026, br, 32, group=g)
            for j in range(10):
                t = j * .628
                self.cyl((c - .041, -.02 + .026 * math.cos(t), z + .026 * math.sin(t)), (c + .041, -.02 + .026 * math.cos(t), z + .026 * math.sin(t)), .003, db, 8, group=g)
        self.cyl((c, -.0, .88), (c, -.06, .88), .014, br, group=g)
        self.cyl((c - .015, -.06, .88), (c + .13, -.06, .875), .013, br, group=g, r2=.009)
        self.ball((c + .135, -.06, .875), .016, br, group=g)
        self.torus((c, -.015, .88), .03, .006, br, group=g)
        for z in (.3, 1.9):
            self.cyl((-.005, -.008, z), (-.005, -.008, z + .12), .012, db, group=g)
        p = self.link(bpy.data.objects.new('hinge', None))
        for o in self.groups[g]:
            o.parent = p
        p.location = (x1, y, 0)
        self.hinge = p
        # the Study beyond: shelves, a desk and one candle
        S = [(-.4, 4.4)]
        for a, b in S:
            self.box(a, b, BACK + 3, BACK + 3.1, 0, TOP, M['paper'], 0)
            self.box(a, b, BACK + .6, BACK + 3.1, TOP, TOP + .1, M['plaster'], 0)
        self.box(-.5, -.4, BACK + .6, BACK + 3, 0, TOP, M['paper'], 0)
        self.box(4.4, 4.5, BACK + .16, BACK + 3, 0, TOP, M['paper'], 0)

    def study_props(self):
        self.prop('wooden_bookshelf_worn', (1.75, BACK + 2.68, 0), 0, 1.0)
        self.prop('wooden_bookshelf_worn', (.3, BACK + 2.68, 0), 0, 1.0)
        for z, dx in ((.17, 0), (.5, .1), (.83, -.05), (1.17, 0), (1.5, .12)):
            for x in (1.3, .0):
                e, _ = self.prop('book_encyclopedia_set_01', (x + dx - .1, BACK + 2.6, z), 0, 1.0)
        self.tint_prop('book_encyclopedia_set_01_cover', (.3, .13, .07))
        self.prop('ClassicConsole_01', (1.95, BACK + 1.6, 0), 0, .85)
        self.prop('brass_candleholders', (2.05 + .0, BACK + 1.6, .81), 0, .8, only=('brass_candleholder_02',))
        self.area('study2', (1.2, BACK + .9, 3.2), (1.2, BACK + 2.6, 1.2), 0, (1, .6, .3), 1.5)
        self.point('study', (2.05, BACK + 1.6, 1.22), 16, (1, .52, .18), .03)

    def clock(self):
        M = self.mats
        loc, s = (-1.98, 4.72, 0), 1.14
        e, o = self.prop('vintage_grandfather_clock_01', loc, 14, s, skip=('Hand',))
        self.clock_e = e
        self.tint_prop('vintage_grandfather_clock_01', (.5, .36, .28))
        R = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(RAD(14), 4, 'Z') @ Matrix.Scale(s, 4)
        hit, p, *_ = self.sc.ray_cast(bpy.context.evaluated_depsgraph_get(), R @ Vector((.03, -2.5, 1.0)), (R.to_3x3() @ Vector((0, 1, 0))).normalized())
        yf = (R.inverted() @ p).y if hit else -.14
        print('clock front', hit, yf)
        g = 'clockbits'
        z0, z1, w, d = .86, 1.2, .125, .06
        # casing for the maintenance compartment, proud of the trunk
        for a, b, c, e2 in ((-w, -w + .018, z0, z1), (w - .018, w, z0, z1), (-w, w, z0, z0 + .018), (-w, w, z1 - .018, z1)):
            self.box(a, b, yf - d, yf + .01, c, e2, M['woodv'], .003, group=g)
        self.box(-w - .012, w + .012, yf - d - .004, yf, z0 - .02, z0, M['wood'], .004, group=g)
        self.box(-w - .012, w + .012, yf - d - .004, yf, z1, z1 + .02, M['wood'], .004, group=g)
        self.box(-w, w, yf - .006, yf + .004, z0, z1, M['soot'], 0, group=g)
        # movement and small dial, hands stopped at a quarter past ten
        cz, r = 1.06, .088
        self.cyl((0, yf - .02, cz), (0, yf - .005, cz), r + .004, M['brass'], 64, group=g)
        self.plane_img((0, yf - .0215, cz), 2 * r, 2 * r, f'{self.G}/dial.png', group=g, alpha=True)
        self.torus((0, yf - .022, cz), r - .002, .006, M['brass'], group=g)
        for ang, L, wd in ((RAD(90), .066, .0035), (RAD(307.5), .043, .0055)):
            q = Vector((math.sin(ang), 0, math.cos(ang)))
            n = Vector((q.z, 0, -q.x))
            b0 = Vector((0, yf - .0275, cz))
            self.mesh('hand', [b0 - q * .014 + n * wd * .6, b0 - q * .014 - n * wd * .6, b0 + q * L * .62 - n * wd, b0 + q * L, b0 + q * L * .62 + n * wd],
                      [(0, 1, 2, 3, 4)], M['blacksteel'], group=g)
        self.ball((0, yf - .028, cz), .007, M['brass'], group=g)
        for x, z, rr in ((-.05, .925, .034), (.028, .915, .026), (.068, .945, .018)):
            self.torus((x, yf - .022, z), rr, .005, M['brass'], group=g)
            for k in range(6):
                t = k * 1.047
                self.cyl((x, yf - .022, z), (x + math.cos(t) * rr, yf - .022, z + math.sin(t) * rr), .0022, M['brass'], 8, group=g)
            for k in range(22):
                t = k * 2 * math.pi / 22
                self.box(x + math.cos(t) * (rr + .006) - .003, x + math.cos(t) * (rr + .006) + .003, yf - .026, yf - .018,
                         z + math.sin(t) * (rr + .006) - .003, z + math.sin(t) * (rr + .006) + .003, M['brass'], 0, group=g)
        # little door
        dg = 'clockdoor'
        self.box(0, 2 * w, -.012, 0, z0 + .002, z1 - .002, M['woodv'], .004, group=dg)
        self.box(.03, 2 * w - .03, -.018, 0, z0 + .04, z1 - .04, M['wood'], .008, group=dg)
        kx = 2 * w - .022
        self.cyl((kx, -.016, 1.03), (kx, -.01, 1.03), .016, M['brass'], group=dg)
        self.cyl((kx, -.0175, 1.034), (kx, -.015, 1.034), .0045, M['soot'], 16, group=dg)
        self.box(kx - .002, kx + .002, -.0175, -.015, 1.02, 1.034, M['soot'], 0, group=dg)
        piv = self.link(bpy.data.objects.new('clockpiv', None))
        root = self.link(bpy.data.objects.new('clockroot', None))
        for ob in self.groups[dg]:
            ob.parent = piv
        piv.location = (-w, yf - d, 0)
        piv.parent = root
        for ob in self.groups[g]:
            ob.parent = root
        root.matrix_world = R
        self.clock_piv, self.clock_M, self.clock_yf = piv, R, yf

    def rug(self, folded):
        for o in self.groups.pop('rug', []):
            bpy.data.objects.remove(o)
        m = self.mats.get('rug')
        if not m:
            m = self.mat('rug', rough=.95)
            nt = m.node_tree
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image = self.img(f'{self.G}/rug.png')
            b = nt.nodes['Principled BSDF']
            geo, mix = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            nt.links.new(geo.outputs['Backfacing'], mix.inputs['Factor'])
            hsv = nt.nodes.new('ShaderNodeHueSaturation')
            hsv.inputs['Saturation'].default_value, hsv.inputs['Value'].default_value = .85, .5
            nt.links.new(t.outputs[0], hsv.inputs['Color'])
            nt.links.new(hsv.outputs[0], mix.inputs['A'])
            mix.inputs['B'].default_value = (.028, .02, .014, 1)
            nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
            bp, no = nt.nodes.new('ShaderNodeBump'), nt.nodes.new('ShaderNodeTexNoise')
            no.inputs['Scale'].default_value = 420
            bp.inputs['Strength'].default_value = .55
            bp.inputs['Distance'].default_value = .004
            nt.links.new(no.outputs[0], bp.inputs['Height'])
            nt.links.new(bp.outputs[0], b.inputs['Normal'])
        W, H, nx, ny = 2.75, 3.1, 240, 270
        cx, cy = -.2, 3.0
        # fold line cuts the far-left corner, by the clock
        n = Vector((-.8, .6))
        p0 = Vector((-W / 2, H / 2)) - n * .6
        R = .05
        v, f, uv = [], [], []
        for j in range(ny + 1):
            for i in range(nx + 1):
                x, y = W * (i / nx - .5), H * (j / ny - .5)
                z = .012 + .004 * math.sin(x * 9 + y * 4) * math.sin(y * 7) + .02 * math.exp(-((x * .6 + y - .7) / .07) ** 2) * (.5 + .5 * math.sin(x * 2))
                q = Vector((x, y))
                s = (q - p0).dot(n)
                if folded and s > 0:
                    base = q - n * s
                    if s < math.pi * R:
                        q, z = base + n * R * math.sin(s / R), .012 + R * (1 - math.cos(s / R))
                    else:
                        k = s - math.pi * R
                        q, z = base - n * k, .014 + 2 * R * max(.16, 1 - k * 1.6) + .012 * math.sin(k * 14)
                v.append((q.x + cx, q.y + cy, z))
                uv.append((j / ny, i / nx))
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                f.append((a, a + 1, a + nx + 2, a + nx + 1))
        self.mesh('rug', v, f, m, uvs=uv, smooth=True, group='rug')

    def key(self, M4, group):
        """Small brass key, about 7 cm, built along +X then placed by M4."""
        br = self.mats['brass']
        before = set(self.groups.get(group, []))
        self.torus((-.03, 0, 0), .011, .0028, br, group=group)
        for s in (-1, 1):
            self.torus((-.033, 0, s * .011), .0058, .0021, br, group=group)
        self.torus((-.044, 0, 0), .0058, .0021, br, group=group)
        self.cyl((-.019, 0, 0), (.036, 0, 0), .0032, br, group=group)
        for x in (-.014, -.009, .02):
            self.torus((x, 0, 0), .0001, .0046, br, group=group)
            self.cyl((x - .0015, 0, 0), (x + .0015, 0, 0), .0052, br, group=group)
        for x, w, l in ((.0235, .0035, .014), (.0285, .003, .010), (.0335, .0035, .015)):
            self.box(x - w / 2, x + w / 2, -.0016, .0016, -l, 0, br, .0005, group=group)
        for o in self.groups[group]:
            if o not in before:
                o.matrix_world = M4

    def furniture(self):
        self.prop('sofa_02', (1.83, 2.85, 0), -62, 1.18)
        self.tint_prop('sofa_02', (2.1, 1.6, 1.3))
        self.prop('ArmChair_01', (-1.75, 2.35, 0), 118, 1.0)
        self.tint_prop('Armchair_01', (.42, .13, .09))
        # antique side table with lamp
        self.prop('side_table_tall_01', (2.72, 4.45, 0), 10, 1.12)
        self.tint_prop('side_table_tall_01', (.75, .55, .42))
        t = .76 * 1.12
        self.prop('vintage_oil_lamp', (2.72, 4.45, t), 0, .78)
        self.point('lamp', (2.72, 4.45, t + .40), 60, (1, .5, .17), .025)
        self.prop('tea_set_01', (2.66 - .11, 4.3, t), 0, .8, only=('tea_set_01_cup_small_01',))
        # mantel
        z = 1.39
        self.prop('brass_candleholders', (FIRE_X + .62, BACK - .17, z), 25, 1.0, only=('brass_candleholder_02',))
        self.prop('brass_candleholders', (FIRE_X - .22, BACK - .17, z), 0, 1.0, only=('brass_candleholder_01',))
        self.point('c1', (FIRE_X + .62, BACK - .19, z + .44), 22, (1, .48, .15), .02)
        self.point('c2', (FIRE_X - .62, BACK - .19, z + .4), 14, (1, .48, .15), .02)
        self.prop('brass_vase_03', (FIRE_X + .36, BACK - .16, z), 0, 1.2)
        self.prop('horse_statue_01', (FIRE_X - .4, BACK - .17, z), -25, 1.05)
        self.tint_prop('horse_statue_01', (.25, .17, .1))
        e, o = self.prop('decorative_book_set_01', (0, 0, -9), 0, 1, only=('none',))
        # portrait
        self.prop('fancy_picture_frame_02', (FIRE_X, BACK - .03, 2.2), 0, 1.55)
        self.tint_prop('fancy_picture_frame_02', (.5, .4, .28))
        self.plane_img((FIRE_X, BACK - .03 - .017 * 1.55, 2.2), .63, .785, f'{self.G}/portrait.png', .4)
        self.box(FIRE_X - .11, FIRE_X + .11, BACK - .17, BACK - .05, 1.585, 1.63, self.mats['brass'], .004)
        # wall pictures
        for x, zz, s in ((.82, 2.28, 1.15), (.82, 1.62, .95), (-1.32, 2.15, 1.15)):
            self.prop('hanging_picture_frame_03', (x, BACK - .012, zz), 0, s)
        self.prop('fancy_picture_frame_01', (-1.32, BACK - .02, 2.75), 0, .85)
        e, _ = self.prop('fancy_picture_frame_01', (RIGHT - .02, 3.9, 2.1), -90, 1.5)
        self.prop('ornate_mirror_01', (2.75, BACK - .02, 2.1), 0, 1.5)
        self.tint_prop('hanging_picture_frame_03_artwork', (.3, .22, .14))
        self.tint_prop('fancy_picture_frame_01', (.45, .36, .26))
        self.tint_prop('fancy_picture_frame_01_canvas', (.35, .28, .2))
        self.prop('GothicCommode_01', (RIGHT - .38, 2.95, 0), -90, .95)
        self.prop('brass_vase_01', (RIGHT - .4, 2.75, 1.15), 0, .8)
        self.prop('Chandelier_03', (0, 3.2, TOP - .02), 20, 1.05)
        self.tint_prop('Chandelier_03', (.4, .32, .2))
        self.prop('antique_ceramic_vase_01', (-2.85, 3.05, 0), 0, 1.3)
        self.tint_prop('antique_ceramic_vase_01', (.4, .36, .3))
        # things dropped when the house was abandoned
        import random
        r = random.Random(11)
        for k in (0, 1, 2, 3):
            c = self.plane_img((0, 0, .006 + k * .0005), .2, .26, f'{self.G}/blank.png', flat=True, alpha=True)
            c.location = ((1.2, 1.75), (-1.5, 1.6), (-2.5, 3.9), (.5, 4.25), (1.0, 4.3), (-.75, 4.2))[k] + (.02 if k in (3, 5) else 0,)
            c.rotation_euler = (0, 0, r.uniform(0, 6))

    def lighting(self):
        sc = self.sc
        w = bpy.data.worlds.new('w')
        sc.world = w
        w.use_nodes = True
        self.world = w.node_tree.nodes['Background']
        self.world.inputs[0].default_value = (.14, .2, .32, 1)
        self.world.inputs[1].default_value = .012
        # stormy sky card with tree silhouettes outside
        m = self.mat('sky', (0, 0, 0), 1)
        nt = m.node_tree
        N, L = nt.nodes.new, nt.links.new
        em, t, out = N('ShaderNodeEmission'), N('ShaderNodeTexImage'), nt.nodes['Material Output']
        t.image = self.img(f'{self.G}/sky.png')
        L(t.outputs[0], em.inputs[0])
        L(em.outputs[0], out.inputs[0])
        em.inputs[1].default_value = .3
        self.sky = em
        self.mesh('sky', [(LEFT - 4, -8, -2), (LEFT - 4, 16, -2), (LEFT - 4, 16, 7), (LEFT - 4, -8, 7)], [(0, 1, 2, 3)], m, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]).visible_shadow = False
        moon = bpy.data.lights.new('moon', 'SUN')
        moon.energy, moon.color, moon.angle = 9, (.5, .68, 1), RAD(1.2)
        o = self.link(bpy.data.objects.new('moon', moon))
        o.rotation_euler = Vector((1, -.28, -.62)).to_track_quat('-Z', 'Y').to_euler()
        self.lights['moon'] = (moon, 9)
        for i, (y0, y1) in enumerate(self.windows):
            self.area(f'win{i}', (LEFT - .32, (y0 + y1) / 2, 1.8), (0, (y0 + y1) / 2 - .4, 1.0), 130, (.42, .6, 1), .95, 2.3)
        self.point('fire', (FIRE_X, BACK + .14, .42), 75, (1, .33, .08), .12)
        self.area('fill', (.3, -1.9, 2.9), (0, 3.2, .8), 24, (.6, .64, .8), 3.5, 1.2).visible_glossy = False
        self.area('clocklight', (-.9, 1.6, 2.6), (-1.98, 4.6, 1.2), 17, (1, .66, .38), .5)
        self.area('sofalight', (.4, 1.2, 2.9), (1.85, 2.8, .4), 17, (1, .62, .34), .6)
        # faint dust in the air so light has body
        v = self.mat('air')
        nt = v.node_tree
        vs = nt.nodes.new('ShaderNodeVolumePrincipled')
        vs.inputs['Density'].default_value = .014
        vs.inputs['Anisotropy'].default_value = .4
        nt.links.remove(nt.nodes['Material Output'].inputs[0].links[0])
        nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
        self.air = self.box(LEFT - .3, RIGHT, FRONT, BACK, 0, TOP, v, 0)

    MODES = {
        'base': {},
        'dim': {'fire': .42, 'lamp': .62, 'c1': .55, 'c2': .6, 'ember': .5},
        'flash': {'moon': 9, 'win0': 5, 'win1': 5, 'sky': 8, 'fire': .9},
    }

    def light_mode(self, mode):
        k = self.MODES[mode]
        for n, (l, e) in self.lights.items():
            l.energy = e * k.get(n, 1)
        self.sky.inputs[1].default_value = .3 * k.get('sky', 1)
        self.ember.inputs['Emission Strength'].default_value = 5 * k.get('ember', 1)

    def state(self, rug=False, clock=False, door=False):
        self.rug(rug)
        self.clock_piv.rotation_euler = (0, 0, RAD(-112 if clock else 0))
        self.hinge.rotation_euler = (0, 0, RAD(-62 if door else 0))
        for n, e in (('study', 45), ('study2', 55)):
            l, _ = self.lights[n]
            l.energy = e if door else 0
            self.lights[n] = (l, l.energy)

    def build(self):
        self.materials()
        self.shell()
        self.fireplace()
        self.door()
        self.clock()
        self.furniture()
        self.study_props()
        self.lighting()
        self.state()

    # ----------------------------------------------------------------- camera
    def camera(self, loc, look, lens, shift_y=0):
        c = self.sc.camera
        if not c:
            c = self.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam')))
            self.sc.camera = c
        c.data.lens, c.data.shift_y, c.data.clip_start = lens, shift_y, .01
        c.location = loc
        c.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return c

    def main_camera(self):
        return self.camera((0, -.75, 1.58), (0, 5, 1.58), 22.5, -.04)

    def setup_render(self, w, h, spp):
        sc = self.sc
        sc.render.engine = 'CYCLES'
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'OPTIX'
        p.get_devices()
        for d in p.devices:
            d.use = d.type == 'OPTIX'
        c = sc.cycles
        c.device, c.samples, c.use_denoising, c.denoiser = 'GPU', spp, True, 'OPENIMAGEDENOISE'
        c.use_adaptive_sampling, c.adaptive_threshold = True, .012
        c.max_bounces, c.diffuse_bounces, c.volume_bounces, c.transparent_max_bounces = 10, 5, 0, 24
        c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 4, False, False
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
        sc.view_settings.exposure = .9

    def render(self, path, quality=90):
        sc = self.sc
        if path.endswith('.png'):
            sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGBA'
        else:
            sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'JPEG', 'RGB'
            sc.render.image_settings.quality = quality
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
