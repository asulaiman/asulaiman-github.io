# Hogtown Horde street fixtures: Toronto LED cobra-head street light, signal mast + corner pole with yellow heads,
# and a Chinatown paper lantern. blender -b -P fixtures.py -- out.glb ped.png
# Blender axes: game x = X, game up = Z, game +z (toward the player) = -Y. Units: metres.
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, PED = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)

def lin(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c] + [1]
MATS, ORDER = {}, []
def mat(name, col, rough=0.5, metal=0.0, emit=None, es=1.0, tex=None, two=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit is not None: b.inputs['Emission Color'].default_value = lin(emit); b.inputs['Emission Strength'].default_value = es
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); m.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    m.use_backface_culling = not two
    MATS[name] = len(ORDER); ORDER.append(m)
mat('PoleDark', 0x2A2E35, 0.45, 0.6); mat('Housing', 0x8C9096, 0.42, 0.6); mat('LampLens', 0xFFF0DC, 0.3, 0, 0xFFF0DC, 1)
mat('Black', 0x101112, 0.5); mat('Yellow', 0xE3AE1C, 0.42); mat('Visor', 0xE3AE1C, 0.45, two=True); mat('Reflect', 0xF2C230, 0.3)
mat('SigRed', 0xFF2A1C, 0.15, 0, 0xFF2A1C, 1); mat('LensAmber', 0x3A2406, 0.1); mat('LensGreen', 0x06301E, 0.1)
mat('PedFace', 0xFFFFFF, 0.4, tex=PED); mat('Paper', 0xC8201A, 0.85, 0, 0xFF4A28, 0.55, two=True); mat('Gold', 0xC9A23A, 0.35, 0.9); mat('Tassel', 0xB01814, 0.9)

class Build:
    def __init__(s): s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new('UVMap')
    def tagnew(s, before, m):
        for f in s.bm.faces:
            if f not in before: f.material_index = MATS[m]
    def box(s, c, size, m, bev=0.0, seg=2):
        before = set(s.bm.faces)
        r = bmesh.ops.create_cube(s.bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((size[0], size[1], size[2], 1)))
        if bev > 0:
            vs = r['verts']; es = list({e for v in vs for e in v.link_edges})
            bmesh.ops.bevel(s.bm, geom=vs + es, offset=bev, segments=seg, affect='EDGES', profile=0.5)
        s.tagnew(before, m)
    def sphere(s, c, r, scl, m, u=16, v=8):
        before = set(s.bm.faces)
        bmesh.ops.create_uvsphere(s.bm, u_segments=u, v_segments=v, radius=r, matrix=Matrix.Translation(c) @ Matrix.Diagonal((scl[0], scl[1], scl[2], 1)))
        s.tagnew(before, m)
    def sweep(s, pts, radii, m, seg=8, caps=True):
        pts = [Vector(p) for p in pts]; rings = []; prev_n = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            n = (prev_n - t * prev_n.dot(t)).normalized() if prev_n is not None else (t.orthogonal()).normalized()
            prev_n = n; b = t.cross(n)
            rings.append([s.bm.verts.new(p + radii[i] * (math.cos(a) * n + math.sin(a) * b)) for a in [2 * math.pi * k / seg for k in range(seg)]])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(seg):
                f = s.bm.faces.new([ra[k], ra[(k + 1) % seg], rb[(k + 1) % seg], rb[k]]); f.material_index = MATS[m]
        if caps:
            for r, sgn in ((rings[0], -1), (rings[-1], 1)):
                f = s.bm.faces.new(r if sgn > 0 else list(reversed(r))); f.material_index = MATS[m]
        return rings
    def quad(s, ps, m, uv=None, out=None):
        f = s.bm.faces.new([s.bm.verts.new(p) for p in ps]); f.material_index = MATS[m]; f.normal_update()
        if out is not None and f.normal.dot(Vector(out)) < 0: f.normal_flip(); uv = list(reversed(uv)) if uv else uv
        if uv:
            for l, q in zip(f.loops, uv): l[s.uv].uv = q
        return f
    def finish(s, name, smooth_angle=40):
        me = bpy.data.meshes.new(name); s.bm.to_mesh(me); s.bm.free()
        for m in ORDER: me.materials.append(m)
        for p in me.polygons: p.use_smooth = True
        if hasattr(me, 'use_auto_smooth'): me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(smooth_angle)
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        print('OBJ', name, sum(len(p.vertices) - 2 for p in me.polygons)); return ob

# ---------------- street light ----------------
B = Build()
B.box((0, 0, 0.23), (0.34, 0.34, 0.46), 'PoleDark', 0.03, 2)                         # base shroud over the anchor bolts
B.sweep([(0, 0, 0.44), (0, 0, 6.1)], [0.11, 0.07], 'PoleDark', 8)                  # octagonal tapered pole
B.box((0, -0.1, 0.85), (0.09, 0.03, 0.2), 'PoleDark', 0.01, 1)                       # hand-hole cover
B.sweep([(0, 0, 5.8), (-0.04, 0, 6.3), (-0.22, 0, 6.6), (-0.58, 0, 6.72), (-0.98, 0, 6.66), (-1.16, 0, 6.6)], [0.06, 0.055, 0.05, 0.047, 0.043, 0.04], 'PoleDark', 8)
B.sweep([(0.0, 0, 5.74), (-0.16, 0, 5.74)], [0.025, 0.025], 'PoleDark', 6)            # span-wire eye
# cobra head: lofted along -X, rounded top, flat underside
ST = [(-1.12, 0.07, 0.05), (-1.2, 0.15, 0.1), (-1.36, 0.175, 0.125), (-1.62, 0.175, 0.125), (-1.82, 0.155, 0.1), (-1.94, 0.11, 0.07), (-1.99, 0.06, 0.035)]
Z0, N = 6.42, 10; rings = []
for x, w, h in ST:
    ring = []
    for k in range(N + 1):
        a = math.pi * k / N; ring.append(B.bm.verts.new((x, -w * math.cos(a), Z0 + h * math.sin(a))))
    rings.append(ring)
for ra, rb in zip(rings, rings[1:]):
    for k in range(N): f = B.bm.faces.new([ra[k], rb[k], rb[k + 1], ra[k + 1]]); f.material_index = MATS['Housing']
    f = B.bm.faces.new([ra[0], ra[N], rb[N], rb[0]]); f.material_index = MATS['Housing']
for r in (rings[0], rings[-1]): f = B.bm.faces.new(r); f.material_index = MATS['Housing']
bmesh.ops.recalc_face_normals(B.bm, faces=[f for f in B.bm.faces if f.material_index == MATS['Housing']])
B.quad([(-1.86, -0.125, Z0 - 0.006), (-1.3, -0.125, Z0 - 0.006), (-1.3, 0.125, Z0 - 0.006), (-1.86, 0.125, Z0 - 0.006)], 'Black', out=(0, 0, -1))
B.quad([(-1.83, -0.105, Z0 - 0.012), (-1.33, -0.105, Z0 - 0.012), (-1.33, 0.105, Z0 - 0.012), (-1.83, 0.105, Z0 - 0.012)], 'LampLens', out=(0, 0, -1))
B.sweep([(-1.42, 0, Z0 + 0.12), (-1.42, 0, Z0 + 0.17)], [0.032, 0.03], 'Black', 10)     # photocell
B.finish('StreetLight')

# ---------------- signals ----------------
S = Build()
def head(cx, cz, fy=0.0):
    S.box((cx, fy, cz), (0.36, 0.24, 1.06), 'Yellow', 0.035, 2)
    S.box((cx, fy + 0.135, cz), (0.64, 0.02, 1.34), 'Black', 0.01, 1)                   # backplate
    for (dx, dz, sx, sz) in ((0, 0.645, 0.64, 0.05), (0, -0.645, 0.64, 0.05), (0.295, 0, 0.05, 1.34), (-0.295, 0, 0.05, 1.34)):
        S.box((cx + dx, fy + 0.123, cz + dz), (sx, 0.006, sz), 'Reflect')             # retroreflective border
    for k, m in enumerate(('SigRed', 'LensAmber', 'LensGreen')):
        z = cz + 0.34 - 0.34 * k
        S.sphere((cx, fy - 0.12, z), 0.13, (1, 0.32, 1), m)
        before = set(S.bm.faces); arc = []                                              # cap visor: half tube over the lens
        for j in range(9):
            a = math.pi * j / 8; arc.append((math.cos(a) * 0.165, math.sin(a) * 0.165))
        ra = [S.bm.verts.new((cx + u, fy - 0.12, z + v)) for u, v in arc]; rb = [S.bm.verts.new((cx + u, fy - 0.36, z + v * 0.92)) for u, v in arc]
        for j in range(8): S.bm.faces.new([ra[j], ra[j + 1], rb[j + 1], rb[j]])
        S.tagnew(before, 'Visor')
def ped(cx, cz, fy):
    S.box((cx, fy, cz), (0.44, 0.2, 0.44), 'Black', 0.02, 1)
    S.quad([(cx - 0.17, fy - 0.103, cz - 0.17), (cx + 0.17, fy - 0.103, cz - 0.17), (cx + 0.17, fy - 0.103, cz + 0.17), (cx - 0.17, fy - 0.103, cz + 0.17)], 'PedFace', [(0, 0), (0.5, 0), (0.5, 1), (0, 1)], (0, -1, 0))
    S.box((cx, fy - 0.2, cz + 0.215), (0.44, 0.2, 0.012), 'Black'); S.box((cx - 0.215, fy - 0.2, cz + 0.08), (0.012, 0.2, 0.28), 'Black'); S.box((cx + 0.215, fy - 0.2, cz + 0.08), (0.012, 0.2, 0.28), 'Black')
# mast pole and arm on the far kerb
S.box((-5.7, 0, 0.3), (0.5, 0.5, 0.6), 'PoleDark', 0.04, 2)
S.sweep([(-5.7, 0, 0.58), (-5.7, 0, 7.1)], [0.17, 0.12], 'PoleDark', 12)
S.sweep([(-5.6, 0, 6.6), (0.95, 0, 6.8)], [0.1, 0.06], 'PoleDark', 10)
S.box((-5.55, 0, 6.6), (0.12, 0.32, 0.5), 'PoleDark', 0.02, 1)
for x, z in ((-2.4, 5.95), (0.3, 5.98)):
    head(x, z); S.sweep([(x, 0.0, z + 0.53), (x, 0.0, 6.6 + (x + 5.6) / 6.55 * 0.2 + 0.02)], [0.03, 0.03], 'PoleDark', 8)
# corner pole on the near kerb: side-mounted head, pedestrian head, push button, sign clamps
S.box((5.6, 0, 0.18), (0.3, 0.3, 0.36), 'PoleDark', 0.03, 2)
S.sweep([(5.6, 0, 0.35), (5.6, 0, 5.3)], [0.085, 0.07], 'PoleDark', 10)
head(5.6, 3.0, -0.34)
for z in (3.35, 2.65): S.sweep([(5.6, -0.02, z), (5.6, -0.2, z)], [0.025, 0.025], 'PoleDark', 6)
ped(5.6, 2.1, -0.2); S.sweep([(5.6, -0.03, 2.1), (5.6, -0.1, 2.1)], [0.025, 0.025], 'PoleDark', 6)
S.box((5.6, -0.1, 1.1), (0.1, 0.06, 0.16), 'Black', 0.01, 1); S.sphere((5.6, -0.135, 1.12), 0.028, (1, 0.4, 1), 'Yellow', 10, 6)
for z in (4.0, 4.75): S.box((5.6, 0, z), (0.2, 0.2, 0.05), 'PoleDark', 0.01, 1)
S.finish('Signal')

# ---------------- paper lantern ----------------
Lb = Build(); PROF = [(0.07, 0.4), (0.18, 0.37), (0.28, 0.27), (0.335, 0.12), (0.345, 0.0), (0.335, -0.12), (0.28, -0.27), (0.18, -0.37), (0.07, -0.4)]
SEG = 24; rings = []
for r, z in PROF:
    rings.append([Lb.bm.verts.new((r * (1 - 0.035 * (k % 2)) * math.cos(2 * math.pi * k / SEG), r * (1 - 0.035 * (k % 2)) * math.sin(2 * math.pi * k / SEG), z)) for k in range(SEG)])
for ra, rb in zip(rings, rings[1:]):
    for k in range(SEG): f = Lb.bm.faces.new([ra[k], ra[(k + 1) % SEG], rb[(k + 1) % SEG], rb[k]]); f.material_index = MATS['Paper']
bmesh.ops.recalc_face_normals(Lb.bm, faces=list(Lb.bm.faces))
Lb.sweep([(0, 0, 0.38), (0, 0, 0.46)], [0.11, 0.1], 'Gold', 16); Lb.sweep([(0, 0, -0.46), (0, 0, -0.38)], [0.1, 0.11], 'Gold', 16)
Lb.sweep([(0, 0, 0.46), (0, 0, 0.55)], [0.012, 0.012], 'Gold', 6)
Lb.sphere((0, 0, -0.5), 0.035, (1, 1, 1), 'Gold', 10, 6); Lb.sweep([(0, 0, -0.52), (0, 0, -0.82)], [0.03, 0.045], 'Tassel', 10)
Lb.finish('Lantern', 60)

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_materials='EXPORT')
print('OUT', OUT)
