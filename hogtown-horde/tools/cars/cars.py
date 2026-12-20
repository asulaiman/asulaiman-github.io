# Hogtown Horde cars, built from scratch: blender -b -P cars.py -- cars.glb [kind ...]
# Four bodies (sedan, suv, ev, compact). Each is lofted from side, plan and beltline curves into smooth sections with tumblehome,
# then has its wheel arches cut with booleans. Glass, lamps, grille, seams and trim are patches projected onto that body by ray casts,
# so they follow its curvature exactly. Blender coordinates: X = right, Y = forward (the nose), Z = up; origin on the ground at the
# centre of the car. One object per kind ('Car_sedan', ...) with child 'Plate_*' quads that carry UVs for the game's plate textures.
# Paint carries a vertex colour (fake ambient occlusion: dark low down and round the arches) that the game multiplies into the paint.
import bpy, bmesh, math, sys, os
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

def lin(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c] + [1]
MAT = {}
def mat(name, col, rough=0.5, metal=0.0, emit=None, k=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit is not None: b.inputs['Emission Color'].default_value = lin(emit); b.inputs['Emission Strength'].default_value = k
    MAT[name] = m
def mats():
    mat('Paint', 0xA8ADB3, 0.3, 0.5); mat('Glass', 0x10151D, 0.06, 0.9); mat('Trim', 0x111214, 0.6); mat('Chrome', 0xD0D4D8, 0.12, 1.0)
    mat('Tyre', 0x0D0E0F, 0.88); mat('Rim', 0x9AA0A8, 0.25, 1.0); mat('Brake', 0x3A3C40, 0.5, 0.8); mat('LampLens', 0x23272D, 0.08, 0.9)
    mat('LampW', 0xF4F6FA, 0.2, 0, 0xF4F8FF, 4); mat('LampR', 0x8A0A0A, 0.2, 0, 0xD01818, 3); mat('Amber', 0xC07010, 0.2, 0, 0xFFA020, 2)
    mat('Grille', 0x0C0D0F, 0.35, 0.3); mat('Plate', 0xF0F0EC, 0.5)

def pchip(keys):
    xs, ys = [k[0] for k in keys], [k[1] for k in keys]; n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]; m = [d[0]] + [0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 3 * (d[i - 1] + d[i]) / ((2 * d[i] + d[i - 1]) / d[i - 1] + (d[i] + 2 * d[i - 1]) / d[i]) if False else (0 if d[i - 1] * d[i] <= 0 else 2 / (1 / d[i - 1] + 1 / d[i]))
    def f(x):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        i = max(j for j in range(n - 1) if xs[j] <= x); h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
        return (2 * t ** 3 - 3 * t * t + 1) * ys[i] + (t ** 3 - 2 * t * t + t) * h * m[i] + (-2 * t ** 3 + 3 * t * t) * ys[i + 1] + (t ** 3 - t * t) * h * m[i + 1]
    return f
def ss(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

# ---------------- specs: lengths in metres; y keys run tail (-) to nose (+) ----------------
SPECS = {
 'sedan': dict(L=4.75, wheels=(1.42, -1.43), r=0.33, track=0.79,
   top=[(-2.375, 0.70), (-2.34, 0.90), (-2.22, 0.985), (-1.75, 1.01), (-1.3, 1.04), (-0.55, 1.39), (-0.1, 1.44), (0.4, 1.42), (1.2, 1.0), (1.6, 0.94), (2.1, 0.86), (2.3, 0.77), (2.375, 0.62)],
   bot=[(-2.375, 0.36), (-2.25, 0.25), (-1.9, 0.19), (1.9, 0.19), (2.25, 0.23), (2.375, 0.30)],
   wid=[(-2.375, 0.66), (-2.32, 0.82), (-2.1, 0.885), (-1.4, 0.905), (0.0, 0.91), (1.5, 0.905), (2.05, 0.88), (2.3, 0.8), (2.375, 0.64)],
   belt=[(-2.375, 0.8), (-1.3, 0.99), (0.0, 0.965), (1.2, 0.935), (2.375, 0.72)],
   ws=(1.2, 0.4), rw=(-0.55, -1.3), yB=-0.02, yRD=-1.05, pa=0.1, pc=0.16,
   head=(0.42, 0.84, 0.62, 0.66, 0.70, 0.76), tail=(0.5, 0.86, 0.84, 0.86, 0.93, 0.95), bar=(0.875, 0.895), grille=(0.4, 0.36, 0.6), intake=(0.62, 0.24, 0.31),
   fplate=0.33, rplate=0.6),
 'suv': dict(L=4.65, wheels=(1.37, -1.38), r=0.36, track=0.81, clad=True, rails=True,
   top=[(-2.325, 0.62), (-2.31, 0.98), (-2.27, 1.12), (-2.2, 1.2), (-2.05, 1.64), (-1.6, 1.7), (0.2, 1.72), (0.55, 1.67), (1.25, 1.1), (1.6, 1.05), (2.1, 0.98), (2.28, 0.86), (2.325, 0.72)],
   bot=[(-2.325, 0.46), (-2.2, 0.3), (-1.85, 0.23), (1.85, 0.23), (2.2, 0.28), (2.325, 0.40)],
   wid=[(-2.325, 0.72), (-2.27, 0.86), (-2.0, 0.92), (0.0, 0.93), (1.6, 0.925), (2.1, 0.9), (2.28, 0.84), (2.325, 0.7)],
   belt=[(-2.325, 1.0), (-2.1, 1.12), (-1.2, 1.12), (0.0, 1.1), (1.25, 1.07), (2.325, 0.82)],
   ws=(1.25, 0.55), rw=(-2.05, -2.24), yB=0.05, yRD=-1.0, pa=0.1, pc=0.22,
   head=(0.4, 0.86, 0.8, 0.84, 0.88, 0.95), tail=(0.55, 0.9, 1.02, 1.02, 1.12, 1.16), bar=None, grille=(0.48, 0.46, 0.8), intake=(0.66, 0.3, 0.38),
   fplate=0.42, rplate=0.78),
 'ev': dict(L=4.72, wheels=(1.44, -1.44), r=0.345, track=0.8, glassroof=True, flush=True,
   top=[(-2.36, 0.66), (-2.32, 0.9), (-2.2, 0.99), (-1.6, 1.1), (-1.0, 1.38), (-0.35, 1.55), (0.25, 1.56), (0.65, 1.48), (1.3, 1.0), (1.75, 0.9), (2.15, 0.78), (2.3, 0.68), (2.36, 0.52)],
   bot=[(-2.36, 0.36), (-2.22, 0.24), (-1.9, 0.19), (1.9, 0.19), (2.22, 0.22), (2.36, 0.28)],
   wid=[(-2.36, 0.64), (-2.3, 0.83), (-2.05, 0.91), (-1.2, 0.925), (0.0, 0.93), (1.6, 0.92), (2.1, 0.89), (2.3, 0.8), (2.36, 0.62)],
   belt=[(-2.36, 0.8), (-1.6, 1.04), (0.0, 1.03), (1.3, 0.97), (2.36, 0.64)],
   ws=(1.3, 0.55), rw=(-0.45, -1.55), yB=0.0, yRD=-1.1, pa=0.1, pc=0.14,
   head=(0.5, 0.86, 0.6, 0.64, 0.66, 0.7), tail=(0.45, 0.88, 0.9, 0.9, 0.96, 0.97), bar=(0.925, 0.94), grille=None, intake=(0.6, 0.24, 0.33),
   fplate=0.32, rplate=0.62),
 'compact': dict(L=3.65, wheels=(1.22, -1.21), r=0.3, track=0.71,
   top=[(-1.825, 0.62), (-1.81, 0.9), (-1.77, 1.02), (-1.7, 1.12), (-1.55, 1.42), (-1.2, 1.47), (0.1, 1.49), (0.45, 1.43), (1.0, 0.99), (1.35, 0.91), (1.65, 0.8), (1.79, 0.7), (1.825, 0.58)],
   bot=[(-1.825, 0.38), (-1.7, 0.24), (-1.45, 0.18), (1.45, 0.18), (1.7, 0.22), (1.825, 0.30)],
   wid=[(-1.825, 0.62), (-1.78, 0.76), (-1.55, 0.81), (0.0, 0.82), (1.2, 0.815), (1.6, 0.79), (1.78, 0.73), (1.825, 0.6)],
   belt=[(-1.825, 0.86), (-1.7, 0.96), (0.0, 0.95), (1.0, 0.92), (1.825, 0.72)],
   ws=(1.0, 0.45), rw=(-1.55, -1.76), yB=-0.1, yRD=None, pa=0.09, pc=0.2,
   head=(0.38, 0.76, 0.6, 0.64, 0.7, 0.77), tail=(0.5, 0.78, 0.84, 0.84, 1.02, 1.05), bar=None, grille=(0.36, 0.36, 0.56), intake=(0.55, 0.22, 0.3),
   fplate=0.33, rplate=0.66),
}

class Mesh:
    def __init__(s): s.bm = bmesh.new(); s.mi = {}
    def face(s, vs, m):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.material_index = list(MAT).index(m); return f
    def lathe(s, c, prof, m, seg, ax=V((1, 0, 0))):
        rows = [[s.bm.verts.new(c + V((x, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg)))) for k in range(seg)] for r, x in prof]
        for i in range(len(rows) - 1):
            for k in range(seg): s.face([rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]], m)
        return rows
    def box(s, c, h, m, rot=None):
        rot = rot or Matrix.Identity(3); c = V(c)
        vs = [s.bm.verts.new(c + rot @ V((sx * h[0], sy * h[1], sz * h[2]))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): s.face([vs[i] for i in q], m)
    def tube(s, a, b, r, m, seg=6):
        a, b = V(a), V(b); t = (b - a).normalized(); n = t.orthogonal().normalized(); bb = t.cross(n)
        ra = [s.bm.verts.new(a + r * (math.cos(2 * math.pi * k / seg) * n + math.sin(2 * math.pi * k / seg) * bb)) for k in range(seg)]
        rb = [s.bm.verts.new(b + r * (math.cos(2 * math.pi * k / seg) * n + math.sin(2 * math.pi * k / seg) * bb)) for k in range(seg)]
        for k in range(seg): s.face([ra[k], ra[(k + 1) % seg], rb[(k + 1) % seg], rb[k]], m)
        s.face(list(reversed(ra)), m); s.face(rb, m)
    def ellip(s, c, h, m, rot=None, back=None, us=14, vs=8):
        rot = rot or Matrix.Identity(3); new = bmesh.ops.create_uvsphere(s.bm, u_segments=us, v_segments=vs, radius=1.0)['verts']
        for v in new:
            p = V((v.co.x * h[0], v.co.y * h[1], v.co.z * h[2]))
            if back is not None and p.y < -back: p.y = -back
            v.co = V(c) + rot @ p
        for f in {f for v in new for f in v.link_faces}: f.material_index = list(MAT).index(m)

def body(sp):
    L = sp['L']; top, bot, wid, belt = (pchip(sp[k]) for k in ('top', 'bot', 'wid', 'belt'))
    def section(y):
        zb, zt, w = bot(y), top(y), wid(y); zs = min(belt(y), zt - 0.035); h = zt - zs; cab = ss(0.08, 0.3, h); wr = w * (0.955 - 0.2 * cab)
        pts = [(0, zb), (0.55 * w, zb), (0.86 * w, zb + 0.008), (0.955 * w, zb + 0.05), (0.995 * w, zb + 0.16 * (zs - zb)), (w, zb + 0.45 * (zs - zb)),
               (0.995 * w, zs - 0.09), (0.975 * w, zs - 0.025), (0.955 * w, zs), (0.94 * w, zs + 0.012)]
        for k in (1, 2, 3): pts.append((lerp(0.94 * w, wr, k / 3), zs + 0.012 + (0.86 * h - 0.012) * k / 3))
        pts += [(0.93 * wr, zs + 0.95 * h), (0.78 * wr, zt - 0.01), (0.5 * wr, zt - 0.002), (0, zt)]
        out = [pts[0]]                                                                       # Catmull-Rom, one extra point per span
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = (V(pts[max(i - 1, 0)]), V(pts[i]), V(pts[i + 1]), V(pts[min(i + 2, len(pts) - 1)]))
            m = 0.5 * (p1 + p2) + 0.0625 * ((p1 - p0) + (p2 - p3)) * 1.0; out += [(m.x, m.y), pts[i + 1]]
        return out, dict(zb=zb, zt=zt, w=w, zs=zs, h=h, wr=wr)
    M = Mesh(); N = 66; rings = []
    for i in range(N + 1):
        u = -1 + 2 * i / N; y = L / 2 * math.sin(math.pi / 2 * u) * 0.9995
        sec, _ = section(y); full = [(x, z) for x, z in sec] + [(-x, z) for x, z in reversed(sec[1:-1])]
        rings.append([M.bm.verts.new(V((x, y, z))) for x, z in full])
    n = len(rings[0])
    for i in range(N):
        for k in range(n): M.face([rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]], 'Paint')
    for ring, sgn in ((rings[0], -1), (rings[-1], 1)):                                    # bulged end caps: concentric rings, then a small fan
        c = sum((v.co for v in ring), V()) / n; prev = ring
        for t in (0.8, 0.55, 0.3, 0.1):
            nxt = [M.bm.verts.new(c + (v.co - c) * t + V((0, sgn * 0.04 * (1 - t * t), 0))) for v in ring]
            for k in range(n): M.face([prev[k], prev[(k + 1) % n], nxt[(k + 1) % n], nxt[k]][::(-1 if sgn > 0 else 1)], 'Paint')
            prev = nxt
        cv = M.bm.verts.new(c + V((0, sgn * 0.04, 0)))
        for k in range(n): M.face([prev[k], prev[(k + 1) % n], cv][::(-1 if sgn > 0 else 1)], 'Paint')
    bmesh.ops.recalc_face_normals(M.bm, faces=M.bm.faces)
    return M, section, (top, bot, wid, belt)

def to_obj(M, name):
    me = bpy.data.meshes.new(name); M.bm.to_mesh(me); M.bm.free()
    for m in MAT.values(): me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

def wheel(sp):
    """Tyre with a rounded shoulder, an alloy rim with five split spokes, disc, caliper and lug nuts; the face points +X."""
    D = Mesh(); r = sp['r']; c = V(); rim = r * 0.7; tw = 0.115; sx = 1
    prof = [(rim, -tw * 0.92), (r * 0.82, -tw), (r * 0.95, -tw * 0.96), (r, -tw * 0.7), (r, tw * 0.7), (r * 0.95, tw * 0.96), (r * 0.82, tw), (rim, tw * 0.92)]
    D.lathe(c, prof, 'Tyre', 32)
    D.lathe(c, [(rim, tw * 0.92), (rim * 0.96, tw * 0.95), (rim * 0.92, tw * 0.8), (rim * 0.92, -tw * 0.6)], 'Rim', 32)
    D.lathe(c, [(rim * 0.92, -tw * 0.55), (0.0, -tw * 0.55)], 'Trim', 20)
    D.lathe(c, [(rim * 0.86, tw * 0.1), (rim * 0.86, tw * 0.2)], 'Brake', 24)
    D.lathe(c, [(rim * 0.86, tw * 0.2), (rim * 0.3, tw * 0.2)], 'Brake', 24)
    for k in range(5):
        for dd in (-0.11, 0.11):
            a = 2 * math.pi * k / 5 + dd; ca, sa = math.cos(a), math.sin(a)
            D.box(c + V((tw * 0.62, ca * rim * 0.52, sa * rim * 0.52)), (0.016, rim * 0.42, 0.012), 'Rim', Matrix.Rotation(a, 3, 'X') @ Matrix.Rotation(0.12, 3, 'Z'))
    D.lathe(c, [(0.0, tw * 0.72), (rim * 0.24, tw * 0.7), (rim * 0.28, tw * 0.55)], 'Rim', 16)
    D.box(c + V((tw * 0.3, -0.06, rim * 0.62)), (0.03, 0.05, 0.03), 'Brake')
    for k in range(5):
        a = 2 * math.pi * k / 5 + math.pi / 5; D.tube(c + V((tw * 0.62, rim * 0.16 * math.cos(a), rim * 0.16 * math.sin(a))), c + V((tw * 0.76, rim * 0.16 * math.cos(a), rim * 0.16 * math.sin(a))), 0.011, 'Chrome')
    return D

def build(kind):
    sp = SPECS[kind]; M, section, (top, bot, wid, belt) = body(sp); ob = to_obj(M, 'Car_' + kind)
    r = sp['r']; ra = r + 0.045
    for yw in sp['wheels']:                                                                  # wheel arches
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=ra, depth=0.6, location=(sx * (wid(yw) + 0.12), yw, r - 0.01), rotation=(0, math.pi / 2, 0))
            cut = bpy.context.active_object; md = ob.modifiers.new('arch', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
            bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=md.name); bpy.data.objects.remove(cut, do_unlink=True)
    bm = bmesh.new(); bm.from_mesh(ob.data); tree = BVHTree.FromBMesh(bm)
    D = Mesh(); D.bm = bm                                                                    # add the details to the same mesh
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.z < -0.75: f.material_index = list(MAT).index('Trim')                    # underside
        for yw in sp['wheels']:                                                              # the cut arch tunnels: black liners
            if math.hypot(c.y - yw, c.z - (r - 0.01)) < ra + 0.004 and abs(c.x) > 0.45 * wid(yw): f.material_index = list(MAT).index('Trim')
    def hit(o, d, far=10):
        loc, nrm, i, dist = tree.ray_cast(V(o), V(d).normalized(), far)
        if loc is not None and nrm.dot(V(d).normalized()) > -0.1: return None, None            # grazing or back-facing: a ray that slipped past
        return (loc, nrm) if loc is not None else (None, None)
    def patch(fn, nu, nv, d, m, off, far=4.8):
        """fn(u, v) -> a point on the ray's line; rays travel along d; the patch sits off the body along the surface normal."""
        P = [[None] * (nu + 1) for _ in range(nv + 1)]
        for j in range(nv + 1):
            for i in range(nu + 1):
                q = V(fn(i / nu, j / nv)); loc, nrm = hit(q - V(d).normalized() * 3, d, far)
                if loc is not None: P[j][i] = bm.verts.new(loc + nrm * off)
        for j in range(nv):
            for i in range(nu):
                q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
                if all(q) and (q[1].co - q[0].co).cross(q[3].co - q[0].co).length > 1e-7 or all(q) and (q[2].co - q[1].co).cross(q[0].co - q[1].co).length > 1e-7:
                    f = D.face(q, m)
                    if f: f.normal_update()
                    if f and f.normal.dot(V(d)) > 0: f.normal_flip()
        return P
    zs = lambda y: min(belt(y), top(y) - 0.035)
    def roofside(y): s, g = section(y); return g['zs'] + 0.86 * g['h']
    ws0, ws1 = sp['ws']; rw0, rw1 = sp['rw']; pa, pc = sp['pa'], sp['pc']
    zA0, zA1 = zs(ws0), roofside(ws1); zC0, zC1 = zs(rw1), roofside(rw0)
    def zA(y): return zA0 + (ws0 - pa - y) / (ws0 - ws1) * (zA1 - zA0)
    def zC(y): return zC0 + (y - (rw1 + pc)) / (rw0 - rw1) * (zC1 - zC0)
    # side glass with a black surround and the B-pillar
    for sx in (-1, 1):
        for m, ins, off in (('Trim', 0.0, 0.003), ('Glass', 0.022, 0.005)):
            y0, y1 = ws0 - pa - ins * 1.4, rw1 + pc + ins * 1.4
            def fn(u, v, ins=ins, y0=y0, y1=y1):
                y = lerp(y0, y1, u); lo = zs(y) + 0.018 + ins; hi = max(lo, min(roofside(y) - 0.045 - ins, zA(y) - ins * 1.3, zC(y) - ins * 1.3)); return (sx * 2, y, lerp(lo, hi, v))
            patch(fn, 40, 6, (-sx, 0, 0), m, off)
        patch(lambda u, v: (sx * 2, sp['yB'] + lerp(-0.05, 0.05, u), lerp(zs(sp['yB']) + 0.02, roofside(sp['yB']) - 0.04, v)), 2, 6, (-sx, 0, 0), 'Trim', 0.0065)
    # windshield, rear glass, glass roof: along the chord of the side profile, across the car
    def chord_patch(ya, yb, m, off, inset, nu=14, nv=16):
        za, zb_ = top(ya), top(yb); t = V((0, yb - ya, zb_ - za)).normalized(); nrm = V((0, -t.z, t.y))
        if nrm.z < 0: nrm = -nrm
        def fn(u, v):
            y = lerp(ya, yb, u); g = section(y)[1]; xe = g['wr'] * 0.97 - inset; return (lerp(-xe, xe, v), y, top(y))
        return patch(fn, nu, nv, -nrm, m, off)
    chord_patch(ws0 - 0.03, ws1 + 0.02, 'Trim', 0.003, 0.0); chord_patch(ws0 - 0.06, ws1 + 0.045, 'Glass', 0.005, 0.045)
    chord_patch(rw0 - 0.02, rw1 + 0.02, 'Trim', 0.003, 0.0); chord_patch(rw0 - 0.045, rw1 + 0.04, 'Glass', 0.005, 0.05)
    if sp.get('glassroof'): chord_patch(ws1 - 0.02, rw0 + 0.06, 'Glass', 0.004, 0.08, 16, 10)
    # nose: headlights (lens, DRL along the top edge, projector), indicators, grille with slats, lower intake, front plate
    yF = sp['L'] / 2 + 1; yR = -yF
    x0, x1, zl0, zl1, zh0, zh1 = sp['head']
    for sx in (-1, 1):
        lam = lambda u, v, a=0, b=1: (sx * lerp(x0, x1, u), yF, lerp(lerp(zl0, zl1, u), lerp(zh0, zh1, u), lerp(a, b, v)))
        patch(lambda u, v: lam(u, v), 10, 4, (0, -1, 0), 'LampLens', 0.004)
        patch(lambda u, v: lam(u, v, 0.72, 0.9), 10, 1, (0, -1, 0), 'LampW', 0.006)
        patch(lambda u, v: (sx * lerp(x1 - 0.06, x1 - 0.005, u), yF, lerp(zl1 + 0.005, lerp(zl1, zh1, 0.45), v)), 2, 2, (0, -1, 0), 'Amber', 0.006)
        for k in range(2 if kind != 'compact' else 1):                                       # projector lenses
            cx = sx * lerp(x0, x1, 0.3 + 0.25 * k); cz = lerp(lerp(zl0, zl1, 0.3 + 0.25 * k), lerp(zh0, zh1, 0.3 + 0.25 * k), 0.38); rr = (zh0 - zl0) * 0.26
            patch(lambda u, v: (cx + rr * v * math.cos(2 * math.pi * u), yF, cz + rr * v * math.sin(2 * math.pi * u)), 12, 1, (0, -1, 0), 'LampW', 0.007)
    if sp['grille']:
        gw, gz0, gz1 = sp['grille']
        patch(lambda u, v: (lerp(-gw, gw, u), yF, lerp(gz0, gz1, v)), 12, 4, (0, -1, 0), 'Grille', 0.004)
        for k in range(1, 4):
            z = lerp(gz0, gz1, k / 4); patch(lambda u, v: (lerp(-gw * 0.96, gw * 0.96, u), yF, z + lerp(-0.006, 0.006, v)), 12, 1, (0, -1, 0), 'Chrome' if kind != 'suv' else 'Trim', 0.008)
        patch(lambda u, v: (lerp(-gw - 0.015, gw + 0.015, u), yF, gz1 + lerp(0.0, 0.016, v)), 12, 1, (0, -1, 0), 'Chrome', 0.006)
    iw, iz0, iz1 = sp['intake']
    patch(lambda u, v: (lerp(-iw, iw, u), yF, lerp(iz0, iz1, v)), 12, 2, (0, -1, 0), 'Grille', 0.004)
    # tail: lamps, light bar, rear plate recess
    x0, x1, zl0, zl1, zh0, zh1 = sp['tail']
    for sx in (-1, 1):
        patch(lambda u, v: (sx * lerp(x0, x1, u), yR, lerp(lerp(zl0, zl1, u), lerp(zh0, zh1, u), v)), 10, 3, (0, 1, 0), 'LampR', 0.004)
        patch(lambda u, v: (sx * lerp(x0 + 0.03, x1 - 0.04, u), yR, lerp(lerp(zl0, zl1, u), lerp(zh0, zh1, u), lerp(0.42, 0.58, v))), 8, 1, (0, 1, 0), 'LampLens', 0.006)
    if sp['bar']: patch(lambda u, v: (lerp(-x0, x0, u), yR, lerp(sp['bar'][0], sp['bar'][1], v)), 14, 1, (0, 1, 0), 'LampR', 0.004)
    patch(lambda u, v: (lerp(-0.7 * sp['wid'][3][1], 0.7 * sp['wid'][3][1], u), yR, lerp(bot(-sp['L'] / 2 + 0.05) + 0.02, bot(-sp['L'] / 2 + 0.05) + 0.11, v)), 12, 2, (0, 1, 0), 'Trim', 0.004)
    # sides: door seams, handles, belt moulding, SUV cladding
    for sx in (-1, 1):
        for ys in [ws0 - pa + 0.02, sp['yB']] + ([sp['yRD']] if sp['yRD'] else []):
            patch(lambda u, v, ys=ys: (sx * 2, ys + lerp(-0.003, 0.003, u), lerp(bot(ys) + 0.09, zs(ys) + 0.012, v)), 1, 8, (-sx, 0, 0), 'Trim', 0.0012)
        for yh in [sp['yB'] + 0.2] + ([sp['yRD'] + 0.2] if sp['yRD'] else []):
            patch(lambda u, v, yh=yh: (sx * 2, yh + lerp(-0.075, 0.075, u), zs(yh) - 0.085 + lerp(-0.012, 0.012, v)), 3, 1, (-sx, 0, 0), 'Trim' if sp.get('flush') else 'Chrome', 0.006)
        if sp.get('clad'):
            for yw in sp['wheels']:
                patch(lambda u, v, yw=yw: (sx * 2, yw + (ra + 0.005 + 0.06 * v) * math.cos(math.pi * u), r - 0.01 + (ra + 0.005 + 0.06 * v) * math.sin(math.pi * u)), 20, 1, (-sx, 0, 0), 'Trim', 0.004)
            patch(lambda u, v: (sx * 2, lerp(sp['wheels'][1] + ra + 0.03, sp['wheels'][0] - ra - 0.03, u), lerp(bot(0) + 0.03, bot(0) + 0.15, v)), 10, 2, (-sx, 0, 0), 'Trim', 0.004)
        else:                                                                                # a black sill between the arches
            patch(lambda u, v: (sx * 2, lerp(sp['wheels'][1] + ra + 0.01, sp['wheels'][0] - ra - 0.01, u), lerp(bot(0) + 0.012, bot(0) + 0.075, v)), 10, 2, (-sx, 0, 0), 'Trim', 0.003)
    # mirrors, wipers, aerial, roof rails
    for sx in (-1, 1):
        y = ws0 - pa - 0.03; w = wid(y) * 0.985; z = zs(y) + 0.085; R = Matrix.Rotation(-sx * 0.14, 3, 'Z')   # housing, glass, stalk
        D.ellip((sx * (w + 0.135), y, z), (0.105, 0.058, 0.062), 'Paint', R, back=0.018)
        D.box((sx * (w + 0.137), y - 0.0185, z), (0.09, 0.0015, 0.047), 'Glass', R)
        D.tube((sx * (w - 0.03), y + 0.02, z - 0.045), (sx * (w + 0.06), y + 0.004, z - 0.03), 0.017, 'Trim', 8)
        a = hit((sx * 0.5, ws0 - 0.03, 3), (0, 0, -1))[0]; b = hit((sx * 0.5 - 0.48, ws0 - 0.08, 3), (0, 0, -1))[0]
        if a and b: D.tube(a + V((0, 0, 0.012)), b + V((0, 0, 0.012)), 0.007, 'Trim')
    p = hit((0, rw0 + 0.15, 3), (0, 0, -1))[0]
    if p: D.box(p + V((0, 0, 0.03)), (0.025, 0.07, 0.03), 'Trim')
    if sp.get('rails'):
        for sx in (-1, 1):
            pts = [hit((sx * (section(y)[1]['wr'] * 0.85), y, 3), (0, 0, -1))[0] for y in [lerp(ws1 - 0.05, rw0 + 0.08, t / 8) for t in range(9)]]
            pts = [q + V((0, 0, 0.045)) for q in pts if q]
            for a, b in zip(pts, pts[1:]): D.tube(a, b, 0.014, 'Trim')
            for q in (pts[0], pts[-1]): D.box(q - V((0, 0, 0.022)), (0.016, 0.03, 0.022), 'Trim')
    bm.to_mesh(ob.data); bm.free()
    me = ob.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])                                # the boolean cutters brought UVs the body never uses
    for p in me.polygons: p.use_smooth = True
    me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(32)
    # fake AO for the paint: darker low down, inside the arches' reach, and under the beltline overhang
    ca = me.color_attributes.new('AO', 'BYTE_COLOR', 'POINT'); zb0 = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        y, z = v.co.y, v.co.z; k = lerp(0.5, 1.0, ss(zb0, zb0 + 0.45, z))
        for yw in sp['wheels']:
            dd = math.hypot(y - yw, z - (r - 0.01)) - ra; k *= lerp(0.55, 1.0, ss(0.0, 0.16, dd))
        ca.data[v.index].color = (k, k, k, 1)
    me.color_attributes.active_color = ca
    # plates: separate quads with UVs
    for nm, yy, z, d in (('front', yF, sp['fplate'], (0, -1, 0)), ('rear', yR, sp['rplate'], (0, 1, 0))):
        loc, nrm = hit((0, yy - V(d).y * 3 + V(d).y * 3, z) if False else (0, yy, z), d)
        if loc is None: continue
        pm = bmesh.new(); t = V((1, 0, 0)); up = nrm.cross(t).normalized() * (1 if nrm.y > 0 else -1); c = loc + nrm * 0.012
        vs = [pm.verts.new(c + sx_ * 0.25 * t + sz_ * 0.094 * up) for sx_, sz_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]   # 2.67:1, the game's plate texture
        f = pm.faces.new(vs if nrm.y > 0 else list(reversed(vs))); uv = pm.loops.layers.uv.new('UVMap')
        for l in f.loops:
            co = l.vert.co - c; l[uv].uv = ((co.dot(t) / 0.5 + 0.5) if nrm.y > 0 else (0.5 - co.dot(t) / 0.5), co.dot(up) / 0.188 + 0.5)
        pme = bpy.data.meshes.new('Plate_' + nm); pm.to_mesh(pme); pm.free(); pme.materials.append(MAT['Plate'])
        po = bpy.data.objects.new(f'Plate_{kind}_{nm}', pme); bpy.context.scene.collection.objects.link(po); po.parent = ob
    # one wheel mesh (right-hand side, axle at the origin) shared by four linked objects; the left pair are mirrored by scale
    W = wheel(sp); wme = bpy.data.meshes.new('Wheel_' + kind); W.bm.to_mesh(wme); W.bm.free()
    for m in MAT.values(): wme.materials.append(m)
    for p in wme.polygons: p.use_smooth = True
    wme.use_auto_smooth = True; wme.auto_smooth_angle = math.radians(40)
    for i, (yw, sx) in enumerate((yw, sx) for yw in sp['wheels'] for sx in (1, -1)):
        wo = bpy.data.objects.new(f'Wheel_{kind}_{i}', wme); bpy.context.scene.collection.objects.link(wo); wo.parent = ob
        wo.location = (sx * sp['track'], yw, r); wo.scale = (sx, 1, 1)
    ym = (ws1 + rw0) / 2; ob['wheelR'] = r; ob['roof'] = [round(top(ym), 3), round(ym, 3)]; ob['halfW'] = round(max(wid(y / 20) for y in range(-40, 41)), 3)   # for the game's roof sign, light bar and decals
    print('CAR', kind, sum(len(p.vertices) - 2 for p in me.polygons), 'verts', len(me.vertices), 'wheel', sum(len(p.vertices) - 2 for p in wme.polygons))
    return ob

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; kinds = a[1:] or list(SPECS)
    bpy.ops.wm.read_factory_settings(use_empty=True); mats()
    for k in kinds: build(k)
    for m in list(MAT.values()):
        if not m.users: bpy.data.materials.remove(m)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_apply=True, export_colors=True, export_attributes=True)
    print('OUT', os.path.getsize(out))
