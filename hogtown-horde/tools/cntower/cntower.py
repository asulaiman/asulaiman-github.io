# Hogtown Horde skyline: the CN Tower, modelled from its published heights. blender -b -P cntower.py -- out.glb
# Y-section shaft (three tapering legs round a hexagonal core) to the main pod, the core on to the SkyPod, then the stepped antenna.
#   main pod: underside cone 318-336 m, white radome ring 336-341, LookOut glass 341.6-346.4, Restaurant glass 350-354,
#             EdgeWalk ledge and its overhead rail at 356-358.6, roof to 362
#   SkyPod 441-453, antenna 455-553.3 (broadcast panel skirt, flanges, maintenance platforms, red aircraft lights)
# Coordinates are game units (metres, y up, z toward the viewer), origin at the foot of the tower; G() converts to Blender.
# The shaft carries a vertex colour (red = how near a leg's nose a point is) that the game turns into its LED highlight, and
# its node stores the glass elevator path (extras: lift = [[y, r], ...], liftA = angle) so the game's lift lights ride the valley.
import bpy, bmesh, math, sys, json
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index('--') + 1:][0]
bpy.ops.wm.read_factory_settings(use_empty=True)
def G(x, y, z): return Vector((x, -z, y))
def lerp(a, b, t): return a + (b - a) * t
def lin(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c] + [1]
MAT = {}
def mat(name, col, rough=0.6, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit is not None: b.inputs['Emission Color'].default_value = lin(emit); b.inputs['Emission Strength'].default_value = 1.0
    MAT[name] = m
mat('Concrete', 0xB9B4AC, 0.8); mat('White', 0xF0EEE8, 0.45); mat('Glass', 0x0E141B, 0.08, 0.0, 0xFFC890); mat('LiftGlass', 0x0A0F14, 0.08)
mat('Steel', 0xA2A8AE, 0.4, 0.8); mat('RedLight', 0xFF2A1C, 0.3, 0.0, 0xFF2A1C)

class Part:
    def __init__(s, name, mats, colour=False):
        s.name, s.mats, s.bm = name, mats, bmesh.new(); s.uv = s.bm.loops.layers.uv.new('UVMap')
        s.col = s.bm.verts.layers.float_color.new('Edge') if colour else None
    def mi(s, m): return s.mats.index(m)
    def lathe(s, prof, mats, seg=128, glass=None):
        """prof: [(r, y)] bottom to top; mats[i] for the band from prof[i] to prof[i+1].
        glass: {band index: level} -> UV u in 1.5 m mullion bays / 132, v = level + height through the band."""
        rings = [[s.bm.verts.new(G(r * math.cos(2 * math.pi * k / seg), y, r * math.sin(2 * math.pi * k / seg))) for k in range(seg + 1)] for r, y in prof]
        for i in range(len(prof) - 1):
            (r0, y0), (r1, y1) = prof[i], prof[i + 1]; lv = glass.get(i) if glass else None
            for k in range(seg):
                f = s.bm.faces.new([rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]]); f.material_index = s.mi(mats[i])
                for l, (kk, t) in zip(f.loops, ((k, 0), (k, 1), (k + 1, 1), (k + 1, 0))):
                    if lv is None: l[s.uv].uv = (kk / seg, lerp(y0, y1, t) / 553)
                    else: l[s.uv].uv = (kk / seg * 2 * math.pi * (r0 + r1) / 2 / 1.5 / 132, lv + t)
        for r in rings: r[seg].co = r[0].co.copy()       # seam column sits exactly on the first one
        return rings
    def loft(s, rings, m, edges=None):  # closed outlines of equal length, smooth, optional per-point LED highlight
        vs = []
        for y, pts in rings:
            row = [s.bm.verts.new(G(p[0], y, p[1])) for p in pts]
            if s.col and edges:
                for v, e in zip(row, edges): v[s.col] = (e, 0, 0, 1)
            vs.append(row)
        n = len(rings[0][1])
        for a, b in zip(vs, vs[1:]):
            for k in range(n):
                f = s.bm.faces.new([a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]]); f.material_index = s.mi(m)
        return vs
    def quad(s, pts, m):
        f = s.bm.faces.new([s.bm.verts.new(G(*p)) for p in pts]); f.material_index = s.mi(m); return f
    def tube(s, p0, p1, r, m, seg=6):
        a, b = G(*p0), G(*p1); t = (b - a).normalized(); n = t.orthogonal().normalized(); bb = t.cross(n)
        ra = [s.bm.verts.new(a + r * (math.cos(2 * math.pi * k / seg) * n + math.sin(2 * math.pi * k / seg) * bb)) for k in range(seg)]
        rb = [s.bm.verts.new(b + r * (math.cos(2 * math.pi * k / seg) * n + math.sin(2 * math.pi * k / seg) * bb)) for k in range(seg)]
        for k in range(seg): s.bm.faces.new([ra[k], ra[(k + 1) % seg], rb[(k + 1) % seg], rb[k]]).material_index = s.mi(m)
    def box(s, c, h, yaw, m):  # box at c, half sizes h (tangent, up, radial), turned yaw about y
        cx, cy, cz = c; ca, sa = math.cos(yaw), math.sin(yaw); U, Vv, W = (sa, 0, -ca), (0, 1, 0), (ca, 0, sa)   # right-handed: U x up = radial
        P = lambda i, j, k: (cx + i * h[0] * U[0] + k * h[2] * W[0], cy + j * h[1], cz + i * h[0] * U[2] + k * h[2] * W[2])
        for a in range(3):
            for sg in (1, -1):
                cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)] if sg > 0 else [(-1, 1), (1, 1), (1, -1), (-1, -1)]
                pts = []
                for p, q in cs:
                    s3 = [0, 0, 0]; s3[a], s3[(a + 1) % 3], s3[(a + 2) % 3] = sg, p, q; pts.append(P(*s3))
                s.quad(pts, m)
    def sphere(s, c, r, m):
        before = set(s.bm.faces); bmesh.ops.create_uvsphere(s.bm, u_segments=8, v_segments=5, radius=r, matrix=Matrix.Translation(G(*c)))
        for f in s.bm.faces:
            if f not in before: f.material_index = s.mi(m)
    def finish(s, angle=35, extras=None):
        me = bpy.data.meshes.new(s.name); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(MAT[m])
        for p in me.polygons: p.use_smooth = True
        me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(angle)
        if s.col: me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0
        ob = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(ob)
        for k, v in (extras or {}).items(): ob[k] = v
        print('OBJ', s.name, sum(len(p.vertices) - 2 for p in me.polygons)); return ob

# ---------------- shaft ----------------
LEG_TOP = 336
def legAt(h):
    t = h / LEG_TOP; rc = lerp(8.5, 6.2, t); return rc, rc + 11.5 * (1 - t) ** 1.5, lerp(8.0, 6.4, t)   # core radius, leg reach, leg width
def valleyR(rc, w): return max(w / math.sqrt(3), rc * 0.8)
def yOutline(h, TIP=17, FL=15):
    rc, L, w = legAt(h); pts, ed = [], []; r = w / 2; rv = valleyR(rc, w)
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3; b = a + 2 * math.pi / 3
        cx, cz = math.cos(a) * (L - r), math.sin(a) * (L - r)
        for i in range(TIP):                                                  # rounded nose
            t = -math.pi / 2 + math.pi * i / (TIP - 1); u = a + t; pts.append((cx + math.cos(u) * r, cz + math.sin(u) * r)); ed.append(math.cos(t) ** 2)
        s1 = (cx + math.cos(a + math.pi / 2) * r, cz + math.sin(a + math.pi / 2) * r)
        bx, bz = math.cos(b) * (L - r), math.sin(b) * (L - r); s2 = (bx + math.cos(b - math.pi / 2) * r, bz + math.sin(b - math.pi / 2) * r)
        m = (math.cos(a + math.pi / 3) * rv, math.sin(a + math.pi / 3) * rv)
        for i in range(1, FL):                                                # concave flank through the valley
            t = i / FL; w0, w1, w2 = (1 - t) ** 2, 2 * t * (1 - t), t * t
            pts.append((s1[0] * w0 + m[0] * w1 + s2[0] * w2, s1[1] * w0 + m[1] * w1 + s2[1] * w2)); ed.append(0.0)
    return pts, ed
S = Part('CN_Shaft', ['Concrete', 'LiftGlass'], colour=True)
hs = [LEG_TOP * (i / 64) ** 1.0 for i in range(65)]
rings = []
for h in hs: pts, ed = yOutline(h); rings.append((h, pts))
S.loft(rings, 'Concrete', ed)
def rhex(R, n=48, fillet=0.3):  # rounded hexagon
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n; seg = (a + math.pi / 6) % (math.pi / 3) - math.pi / 6
        rr = R * math.cos(math.pi / 6) / math.cos(seg); out.append((rr, a))
    sm = [sum(out[(k + j) % n][0] for j in (-2, -1, 0, 1, 2)) / 5 for k in range(n)]                 # soften the corners
    return [(lerp(out[k][0], sm[k], fillet * 3) * math.cos(out[k][1]), lerp(out[k][0], sm[k], fillet * 3) * math.sin(out[k][1])) for k in range(n)]
S.loft([(lerp(328, 441, i / 10), rhex(lerp(6.6, 4.5, i / 10))) for i in range(11)], 'Concrete')
LA = math.pi / 2 + math.pi / 3                                                                  # the valley the glass lifts ride
lift = []
for i in range(41):
    y = lerp(4, 328, i / 40); rc, L, w = legAt(y); rv = valleyR(rc, w); lift.append([round(y, 2), round(rv + 0.6, 3)])
    if i:
        y0 = lift[i - 1][0]; rc0, L0, w0 = legAt(y0); r0 = valleyR(rc0, w0) + 0.12; r1 = rv + 0.12; t = (-math.sin(LA), math.cos(LA))
        c0, c1 = (math.cos(LA) * r0, math.sin(LA) * r0), (math.cos(LA) * r1, math.sin(LA) * r1)
        S.quad([(c0[0] + t[0] * 1.3, y0, c0[1] + t[1] * 1.3), (c0[0] - t[0] * 1.3, y0, c0[1] - t[1] * 1.3), (c1[0] - t[0] * 1.3, y, c1[1] - t[1] * 1.3), (c1[0] + t[0] * 1.3, y, c1[1] + t[1] * 1.3)], 'LiftGlass')  # faces out of the valley
S.finish(40, {'lift': json.dumps(lift), 'liftA': LA})

# ---------------- main pod and SkyPod ----------------
P = Part('CN_Pods', ['Concrete', 'White', 'Glass', 'Steel'])
C, W, Gl = 'Concrete', 'White', 'Glass'
pod = [(7.2, 316), (9, 322), (13, 327.5), (17, 331.2), (20.5, 334.1), (22.6, 336.0),          # underside cone
       (23.5, 336.8), (24.1, 338.4), (23.6, 340.0), (22.4, 341.0),                             # white radome ring
       (20.9, 341.2), (20.9, 341.6), (22.8, 346.4),                                            # LookOut glass, leaning out
       (23.1, 346.5), (23.1, 347.3), (21.6, 347.5), (21.4, 349.8), (21.5, 350.0), (22.4, 354.0), # slab, Restaurant glass
       (22.7, 354.1), (22.7, 356.0), (24.2, 356.0), (24.2, 356.3), (22.4, 356.3),               # fascia, EdgeWalk ledge
       (19.5, 357.6), (15, 359.2), (10, 360.6), (6.8, 361.6)]                                   # roof
pm = [C, C, C, C, C, W, W, W, W, C, C, Gl, W, W, C, C, C, Gl, W, W, W, W, W, C, C, C, C]
P.lathe(pod, pm, 160, glass={11: 0, 17: 1})
for k in range(40):                                                                             # EdgeWalk: overhead trolley rail on posts
    a = 2 * math.pi * k / 40; P.tube((23.7 * math.cos(a), 356.3, 23.7 * math.sin(a)), (23.7 * math.cos(a), 358.6, 23.7 * math.sin(a)), 0.07, 'Steel', 4)
rail = 48
for k in range(rail):
    a0, a1 = 2 * math.pi * k / rail, 2 * math.pi * (k + 1) / rail
    P.tube((23.7 * math.cos(a0), 358.6, 23.7 * math.sin(a0)), (23.7 * math.cos(a1), 358.6, 23.7 * math.sin(a1)), 0.14, 'Steel', 4)
sky = [(4.6, 437.5), (5.6, 440.4), (6.8, 442.3), (7.4, 442.9), (7.4, 443.6), (7.0, 443.8), (7.6, 448.4), (7.8, 448.6), (7.8, 449.3), (7.0, 449.6),
       (6.0, 450.6), (4.8, 451.8), (3.7, 453.2), (3.5, 455.2)]
P.lathe(sky, [C, C, W, W, W, Gl, W, W, W, C, C, C, C], 96, glass={5: 2})
P.finish(30)

# ---------------- antenna ----------------
A = Part('CN_Antenna', ['Steel', 'White', 'RedLight'])
ant = [(3.5, 455.2), (3.0, 456.0), (2.95, 482.6), (3.3, 482.8), (3.3, 483.4), (2.1, 483.6), (2.0, 507.6), (2.4, 507.8), (2.4, 508.3),
       (1.45, 508.5), (1.3, 529.6), (1.6, 529.8), (1.6, 530.2), (0.85, 530.4), (0.7, 547.6), (0.75, 548.0), (0.45, 550.0), (0.14, 551.0), (0.12, 553.3), (0.0, 553.35)]
am = ['Steel'] * (len(ant) - 1)
for i in (3, 7, 11): am[i] = 'White'                                                            # flange and platform rims
A.lathe(ant, am, 32)
for tier in range(4):                                                                           # UHF panel skirt
    y = 459.5 + tier * 5.6
    for k in range(12):
        a = 2 * math.pi * (k + 0.5 * (tier % 2)) / 12; A.box((3.25 * math.cos(a), y, 3.25 * math.sin(a)), (0.42, 2.1, 0.18), a, 'White')
for y, r in ((470, 3.05), (495, 2.15), (518, 1.5), (538, 0.95), (549, 0.6)):                      # aircraft warning lights
    for k in range(3): a = k * 2 * math.pi / 3 + 0.4; A.sphere((r * math.cos(a), y, r * math.sin(a)), 0.32, 'RedLight')
A.finish(30)

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_materials='EXPORT', export_extras=True)
print('OUT', OUT)
