"""Núcleo do projeto: cenas, materiais planos, formas 2D, textos e gravação de keyframes.

Convenção de coordenadas (todas as cenas):
  X = direita, Z = cima, Y = profundidade (menor Y = mais perto da câmera).
  A câmera ortográfica fica em Y=-100 olhando para +Y e enquadra 9 x 16 unidades.
"""
import math
import os
import bpy
import bmesh

W, H = 9.0, 16.0          # área visível (unidades) em formato 9:16
FPS = 30
FONT_DIR = "/usr/share/fonts/opentype/inter"
COLLECTIONS = ["Personagens", "Cenarios", "Objetos", "Textos", "Efeitos",
               "Cameras", "Iluminacao", "Graficos"]


def hexc(h, a=1.0):
    """'#rrggbb' -> (r, g, b, a) em espaço linear (o Blender espera cores lineares)."""
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (lin[0], lin[1], lin[2], a)


def mix_hex(a, b, t):
    a = a.lstrip('#'); b = b.lstrip('#')
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return '#' + ''.join('%02x' % round(x + (y - x) * t) for x, y in zip(ca, cb))


# --------------------------------------------------------------------- cena
class Ctx:
    """Contexto de construção de uma cena (plano)."""

    def __init__(self, sid, nframes, bg='#000000'):
        self.sid = sid
        self.n = nframes
        sc = bpy.data.scenes.new(sid)
        self.scene = sc
        sc.frame_start, sc.frame_end = 1, nframes
        sc.render.fps = FPS
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGB'
        sc.render.engine = 'CYCLES'
        cy = sc.cycles
        cy.device = 'CPU'
        cy.samples = 8
        cy.use_adaptive_sampling = False
        cy.use_denoising = False
        cy.max_bounces = 0
        cy.transparent_max_bounces = 64
        cy.caustics_reflective = cy.caustics_refractive = False
        cy.pixel_filter_type = 'BLACKMAN_HARRIS'
        cy.filter_width = 1.6
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.look = 'None'
        world = bpy.data.worlds.new(sid + '_mundo')
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs[0].default_value = hexc(bg)
        world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
        sc.world = world
        self.cols = {}
        for i, nm in enumerate(COLLECTIONS, 1):
            c = bpy.data.collections.new(f"{sid}_{i}_{nm}")
            sc.collection.children.link(c)
            self.cols[nm] = c
        cam_data = bpy.data.cameras.new(sid + '_cam')
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = H
        cam_data.clip_start, cam_data.clip_end = 0.1, 400
        cam = bpy.data.objects.new(sid + '_camera', cam_data)
        cam.location = (0, -100, 0)
        cam.rotation_euler = (math.pi / 2, 0, 0)
        self.cols['Cameras'].objects.link(cam)
        sc.camera = cam
        self.cam = cam
        self.keys = Keys()
        self._uid = 0

    def name(self, base):
        self._uid += 1
        return f"{self.sid}_{base}_{self._uid}"

    def finish(self):
        self.keys.flush()


# ------------------------------------------------------------- materiais
_MAT = {}


def flat(color, alpha=1.0, unique=False):
    """Material plano (emissão) com transparência opcional."""
    key = (color, round(alpha, 3))
    if not unique and key in _MAT:
        return _MAT[key]
    m = bpy.data.materials.new(f"plano_{color.strip('#')}_{int(alpha * 100)}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = hexc(color)
    em.inputs[1].default_value = 1.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND'
    m.shadow_method = 'NONE'
    if not unique:
        _MAT[key] = m
    return m


def clip_mat(color, alpha, box, name='recorte'):
    """Material plano visível só dentro da caixa (x0,z0,x1,z1) em coordenadas de mundo."""
    m = flat(color, alpha, unique=True)
    m.name = name
    nt = m.node_tree
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs[0])
    x0, z0, x1, z1 = box
    acc = None
    for comp, val, op in ((0, x0, 'GREATER_THAN'), (0, x1, 'LESS_THAN'), (2, z0, 'GREATER_THAN'), (2, z1, 'LESS_THAN')):
        c = nt.nodes.new('ShaderNodeMath'); c.operation = op; c.inputs[1].default_value = val
        nt.links.new(sep.outputs[comp], c.inputs[0])
        if acc is None:
            acc = c
        else:
            mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
            nt.links.new(acc.outputs[0], mm.inputs[0]); nt.links.new(c.outputs[0], mm.inputs[1])
            acc = mm
    fin = nt.nodes.new('ShaderNodeMath'); fin.operation = 'MULTIPLY'; fin.inputs[1].default_value = alpha
    nt.links.new(acc.outputs[0], fin.inputs[0])
    nt.links.new(fin.outputs[0], nt.nodes['Mix Shader'].inputs[0])
    return m


def mat_alpha_socket(m):
    return m.node_tree.nodes['Mix Shader'].inputs[0]


def grad_mat(stops, kind='LINEAR', axis='Z', alpha_stops=None, name='grad'):
    """Material em gradiente. stops = [(pos, '#hex'), ...]; alpha_stops idem com alfa.
    kind LINEAR usa a coordenada gerada (0..1) no eixo pedido; RADIAL usa distância ao centro."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    if kind == 'LINEAR':
        src = sep.outputs['XYZ'.index(axis)]
    else:
        # distância radial normalizada: sqrt((x-.5)^2+(z-.5)^2)*2  (plano no XZ -> gerado usa X e Z? usamos X e Y gerados)
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'SUBTRACT'; mx.inputs[1].default_value = 0.5
        my = nt.nodes.new('ShaderNodeMath'); my.operation = 'SUBTRACT'; my.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs[0], mx.inputs[0])
        nt.links.new(sep.outputs[2], my.inputs[0])
        cxyz = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(mx.outputs[0], cxyz.inputs[0]); nt.links.new(my.outputs[0], cxyz.inputs[1])
        ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
        nt.links.new(cxyz.outputs[0], ln.inputs[0])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2.0
        nt.links.new(ln.outputs['Value'], mul.inputs[0])
        src = mul.outputs[0]

    def ramp(st, is_alpha):
        r = nt.nodes.new('ShaderNodeValToRGB')
        els = r.color_ramp.elements
        while len(els) > 1:
            els.remove(els[-1])
        for i, (p, v) in enumerate(st):
            e = els[0] if i == 0 else els.new(p)
            e.position = p
            e.color = (v, v, v, 1) if is_alpha else hexc(v)
        nt.links.new(src, r.inputs[0])
        return r
    cr = ramp(stops, False)
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(cr.outputs[0], em.inputs[0])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    if alpha_stops:
        ar = ramp(alpha_stops, True)
        mult = nt.nodes.new('ShaderNodeMath'); mult.operation = 'MULTIPLY'; mult.inputs[1].default_value = 1.0
        mult.name = 'AlphaMult'
        nt.links.new(ar.outputs[0], mult.inputs[0])
        nt.links.new(mult.outputs[0], mix.inputs[0])
    else:
        mix.inputs[0].default_value = 1.0
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND'
    return m


def glow_mat(color, strength=1.0, falloff=2.0, name='brilho'):
    """Brilho radial (centro opaco -> borda transparente)."""
    pts = [(0.0, strength)]
    for i in range(1, 7):
        p = i / 6.0
        pts.append((p, strength * (1 - p) ** falloff))
    return grad_mat([(0, color), (1, color)], kind='RADIAL', alpha_stops=pts, name=name)


# ------------------------------------------------------------------ malhas
def _obj_from_polys(name, polys, col, mat, parent=None, loc=(0, 0), depth=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for pts in polys:
        vs = [bm.verts.new((x, 0.0, z)) for x, z in pts]
        if len(vs) >= 3:
            bm.faces.new(vs)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    col.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = (loc[0], depth, loc[1])
    return ob


def rr_points(x0, z0, x1, z1, r, seg=6):
    """Retângulo arredondado (x0,z0)-(x1,z1)."""
    r = max(0.0, min(r, abs(x1 - x0) / 2 - 1e-4, abs(z1 - z0) / 2 - 1e-4))
    if r <= 1e-4:
        return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    pts = []
    corners = [(x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)]
    for cx, cz, a0 in corners:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def ellipse_points(cx, cz, rx, rz, n=40, a0=0, a1=360):
    full = abs(a1 - a0) >= 360
    m = n if full else n + 1
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(m)]


def capsule_points(length, w0, w1=None, n=10):
    """Segmento de membro: começa na junta (0,0) e desce até -length. Larguras w0 (topo) e w1 (base)."""
    w1 = w0 if w1 is None else w1
    r0, r1 = w0 / 2, w1 / 2
    pts = []
    for i in range(n + 1):                       # semicírculo de baixo
        a = math.radians(180 + 180 * i / n)
        pts.append((r1 * math.cos(a), -length + r1 * math.sin(a)))
    for i in range(n + 1):                       # semicírculo de cima
        a = math.radians(0 + 180 * i / n)
        pts.append((r0 * math.cos(a), r0 * math.sin(a)))
    return pts


def inflate(pts, d):
    """Expande um polígono convexo/aproximadamente convexo d unidades a partir do centróide."""
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    out = []
    n = len(pts)
    for i in range(n):
        x, z = pts[i]
        px, pz = pts[i - 1]
        nx, nz = pts[(i + 1) % n]
        tx, tz = nx - px, nz - pz
        l = math.hypot(tx, tz) or 1
        ox, oz = tz / l, -tx / l
        # garante normal para fora
        if (x - cx) * ox + (z - cz) * oz < 0:
            ox, oz = -ox, -oz
        out.append((x + ox * d, z + oz * d))
    return out


class Painter:
    """Atalhos para desenhar formas em uma coleção."""

    def __init__(self, ctx, colname):
        self.ctx = ctx
        self.col = ctx.cols[colname]

    def poly(self, base, pts, color, loc=(0, 0), depth=0.0, parent=None, alpha=1.0,
             outline=None, ow=0.035, mat=None):
        name = self.ctx.name(base)
        m = mat or flat(color, alpha)
        ob = _obj_from_polys(name, [pts], self.col, m, parent, loc, depth)
        if outline:
            o = _obj_from_polys(name + '_contorno', [inflate(pts, ow)], self.col, flat(outline), ob, (0, 0), 0.004)
        return ob

    def multi(self, base, polys, color, loc=(0, 0), depth=0.0, parent=None, alpha=1.0, mat=None):
        return _obj_from_polys(self.ctx.name(base), polys, self.col, mat or flat(color, alpha), parent, loc, depth)

    def rect(self, base, x0, z0, x1, z1, color, depth=0.0, r=0.0, parent=None, alpha=1.0, outline=None, ow=0.035, mat=None):
        return self.poly(base, rr_points(x0, z0, x1, z1, r), color, (0, 0), depth, parent, alpha, outline, ow, mat)

    def ellipse(self, base, cx, cz, rx, rz, color, depth=0.0, parent=None, alpha=1.0, outline=None, ow=0.035, n=40, mat=None):
        return self.poly(base, ellipse_points(0, 0, rx, rz, n), color, (cx, cz), depth, parent, alpha, outline, ow, mat)

    def line(self, base, pts, width, color, depth=0.0, parent=None, alpha=1.0, mat=None):
        """Traço poligonal de espessura constante."""
        quads = []
        for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
            dx, dz = x1 - x0, z1 - z0
            l = math.hypot(dx, dz) or 1
            nx, nz = -dz / l * width / 2, dx / l * width / 2
            quads.append([(x0 + nx, z0 + nz), (x1 + nx, z1 + nz), (x1 - nx, z1 - nz), (x0 - nx, z0 - nz)])
        return self.multi(base, quads, color, (0, 0), depth, parent, alpha, mat)

    def plane(self, base, x0, z0, x1, z1, mat, depth=0.0, parent=None):
        """Plano com UV/gerado completo, para gradientes e brilhos."""
        return self.rect(base, x0, z0, x1, z1, '#000000', depth, 0, parent, mat=mat)

    def glow(self, base, cx, cz, r, color, strength=0.6, depth=0.0, parent=None, falloff=2.0, rz=None):
        m = glow_mat(color, strength, falloff, name=self.ctx.name('brilho'))
        rz = r if rz is None else rz
        return self.plane(base, cx - r, cz - rz, cx + r, cz + rz, m, depth, parent)

    def text(self, base, body, size, color, x=0, z=0, depth=0.0, parent=None, weight='ExtraBold',
             align='CENTER', valign='CENTER', spacing=1.0, lspace=1.0, rot=0.0):
        cu = bpy.data.curves.new(self.ctx.name(base + '_txt'), 'FONT')
        cu.body = body
        fp = os.path.join(FONT_DIR, f'Inter-{weight}.otf')
        if os.path.exists(fp):
            cu.font = bpy.data.fonts.load(fp, check_existing=True)
        cu.size = size
        cu.align_x = align
        cu.align_y = valign
        cu.space_character = spacing
        cu.space_line = lspace
        ob = bpy.data.objects.new(self.ctx.name(base), cu)
        ob.data.materials.append(flat(color))
        self.col.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        ob.location = (x, depth, z)
        ob.rotation_euler = (math.pi / 2, rot, 0)   # texto deitado no XY -> em pé no XZ
        return ob

    def empty(self, base, x=0, z=0, depth=0.0, parent=None):
        e = bpy.data.objects.new(self.ctx.name(base), None)
        e.empty_display_size = 0.2
        self.col.objects.link(e)
        if parent is not None:
            e.parent = parent
        e.location = (x, depth, z)
        return e


# ---------------------------------------------------------------- keyframes
class Keys:
    """Acumula valores por quadro e grava as F-curves de uma vez (rápido)."""

    def __init__(self):
        self.data = {}

    def set(self, idb, path, index, frame, value):
        self.data.setdefault((idb, path, index), {})[frame] = value

    def loc(self, ob, frame, x=None, z=None, y=None):
        if x is not None: self.set(ob, 'location', 0, frame, x)
        if y is not None: self.set(ob, 'location', 1, frame, y)
        if z is not None: self.set(ob, 'location', 2, frame, z)

    def rot(self, ob, frame, deg):
        self.set(ob, 'rotation_euler', 1, frame, -math.radians(deg))   # + = anti-horário na tela

    def scale(self, ob, frame, sx, sz=None):
        self.set(ob, 'scale', 0, frame, sx)
        self.set(ob, 'scale', 2, frame, sx if sz is None else sz)

    def vis(self, ob, frame, visible):
        self.set(ob, 'hide_render', -1, frame, 0.0 if visible else 1.0)

    def alpha(self, mat, frame, a):
        self.set(mat.node_tree, 'nodes["Mix Shader"].inputs[0].default_value', -1, frame, a)

    def _propagate_vis(self):
        """Esconder um objeto esconde também os filhos (contornos, peças de um prop).
        Um filho com chaves próprias fica oculto se ele OU o pai estiver oculto."""
        vis = {idb: fv for (idb, path, idx), fv in self.data.items() if path == 'hide_render'}
        out = {}
        for par, fv in vis.items():
            for ch in getattr(par, 'children_recursive', []):
                cur = out.get(ch) or dict(vis.get(ch, {}))
                frames = sorted(set(cur) | set(fv))
                def at(d, f):
                    ks = [k for k in d if k <= f]
                    return d[max(ks)] if ks else (d[min(d)] if d else 0.0)
                out[ch] = {f: max(at(cur, f) if cur else 0.0, at(fv, f)) for f in frames}
        for ch, fv in out.items():
            self.data[(ch, 'hide_render', -1)] = fv

    def flush(self):
        self._propagate_vis()
        for (idb, path, index), fv in self.data.items():
            if idb.animation_data is None:
                idb.animation_data_create()
            ad = idb.animation_data
            if ad.action is None:
                ad.action = bpy.data.actions.new(getattr(idb, 'name', 'acao') + '_acao')
            act = ad.action
            idx = max(index, 0)
            fc = act.fcurves.find(path, index=idx)
            if fc is None:
                fc = act.fcurves.new(path, index=idx)
            frames = sorted(fv)
            fc.keyframe_points.add(len(frames))
            flatco = []
            for f in frames:
                flatco += [float(f), float(fv[f])]
            fc.keyframe_points.foreach_set('co', flatco)
            const = path == 'hide_render'
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT' if const else 'LINEAR'
            fc.update()
        self.data = {}


# ------------------------------------------------------------- utilidades
def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def seq(keys, f, ease=smooth):
    """Interpola entre poses-chave [(quadro, valor_ou_dict), ...]."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys[:-1], keys[1:]):
        if f0 <= f <= f1:
            t = ease((f - f0) / max(1e-6, f1 - f0))
            if isinstance(v0, dict):
                ks = set(v0) | set(v1)
                return {k: lerp(v0.get(k, v1.get(k, 0)), v1.get(k, v0.get(k, 0)), t) for k in ks}
            return lerp(v0, v1, t)
    return keys[-1][1]


def rng(seed):
    import random
    return random.Random(seed)
