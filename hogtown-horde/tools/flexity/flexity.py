# Procedural TTC Flexity Outlook (game-length 15 m, three sections) for Hogtown Horde.
# blender -b -P flexity.py -- out.glb decals.png
# Blender axes: front of the car toward -Y (glTF +Z), door side toward -X, Z up. Units: metres.
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, DEC = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)

def lin(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c] + [1]

MATS, ORDER = {}, []
def mat(name, col, rough=0.5, metal=0.0, emit=None, es=1.0, alpha=None, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit is not None: b.inputs['Emission Color'].default_value = lin(emit); b.inputs['Emission Strength'].default_value = es
    if alpha is not None: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP'
    MATS[name] = len(ORDER); ORDER.append(m)

mat('Red', 0xD2232A, 0.32, 0.15); mat('White', 0xE6E6E2, 0.35); mat('Black', 0x141516, 0.45)
mat('Glass', 0x0E1318, 0.05, 0.0, alpha=0.36); mat('Wind', 0x07090B, 0.05, 0.3); mat('Rubber', 0x1B1C1E, 0.85)
mat('Steel', 0x6E737A, 0.4, 0.8); mat('Head', 0xFFF2DC, 0.2, 0, 0xFFF2DC, 6); mat('Marker', 0xFFB040, 0.3, 0, 0xFFB040, 4)
mat('Tail', 0xD01818, 0.3, 0, 0xD01818, 3); mat('Sign', 0x111111, 0.5, 0, 0xFFB347, 2); mat('Seat', 0x34486A, 0.9)
mat('Pole', 0xE0B020, 0.3, 0.4); mat('IntWall', 0x8E9298, 0.7, 0, 0x2A2622, 1); mat('IntLight', 0xFFF6E8, 0.5, 0, 0xFFF6E8, 3)
mat('Floor', 0x3A3B3E, 0.8); mat('Decal', 0xFFFFFF, 0.4, tex=DEC)

bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
def face(vs, m, out=None, uv=None):
    f = bm.faces.new(vs); f.material_index = MATS[m]; f.normal_update()
    if out is not None and f.normal.dot(Vector(out)) < 0: f.normal_flip()
    if uv:
        for l, (u, v) in zip(f.loops, uv): l[uvl].uv = (u, v)
    return f
def newfaces(before, m):
    for f in bm.faces:
        if f not in before: f.material_index = MATS[m]

# ---------- the body: one cross-section lofted along stations ----------
P = [(1.16, 0.22), (1.25, 0.32), (1.25, 1.00), (1.25, 1.22), (1.24, 2.72), (1.22, 3.00), (1.15, 3.19), (1.00, 3.30), (0.60, 3.37), (0.0, 3.39)]
TIP, TAIL, NOSE, TAILL = -7.5, 7.5, 1.6, 0.6
SECTIONS = [(-7.5, -2.0), (-1.7, 1.7), (2.0, 7.5)]
DOORS = [(-5.2, -3.9), (-0.65, 0.65), (3.2, 4.5)]                # kerb side (-X) only, like the real single-ended car
PILLARS = [-5.3, -4.55, -3.75, -2.9, -2.12, -1.58, -0.75, 0.75, 1.58, 2.12, 2.95, 3.85, 4.65, 5.45, 6.3]
def rake(z, front): return max(0.0, z - 1.15) * (0.20 if front else 0.07)
def station_t(y):
    if y < TIP + NOSE: return (TIP + NOSE - y) / NOSE, True
    if y > TAIL - TAILL: return (y - (TAIL - TAILL)) / TAILL, False
    return 0.0, True
def ringpos(y):
    t, front = station_t(y); sx = 1 - (0.20 * t ** 2.4 if front else 0.10 * t * t); pts = []
    for (x, z) in P:
        zz = z - 0.10 * t * t * max(0.0, (z - 2.9) / 0.49)
        yy = y + (rake(z, front) * t ** 1.5 if front else -rake(z, True) * 0.35 * t ** 1.5)
        pts.append((x * sx, yy, zz))
    R = pts; L = [(-x, yy, zz) for (x, yy, zz) in reversed(pts[:-1])]
    return R + L, t, sx
def side_mat(k, side, y0, y1, t):
    ym = (y0 + y1) / 2
    if k == 0: return 'Black'
    if side < 0 and k in (1, 2, 3):
        for a, b in DOORS:
            if a - 0.07 <= ym <= b + 0.07: return 'Black' if (ym < a or ym > b or k == 1) else 'Glass'
    if k == 3:
        if t >= 0.82: return 'White'                                     # white swoosh up the windscreen pillar
        if ym < -5.35: return 'Wind'                                     # cab side window: dark, the cab isn't modelled inside
        if any(abs(ym - p) < 0.065 for p in PILLARS): return 'Black'
        return 'Glass'
    if k in (2, 4): return 'White'
    return 'Red'

TIPRING = TAILRING = None
for (s0, s1) in SECTIONS:
    ys = {s0, s1}
    for a, b in DOORS: ys |= {a, b, a - 0.07, b + 0.07}
    for p in PILLARS: ys |= {p - 0.06, p + 0.06}
    if s0 == TIP: ys |= {TIP + NOSE - NOSE * t for t in (0, 0.3, 0.55, 0.75, 0.82, 0.9)} | {-5.35}
    if s1 == TAIL: ys |= {TAIL - TAILL + TAILL * t for t in (0, 0.4, 0.75)}
    ys = sorted(y for y in ys if s0 <= y <= s1)
    rings = []
    for y in ys:
        pts, t, sx = ringpos(y); rings.append(([bm.verts.new(p) for p in pts], y, t))
    for (ra, ya, ta), (rb, yb, tb) in zip(rings, rings[1:]):
        for s in range(18):
            k = s if s < 9 else 17 - s; side = 1 if s < 9 else -1
            c = (Vector(ra[s].co) + Vector(ra[s + 1].co)) / 2
            face([ra[s], ra[s + 1], rb[s + 1], rb[s]], side_mat(k, side, ya, yb, max(ta, tb)), (c.x, 0, c.z - 1.7))
        face([ra[18], ra[0], rb[0], rb[18]], 'Black', (0, 0, -1))
    if s0 == TIP: TIPRING = rings[0][0]
    if s1 == TAIL: TAILRING = rings[-1][0]

def cap(ring, front):
    N = 10; rows = []; sgn = -1 if front else 1
    for k in range(9):
        R, L = ring[k], ring[18 - k]; row = []
        bul = (0.26 if k <= 4 else 0.18) if front else 0.08
        for j in range(N + 1):
            u = -1 + 2 * j / N
            if j == 0: row.append(L); continue
            if j == N: row.append(R); continue
            x = R.co.x * u; y = R.co.y + sgn * bul * (1 - u * u); row.append(bm.verts.new((x, y, R.co.z)))
        rows.append(row)
    apex = ring[9]; out = (0, sgn, 0)
    def m(k, u):
        if k == 0: return 'Black'
        if front: return {1: 'Red', 2: 'Red', 3: 'Wind', 4: 'Wind'}.get(k, 'Red')
        if k in (3,) and abs(u) < 0.62: return 'Wind'
        return {2: 'White', 4: 'White'}.get(k, 'Red')
    for k in range(8):
        for j in range(N): face([rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j]], m(k, -1 + (2 * j + 1) / N), out)
    for j in range(N): face([rows[8][j], rows[8][j + 1], apex], 'Red', out)
cap(TIPRING, True); cap(TAILRING, False)

def front_y(x, z, lift=0.0):  # surface of the nose cap at (x, z), plus a lift toward the viewer
    t = 1.0; sx = 1 - 0.20; xw = 1.25 * sx; u = max(-1, min(1, x / xw))
    bul = 0.26 if z <= 2.72 else 0.18 if z >= 2.98 else 0.26 - 0.08 * (z - 2.72) / 0.26
    return TIP + rake(z, True) - bul * (1 - u * u) - lift

# ---------- interior: liner, floor, seats, poles, lights ----------
Q = [(1.17, 0.38), (1.17, 1.22), (1.16, 2.72), (1.12, 3.02), (0.9, 3.18), (0.35, 3.22), (0.0, 3.22)]
QM = ['IntWall', None, 'IntWall', 'IntWall', 'IntWall', 'IntLight']
def liner(y0, y1):
    ra = [bm.verts.new((x, y0, z)) for x, z in Q] + [bm.verts.new((-x, y0, z)) for x, z in reversed(Q[:-1])]
    rb = [bm.verts.new((x, y1, z)) for x, z in Q] + [bm.verts.new((-x, y1, z)) for x, z in reversed(Q[:-1])]
    n = len(Q) - 1
    for s in range(2 * n):
        k = s if s < n else 2 * n - 1 - s
        if QM[k] is None: continue
        c = (Vector(ra[s].co) + Vector(ra[s + 1].co)) / 2
        face([ra[s], ra[s + 1], rb[s + 1], rb[s]], QM[k], (-c.x, 0, 1.7 - c.z))
    fl = [bm.verts.new(p) for p in ((-1.17, y0, 0.38), (1.17, y0, 0.38), (1.17, y1, 0.38), (-1.17, y1, 0.38))]; face(fl, 'Floor', (0, 0, 1))
for (a, b) in ((-5.35, -2.0), (-1.7, 1.7), (2.0, 6.95)): liner(a, b)
for y, d, m in ((-5.35, 1, 'Black'), (6.95, -1, 'IntWall')):
    face([bm.verts.new(p) for p in ((-1.17, y, 0.38), (1.17, y, 0.38), (1.17, y, 3.22), (-1.17, y, 3.22))], m, (0, d, 0))

def box(c, s, m, bev=0.0, seg=2):
    before = set(bm.faces)
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1)))
    if bev > 0:
        vs = r['verts']; es = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=vs + es, offset=bev, segments=seg, affect='EDGES', profile=0.5)
    newfaces(before, m)
def rod(p0, p1, r, m, seg=8):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    rot = d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    before = set(bm.faces)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=L, matrix=Matrix.Translation((p0 + p1) / 2) @ rot)
    newfaces(before, m)

for y, face_dir in ((-3.35, 1), (-2.55, -1), (-1.25, 1), (1.15, -1), (2.6, 1), (5.05, -1), (5.85, 1), (6.55, -1)):
    for sx in (-1, 1):
        box((sx * 0.68, y, 0.5), (0.86, 0.46, 0.08), 'Seat', 0.02, 1)
        box((sx * 0.68, y + face_dir * 0.22, 0.78), (0.86, 0.08, 0.52), 'Seat', 0.02, 1)
for a, b in DOORS:
    for sx in (-0.42, 0.42): rod((sx, (a + b) / 2, 0.38), (sx, (a + b) / 2, 3.18), 0.02, 'Pole', 6)
for (a, b) in ((-5.3, -2.05), (-1.65, 1.65), (2.05, 6.9)):
    for sx in (-0.48, 0.48): rod((sx, a, 2.02), (sx, b, 2.02), 0.016, 'Pole', 6)

# ---------- bellows between sections ----------
for j0 in (-2.0, 1.7):
    rings = []
    for i in range(7):
        s = 0.95 if i % 2 == 0 else 0.91; y = j0 + 0.05 * i
        pts = [(x * s, y, 0.3 + (z - 0.3) * s) for x, z in P]; pts = pts + [(-x, yy, zz) for (x, yy, zz) in reversed(pts[:-1])]
        rings.append([bm.verts.new(p) for p in pts])
    for ra, rb in zip(rings, rings[1:]):
        for s in range(18):
            c = (Vector(ra[s].co) + Vector(ra[s + 1].co)) / 2; face([ra[s], ra[s + 1], rb[s + 1], rb[s]], 'Rubber', (c.x, 0, c.z - 1.7))

# ---------- roof: equipment fairings, HVAC, pantograph ----------
box((0, -4.0, 3.42), (1.64, 3.2, 0.36), 'Red', 0.14, 3); box((0, -4.0, 3.62), (1.0, 1.2, 0.06), 'Black', 0.02, 1)
box((0, 4.3, 3.42), (1.64, 3.8, 0.36), 'Red', 0.14, 3); box((0, 4.9, 3.62), (1.0, 1.4, 0.06), 'Black', 0.02, 1)
box((0, 0.0, 3.43), (1.1, 1.3, 0.12), 'Black', 0.03, 1)
for x in (-0.38, 0.38):
    for y in (-0.45, 0.45): rod((x, y, 3.49), (x, y, 3.6), 0.05, 'Steel', 8)
box((0, 0.0, 3.63), (0.9, 1.1, 0.06), 'Steel', 0.01, 1)
for x in (-0.2, 0.2): rod((x, -0.45, 3.68), (0, 0.55, 4.55), 0.035, 'Steel', 8)
rod((0, 0.55, 4.55), (0, -0.22, 5.47), 0.026, 'Steel', 8); rod((0, -0.3, 3.7), (0, 0.4, 4.4), 0.02, 'Black', 6)
rod((-0.8, -0.22, 5.49), (0.8, -0.22, 5.49), 0.028, 'Black', 8); box((0, -0.22, 5.54), (1.3, 0.07, 0.04), 'Rubber')
for sx in (-1, 1): rod((sx * 0.78, -0.22, 5.5), (sx * 0.98, -0.22, 5.36), 0.018, 'Black', 6)

# ---------- running gear peeking under the skirts ----------
for yb in (-4.3, 0.0, 4.3):
    box((0, yb, 0.36), (1.7, 2.1, 0.28), 'Rubber', 0.03, 1)
    for dy in (-0.75, 0.75):
        for sx in (-0.72, 0.72): rod((sx - 0.05, yb + dy, 0.3), (sx + 0.05, yb + dy, 0.3), 0.3, 'Steel', 14)

# ---------- nose: headlights, markers, sign, wiper, mirrors ----------
def front_strip(z0, z1, xm, lift, m, n=12):
    vs = [[bm.verts.new((x, front_y(x, z, lift), z)) for x in [-xm + 2 * xm * j / n for j in range(n + 1)]] for z in (z0, z1)]
    for j in range(n): face([vs[0][j], vs[0][j + 1], vs[1][j + 1], vs[1][j]], m, (0, -1, 0))
front_strip(0.24, 0.52, 0.98, 0.012, 'Black')                    # bumper
front_strip(0.66, 0.90, 1.0, 0.006, 'Black')                     # headlight band
for sx in (-1, 1):
    x = sx * 0.78; box((x, front_y(x, 0.78) + 0.02, 0.78), (0.46, 0.08, 0.17), 'Black', 0.03, 2)
    for dx in (-0.1, 0.1): rod((x + dx, front_y(x + dx, 0.78) - 0.01, 0.78), (x + dx, front_y(x + dx, 0.78) - 0.03, 0.78), 0.055, 'Head', 12)
    rod((sx * 0.92, front_y(sx * 0.92, 3.08) - 0.005, 3.08), (sx * 0.92, front_y(sx * 0.92, 3.08) - 0.03, 3.08), 0.035, 'Head', 8)
    rod((sx * 1.02, front_y(sx * 1.02, 0.55) - 0.0, 0.55), (sx * 1.02, front_y(sx * 1.02, 0.55) - 0.025, 0.55), 0.03, 'Marker', 8)
    rod((sx * 1.10, -6.95, 2.62), (sx * 1.36, -6.92, 2.62), 0.02, 'Black', 6); box((sx * 1.4, -6.92, 2.6), (0.1, 0.2, 0.15), 'Black', 0.03, 1)
    rod((sx * 1.14, TAIL - 0.08, 0.8), (sx * 1.14, TAIL + 0.0, 0.8), 0.05, 'Tail', 8)
sv = [[bm.verts.new((x, front_y(x, z, 0.012), z)) for x in [-0.72 + 1.44 * j / 10 for j in range(11)]] for z in (2.76, 2.95)]
for j in range(10): face([sv[0][j], sv[0][j + 1], sv[1][j + 1], sv[1][j]], 'Sign', (0, -1, 0), [(j / 10, 0), ((j + 1) / 10, 0), ((j + 1) / 10, 1), (j / 10, 1)])
rod((-0.05, front_y(-0.05, 1.36, 0.015), 1.36), (-0.85, front_y(-0.85, 1.5, 0.015), 1.5), 0.012, 'Black', 5)
rod((0.85, front_y(0.85, 1.36, 0.015), 1.36), (0.08, front_y(0.08, 1.5, 0.015), 1.5), 0.012, 'Black', 5)

# ---------- decals: TTC badge, fleet numbers, door buttons ----------
def px(x0, y0, x1, y1): return (x0 / 512, 1 - y1 / 256, x1 / 512, 1 - y0 / 256)
BADGE, NUMD, NUMW, BTN = px(14, 22, 242, 106), px(290, 28, 478, 100), px(46, 160, 210, 228), px(300, 150, 470, 234)
def decal(side, yc, zc, w, h, r, xoff):
    u0, v0, u1, v1 = r; x = side * xoff
    a, b = (yc - w / 2, yc + w / 2) if side > 0 else (yc + w / 2, yc - w / 2)
    face([bm.verts.new(p) for p in ((x, a, zc - h / 2), (x, b, zc - h / 2), (x, b, zc + h / 2), (x, a, zc + h / 2))], 'Decal', (side, 0, 0), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
for side in (-1, 1):
    decal(side, -2.75, 2.86, 0.62, 0.23, BADGE, 1.238); decal(side, 4.9, 2.86, 0.62, 0.23, BADGE, 1.238)
    decal(side, -6.05, 1.11, 0.4, 0.15, NUMD, 1.256)
for a, b in DOORS: decal(-1, b + 0.035, 1.3, 0.055, 0.1, BTN, 1.256)
yn = front_y(0, 1.11, 0.008)
face([bm.verts.new(p) for p in ((-0.22, yn, 1.04), (0.22, yn, 1.04), (0.22, yn, 1.18), (-0.22, yn, 1.18))], 'Decal', (0, -1, 0), [(NUMW[0], NUMW[1]), (NUMW[2], NUMW[1]), (NUMW[2], NUMW[3]), (NUMW[0], NUMW[3])])

# ---------- object, shading, export ----------
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
me = bpy.data.meshes.new('Flexity'); bm.to_mesh(me); bm.free()
for m in ORDER: me.materials.append(m)
for p in me.polygons: p.use_smooth = True
if hasattr(me, 'use_auto_smooth'): me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(32)
ob = bpy.data.objects.new('Flexity', me); bpy.context.scene.collection.objects.link(ob)
print('TRIS', sum(len(p.vertices) - 2 for p in me.polygons), 'VERTS', len(me.vertices))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_materials='EXPORT')
print('OUT', OUT)
