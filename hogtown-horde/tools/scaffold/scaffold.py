# Hogtown Horde scaffold bridge, the slide-under obstacle. blender -b -P scaffold.py -- out.glb texdir
# Tube-and-coupler towers on sole boards and screw jacks, aluminium lattice beams across the street, a boarded upper deck
# with guardrails, toe boards and torn debris netting, and a lower lift hung from the beams. Its OSB fascia, painted with
# chevrons, is what the runner slides under: nothing between the towers comes lower than 1.08 m (the game's hit box starts at 1.0).
# Coordinates below are game units (metres): x right, y up, z toward the player. G() turns them into Blender's (Z up, -Y toward the player).
import bpy, bmesh, math, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(5)
def G(p): return Vector((p[0], -p[2], p[1]))
def V(*a): return Vector(a)

def lin(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c] + [1]
MATS, ORDER = {}, []
def mat(name, col=0xFFFFFF, rough=0.5, metal=0.0, tex=None, blend=False, emit=None, two=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{TEX}/{tex}'); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if blend: nt.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    if emit is not None: b.inputs['Emission Color'].default_value = lin(emit); b.inputs['Emission Strength'].default_value = 1.0
    m.use_backface_culling = not two
    MATS[name] = len(ORDER); ORDER.append(m)
mat('Galv', 0x9BA1A8, 0.38, 0.9); mat('Alu', 0xC4C8CD, 0.3, 0.9); mat('Coupler', 0x5C6066, 0.5, 0.8)
mat('Board', tex='boards.jpg', rough=0.85); mat('Fascia', tex='hazard.jpg', rough=0.7); mat('Hoard', tex='hoard.jpg', rough=0.85)
mat('Signs', tex='signs.jpg', rough=0.45); mat('Tape', tex='signs.jpg', rough=0.5, two=True); mat('Net', tex='net.png', rough=0.9, blend=True, two=True)
mat('Housing', 0x23252A, 0.5, 0.3); mat('AmberBody', 0xE0661C, 0.5); mat('WorkLight', 0xFFF4E0, 0.3, emit=0xFFF4E0); mat('Amber', 0xFFA030, 0.3, emit=0xFFA030)

bm = bmesh.new(); UV = bm.loops.layers.uv.new('UVMap')
def face(pts, m, uv=None):  # game-space points, counter-clockwise seen from outside
    f = bm.faces.new([bm.verts.new(G(p)) for p in pts]); f.material_index = MATS[m]
    if uv:
        for l, q in zip(f.loops, uv): l[UV].uv = q
    return f
def tube(p0, p1, r=0.0242, m='Galv', seg=8, caps=True):  # 48.3 mm scaffold tube by default
    a, b = G(p0), G(p1); t = (b - a).normalized(); n = t.orthogonal().normalized(); bb = t.cross(n)
    ring = lambda c: [bm.verts.new(c + r * (math.cos(2 * math.pi * k / seg) * n + math.sin(2 * math.pi * k / seg) * bb)) for k in range(seg)]
    ra, rb = ring(a), ring(b)
    for k in range(seg): bm.faces.new([ra[k], ra[(k + 1) % seg], rb[(k + 1) % seg], rb[k]]).material_index = MATS[m]
    if caps: bm.faces.new(list(reversed(ra))).material_index = MATS[m]; bm.faces.new(rb).material_index = MATS[m]
def obox(c, A, h, m, uvf=None):
    """Oriented box. A = three orthonormal game-space axes (right-handed), h = half sizes.
    uvf(a, signs) -> (u, v) per corner, signs = per-axis corner signs; a = the face's normal axis."""
    c = V(*c); A = [V(*x).normalized() for x in A]
    for a in range(3):
        p, q = (a + 1) % 3, (a + 2) % 3
        for sg in (1, -1):
            cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            if sg < 0: cs = cs[::-1]
            pts, uv = [], []
            for sp, sq in cs:
                s = [0, 0, 0]; s[a], s[p], s[q] = sg, sp, sq
                pts.append(c + sum((s[i] * h[i] * A[i] for i in range(3)), Vector()))
                if uvf: uv.append(uvf(a, s))
            face(pts, m, uv or None)
def coupler(p, k=0.042): obox(p, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (k, k * 0.9, k), 'Coupler')
def board(p0, p1, wdir, w=0.225, t=0.038, m='Board'):
    """Scaffold board from p0 to p1 (centre line), wdir = its width direction. One plank row of the scan per board."""
    p0, p1 = V(*p0), V(*p1); U = (p1 - p0); L = U.length; U.normalize(); W = V(*wdir).normalized(); N = U.cross(W)
    u0, v0 = R.random(), R.randrange(16) / 16
    def uvf(a, s):
        if a == 0: return (u0 + (s[1] + 1) * 0.005, v0 + (s[2] + 1) / 32)
        other = s[2] if a == 1 else s[1]
        return (u0 + (s[0] + 1) / 2 * L / 3.6, v0 + (other + 1) / 32)
    obox((p0 + p1) / 2, (U, W, N), (L / 2, w / 2, t / 2), m, uvf)
def slab(c, N, hu, hv, t, m, uvp):
    """Thin panel facing N (up = +y); uvp(su, sv) maps its front and back faces; edges take a sliver of the same map."""
    Vv = V(0, 1, 0); N = V(*N).normalized(); U = Vv.cross(N)
    def uvf(a, s):
        if a == 2: return uvp(s[0] if s[2] > 0 else s[0], s[1])
        return uvp(s[0] * 0.98, s[1] * 0.98)
    obox(c, (U, Vv, N), (hu, hv, t / 2), m, uvf)
def region(u0, v0, u1, v1):  # atlas rectangle in image pixels (1024 x 512, origin top left) -> uvp
    return lambda su, sv: (u0 / 1024 + (su + 1) / 2 * (u1 - u0) / 1024, 1 - v1 / 512 + (sv + 1) / 2 * (v1 - v0) / 512)
def tape(pts, wdt=0.05):  # caution tape along a polyline, hanging edge-down; tiles CAUTION every 0.5 m
    acc = 0.0; row = R.randrange(2)
    for a, b in zip(pts, pts[1:]):
        a, b = V(*a), V(*b); seg = (b - a).length; n = max(1, int(seg / 0.24 + 0.5))
        for i in range(n):
            p, q = a + (b - a) * (i / n), a + (b - a) * ((i + 1) / n); du = (q - p).length / 1.0 * 0.5
            u0 = 0.5 + (acc % 0.5); u1 = u0 + du
            if u1 > 1.0: u0, u1 = 0.5, 0.5 + du
            v0 = 0.125 * (1 - row); acc += du
            face([p + V(0, -wdt / 2, 0), q + V(0, -wdt / 2, 0), q + V(0, wdt / 2, 0), p + V(0, wdt / 2, 0)], 'Tape', [(u0, v0), (u1, v0), (u1, v0 + 0.125), (u0, v0 + 0.125)])
def sag(a, b, d, n=8):  # catenary-ish points from a to b, dropping d at the middle
    a, b = V(*a), V(*b); return [a + (b - a) * (i / n) + V(0, -d * 4 * (i / n) * (1 - i / n), 0) for i in range(n + 1)]

XI, XO, ZF, ZB = 4.65, 5.25, 0.6, -0.6
YL, YB, YT, YM, YG = 1.45, 3.0, 3.45, 3.95, 4.45

# ---------------- towers ----------------
for sx in (-1, 1):
    for x in (sx * XI, sx * XO):
        board((x, 0.019, -0.88), (x, 0.019, 0.88), (1, 0, 0))                                        # sole board
        for z in (ZF, ZB):
            obox((x, 0.041, z), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.075, 0.003, 0.075), 'Coupler')   # base plate
            tube((x, 0.044, z), (x, 0.24, z), 0.017, 'Coupler', 8); obox((x, 0.16, z), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.036, 0.014, 0.036), 'Coupler')  # screw jack + nut
            tube((x, 0.2, z), (x, 4.95, z), 0.0242, 'Galv', 10)                                       # standard
            tube((x, 2.08, z), (x, 2.36, z), 0.03, 'Galv', 10)                                       # joint sleeve
            for y in (0.22, 1.45, 2.25, YB, YT, YM, YG): coupler((x, y, z))
        for y in (0.22, 2.25): tube((x, y + 0.05, ZB - 0.1), (x, y + 0.05, ZF + 0.1))                 # transoms
    for z in (ZF, ZB):
        for y in (0.22, 2.25): tube((sx * (XI - 0.1), y, z), (sx * (XO + 0.1), y, z))                # tower ledgers
    lifts = [0.22, 1.45, 2.25, 3.0, 3.95]
    for i, (y0, y1) in enumerate(zip(lifts, lifts[1:])):
        za, zb = (ZB, ZF) if i % 2 == 0 else (ZF, ZB)
        tube((sx * (XO + 0.05), y0, za), (sx * (XO + 0.05), y1, zb), 0.0242)                         # sway braces, sidewalk face
        tube((sx * (XI - 0.05), y0, zb), (sx * (XI - 0.05), y1, za), 0.0242)                         # and the street face
        xa, xb = (XI, XO) if i % 2 == 0 else (XO, XI)
        tube((sx * xa, y0, ZF + 0.05), (sx * xb, y1, ZF + 0.05), 0.0242); tube((sx * xb, y0, ZB - 0.05), (sx * xa, y1, ZB - 0.05), 0.0242)
    # hoarding sheet on the sidewalk face, sidewalk-closed sign on it, danger sign on the front
    slab((sx * (XO + 0.1), 1.32, 0), (sx, 0, 0), 0.6, 1.2, 0.012, 'Hoard', lambda su, sv: ((su + 1) / 2, (sv + 1) / 2))
    slab((sx * (XO + 0.115), 1.55, 0), (sx, 0, 0), 0.44, 0.165, 0.006, 'Signs', region(512, 0, 1024, 192))
    slab((sx * (XI + XO) / 2, 2.0, ZF + 0.075), (0, 0, 1), 0.26, 0.26, 0.006, 'Signs', region(0, 0, 512, 512))
    xa, xb = sorted((sx * (XI - 0.03), sx * (XO + 0.03)))                                              # caution tape across the closed sidewalk,
    tape(sag((xa, 1.02, ZF + 0.03), (xb, 1.0, ZF + 0.03), 0.05, 4))                                   # always printed left to right for whoever faces it
    za, zb = (ZF, ZB) if sx < 0 else (ZB, ZF)
    tape(sag((sx * (XI - 0.08), 1.0, za), (sx * (XI - 0.08), 1.04, zb), 0.07, 6))

# ladder inside the right tower
for dx in (-0.19, 0.19): tube((4.95 + dx, 0.22, -0.32), (4.95 + dx, 3.55, -0.18), 0.02, 'Alu', 6)
for k in range(11): y = 0.45 + k * 0.3; z = -0.32 + (y - 0.22) / 3.33 * 0.14; tube((4.76, y, z), (5.14, y, z), 0.014, 'Alu', 6)

# ---------------- lattice beams across the street ----------------
for z in (ZF, ZB):
    for y in (YB, YT): tube((-5.45, y, z), (5.45, y, z), 0.025, 'Alu', 10)
    xs = [-XI + i * (2 * XI / 20) for i in range(21)]
    for i, x in enumerate(xs):
        tube((x, YB + 0.02, z), (x, YT - 0.02, z), 0.014, 'Alu', 6)
        if i < 20:
            x1 = xs[i + 1]
            if x < 0: tube((x, YT - 0.02, z), (x1, YB + 0.02, z), 0.013, 'Alu', 6)                  # diagonals slope toward midspan
            else: tube((x, YB + 0.02, z), (x1, YT - 0.02, z), 0.013, 'Alu', 6)

# ---------------- upper deck ----------------
txs = [-4.95 + i * 9.9 / 8 for i in range(9)]
for x in txs:
    tube((x, YT + 0.05, ZB - 0.12), (x, YT + 0.05, ZF + 0.12))
    for z in (ZF, ZB): coupler((x, YT + 0.03, z))
def deck(y, x0, x1, gap=None, skew=None):
    for k in range(5):
        z = -0.48 + k * 0.24; x = x0 - R.random() * 0.6
        while x < x1:
            L = R.choice([3.9, 3.0, 2.4]); a, b = max(x, x0), min(x + L, x1)
            if gap and k == gap[0] and a < gap[2] and b > gap[1]:                                     # a board gone: the gap left behind
                if a < gap[1] - 0.3: board((a, y + R.uniform(-0.003, 0.003), z), (gap[1], y, z), (0, 0, 1))
                if b > gap[2] + 0.3: board((gap[2], y, z), (b, y + R.uniform(-0.003, 0.003), z), (0, 0, 1))
            elif skew and k == skew[0] and a < skew[1] < b:                                          # one kicked askew
                board((a, y + 0.03, z + 0.05), (b, y + 0.01, z - 0.14), (math.sin(0.06), 0, math.cos(0.06)))
            else: board((a, y + R.uniform(-0.003, 0.003), z + R.uniform(-0.008, 0.008)), (b, y + R.uniform(-0.003, 0.003), z), (0, 0, 1))
            x += L + 0.02
deck(YT + 0.093, -5.4, 5.4, gap=(2, 0.6, 2.9), skew=(4, -2.0))
for z, s in ((ZF + 0.045, 1), (ZB - 0.045, -1)):                                                       # toe boards
    x = -5.4
    while x < 5.4: L = min(3.9, 5.4 - x); board((x, YT + 0.19, z), (x + L, YT + 0.19, z), (0, 1, 0), 0.15, 0.03); x += L + 0.02
for z in (ZF, ZB):
    for x in (-2.4, 0.0, 2.4):
        tube((x, YT, z), (x, YG + 0.08, z)); [coupler((x, y, z)) for y in (YT, YM, YG)]
    for y in (YM, YG): tube((-5.45, y, z), (5.45, y, z))
for x in (-txs[3], txs[3]):                                                                           # work lights under the deck
    tube((x, YT + 0.03, 0), (x, 2.98, 0), 0.016, 'Coupler', 6)
    obox((x, 2.94, 0), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.16, 0.045, 0.09), 'Housing')
    obox((x, 2.893, 0), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.135, 0.004, 0.07), 'WorkLight')
    for dx in (-0.1, 0, 0.1): tube((x + dx, 2.89, -0.09), (x + dx, 2.89, 0.09), 0.006, 'Housing', 4)  # guard bars

# debris netting on both faces, one panel torn with a flap hanging off it and a hole punched in another
def net(x0, x1, z, tear=None, hole=None, nx=18, ny=6):
    y0, y1 = YT + 0.12, YG + 0.05; P = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny; zz = z + (0.035 * math.sin(i * 2.1 + 0.7 * j) + 0.015 * math.sin(i * 5.3)) * (0 < i < nx) * (0 < j < ny)   # folds
            y -= 0.035 * math.sin(math.pi * i / nx) * (1 - j / ny)                                     # sags between the ties
            if tear and x > tear[0] and y < tear[1] + 0.12 * math.sin(i * 2.3):
                d = max(0.0, tear[1] - y + 0.05); y = tear[1] + 0.05 - d * 1.7; zz += 0.06 + 0.3 * d ** 1.4; x += 0.12 * d   # torn loose: drops and billows out
            P[i, j] = (x, y, zz)
    for i in range(nx):
        for j in range(ny):
            cx, cy = (P[i, j][0] + P[i + 1, j][0]) / 2, (P[i, j][1] + P[i, j + 1][1]) / 2
            if hole and (cx - hole[0]) ** 2 + ((cy - hole[1]) * 1.4) ** 2 < hole[2] ** 2 * (0.7 + 0.6 * R.random()): continue
            q = [P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]]
            face(q, 'Net', [(p[0], p[1]) for p in q])
for z, sg in ((ZF + 0.075, 1), (ZB - 0.075, -1)):
    for k in range(4):
        x0, x1 = -5.4 + k * 2.7, -5.4 + (k + 1) * 2.7
        net(x0 + 0.03, x1 - 0.03, z, tear=(1.2, 4.05) if (sg > 0 and k == 2) else None, hole=(-1.3, 4.0, 0.32) if (sg > 0 and k == 1) else None)

# ---------------- lower lift: hung from the beams, the bar the runner slides under ----------------
for z in (ZF, ZB): tube((-5.45, YL, z), (5.45, YL, z))
for x in (-3.3, 0.0, 3.3):
    for z in (ZF, ZB): tube((x, YL - 0.04, z), (x, YB + 0.06, z)); coupler((x, YL, z)); coupler((x, YB, z))
lxs = [-4.65 + i * 9.3 / 7 for i in range(8)]
for x in lxs:
    tube((x, YL + 0.05, ZB - 0.12), (x, YL + 0.05, ZF + 0.12))
    for z in (ZF, ZB): coupler((x, YL + 0.03, z))
deck(YL + 0.093, -4.9, 4.9)
x = -5.0                                                                                              # fascia: 8-ft OSB sheets, chevrons painted on
while x < 5.0:
    L = min(2.44, 5.0 - x); c = (x + L / 2, 1.355 + R.uniform(-0.008, 0.008), ZF + 0.065)
    slab(c, (0, 0, 1), L / 2, 0.255, 0.018, 'Fascia', (lambda cx, hl: lambda su, sv: ((cx + su * hl) / 1.6, (sv + 1) / 2))(c[0], L / 2))
    x += L + 0.015
x = -5.0
while x < 5.0: L = min(3.9, 5.0 - x); board((x, YL + 0.17, ZB - 0.045), (x + L, YL + 0.17, ZB - 0.045), (0, 1, 0), 0.15, 0.03); x += L + 0.02
slab((0.0, 1.34, ZF + 0.08), (0, 0, 1), 0.31, 0.1165, 0.006, 'Signs', region(512, 192, 1024, 383))  # LOW CLEARANCE 1.4 m
for x in (-2.4, 2.4):                                                                                 # flashing amber barricade lamps
    obox((x, 1.7, ZF + 0.07), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.075, 0.09, 0.03), 'AmberBody')
    tube((x, 1.71, ZF + 0.1), (x, 1.71, ZF + 0.125), 0.07, 'Amber', 12)
    obox((x, 1.585, ZF + 0.07), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0.03, 0.04, 0.02), 'Housing')    # clamp onto the fascia
# a board hanging off the end of the lower deck (stays above 1.1 m)
board((3.6, YL + 0.11, 0.25), (4.35, 1.16, 0.62), (0, 0.4, 0.9))
tape(sag((-3.3, 1.5, ZF + 0.1), (0.0, 1.5, ZF + 0.1), 0.3, 10)); tape(sag((0.0, 1.52, ZF + 0.1), (3.3, 1.48, ZF + 0.1), 0.26, 10))

me = bpy.data.meshes.new('Scaffold'); bm.to_mesh(me); bm.free()
for m in ORDER: me.materials.append(m)
for p in me.polygons: p.use_smooth = True
me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(50)
ob = bpy.data.objects.new('Scaffold', me); bpy.context.scene.collection.objects.link(ob)
lo = min(v.co.z for v in me.vertices if abs(v.co.x) < 4.4)  # lanes and gutters
print('TRIS', sum(len(p.vertices) - 2 for p in me.polygons), 'LOWEST_BETWEEN_TOWERS', round(lo, 3))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_materials='EXPORT', export_image_format='AUTO')
print('OUT', OUT)
