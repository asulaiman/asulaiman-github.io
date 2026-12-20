# Hogtown Horde cyclist bike: "Old Bicycle" by tidominer on Sketchfab (CC BY 4.0; see img/CREDITS.md), rigged for the game.
#   blender -b -P sfbike.py -- old.glb bike.glb bike_geom.json
# The source is an upright roadster with separate parts (frame, wheels, chainring, cranks, pedals, saddle) and plain materials.
# This script:
# - turns it to the game's bike frame (X = rider's right, Y = forward, Z = up, origin on the ground midway between the axles) and scales
#   it to 26-inch wheels (at 28 inches the frame is too tall for the Rocketbox riders);
# - groups the parts into the objects the game drives: Bike (static), Seat (saddle, springs and the seatpost, origin at the top of the
#   seat tube so a rider's saddle height is one slide along the tube), WheelF / WheelR (origin at the axle), Crank (origin at the bottom
#   bracket, right crank up) with PedalL / PedalR as children (origin at the spindle, kept level);
# - swaps the 34,000-triangle modelled chain for a plain loop round the chainring and sprocket;
# - adds a front lamp and a rear red lamp (the source has none; the game lights both at night);
# - renames the materials for the game: Frame (tinted per cyclist), Alloy, Tyre, Black, Grip, Saddle, LampW, LampR;
# - writes the contact points the rider solver needs (rider.py: bottom bracket, crank length, pedal offset, seat tube, saddle, grips)
#   to bike_geom.json, and the game's numbers (wheel radius, gearing, seat tube, built seat height) as extras on Bike.
import bpy, bmesh, sys, os, math, json
from mathutils import Vector as V, Matrix

SRC, OUT, GEOM = sys.argv[sys.argv.index('--') + 1:][:3]
WHEEL_R, RATIO = 0.33, 2.7                                       # tyre outer radius (26 x 1 3/8, a roadster's); chainring teeth / sprocket teeth
ARM_REACH = 0.86                                                  # upright bars: the rider's elbows stay bent (rider.py fits the lean to this)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:                                                  # bake every transform into the mesh
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data = o.data.copy(); o.data.transform(mw)
    if mw.determinant() < 0: o.data.flip_normals()
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
def has(o, *ks): return any(k in o.name for k in ks)
def pts(objs): return [v.co.copy() for o in (objs if isinstance(objs, (list, tuple)) else [objs]) for v in o.data.vertices]
def box(objs):
    p = pts(objs); return V([min(q[i] for q in p) for i in range(3)]), V([max(q[i] for q in p) for i in range(3)])
def centre(objs): lo, hi = box(objs); return (lo + hi) / 2

# frame: nose +X -> +Y, metres, ground at z = 0, midway between the axles
tyreF = [o for o in meshes if has(o, 'Front-Tire-Pattern')]; tyreR = [o for o in meshes if has(o, 'Back-Tire-Pattern')]
lo, hi = box(tyreF); s = WHEEL_R / ((hi.z - lo.z) / 2)
G = Matrix.Scale(s, 4) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
for o in meshes: o.data.transform(G)
F, R = centre(tyreF), centre(tyreR); ground = min(box(tyreF)[0].z, box(tyreR)[0].z)
T = Matrix.Translation(V((-(F.x + R.x) / 2, -(F.y + R.y) / 2, -ground)))
for o in meshes: o.data.transform(T)
F, R = centre(tyreF), centre(tyreR)
print('AXLES', tuple(round(c, 3) for c in R), tuple(round(c, 3) for c in F), 'scale', round(s, 5))

chain = [o for o in meshes if has(o, 'Bicycle-Chain')]
wheelF = [o for o in meshes if has(o, 'Front-Tire', 'Front-Spokes')]
wheelR = [o for o in meshes if has(o, 'Back-Tire', 'Back-Spokes', 'Back-Gear')]
crank = [o for o in meshes if has(o, 'Center-Gear', 'Bicycle-Pedals_')]
pedL = [o for o in meshes if has(o, 'Left-Pedal')]; pedR = [o for o in meshes if has(o, 'Right-Pedal')]
seat = [o for o in meshes if has(o, 'Bicycle-Seat')]
grips = next(o for o in meshes if has(o, 'Bicycle-HandleBars_Bicycle-HandleBars'))
bodyIron = next(o for o in meshes if has(o, 'Bicycle-Body_Bicycle-Iron')); body = next(o for o in meshes if has(o, 'Bicycle-Body_Bicycle-Body'))
ring = next(o for o in meshes if has(o, 'Center-Gear-Spikes')); cog = next(o for o in meshes if has(o, 'Back-Gear-Spikes'))
rack = next(o for o in meshes if has(o, 'Bicycle-Tark')); stem = next(o for o in meshes if has(o, 'Bicycle-Hub_'))
BB = centre(ring); BB.x = 0.0

# materials
def mat(src_names, name, col=None, rough=None, metal=None):
    m = None
    for o in meshes:
        for sl in o.material_slots:
            if sl.material and sl.material.name in src_names:
                if m is None: m = sl.material; m.name = name
                sl.material = m
    if m is None: m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    if col is not None: b.inputs['Base Color'].default_value = (*col, 1)
    if rough is not None: b.inputs['Roughness'].default_value = rough
    if metal is not None: b.inputs['Metallic'].default_value = metal
    return m
M = {'Frame': mat({'Bicycle-Body'}, 'Frame', (0.03, 0.03, 0.03), 0.35, 0.1),
     'Alloy': mat({'Bicycle-Iron', 'Bicycle-Gear', 'Bicycle-Left-Back-Spokes-Mesh1__0'}, 'Alloy', (0.62, 0.62, 0.62), 0.28, 1.0),
     'Tyre': mat({'Bicycle-Tire'}, 'Tyre', (0.018, 0.018, 0.018), 0.85, 0.0),
     'Black': mat({'Bicycle-Pedal', 'Bicycle-Chain'}, 'Black', (0.02, 0.02, 0.02), 0.45, 0.3),
     'Grip': mat({'Bicycle-HandleBars'}, 'Grip', None, 0.9, 0.0), 'Saddle': mat({'Bicycle-Seat'}, 'Saddle', None, 0.5, 0.0)}
for n, c in (('LampW', (1, 0.95, 0.85)), ('LampR', (1, 0.05, 0.02))):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 4; M[n] = m

def islands(bm_):
    bm_.verts.ensure_lookup_table(); seen_ = set(); out_ = []
    for v in bm_.verts:
        if v.index in seen_: continue
        st = [v]; seen_.add(v.index); cur = []
        while st:
            x = st.pop(); cur.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen_: seen_.add(y.index); st.append(y)
        out_.append(cur)
    return out_
# cockpit: the source's bars sit level with the saddle, which bends a rider double; raise the quill stem RAISE up the steering axis
# as a roadster rider would. The bars, grips and stem clamp move; the quill under the clamp stretches out of the head tube.
RAISE, HEAD = 0.11, math.radians(70)
AXIS = V((0, -math.cos(HEAD), math.sin(HEAD))); bars = next(o for o in meshes if has(o, 'Bicycle-HandleBars_Bicycle-Iron'))
sc_ = centre(stem); bm = bmesh.new(); bm.from_mesh(bodyIron.data)
def ib(c): return V([min(v.co[i] for v in c) for i in range(3)]), V([max(v.co[i] for v in c) for i in range(3)])
qs = [c for c in islands(bm) if (lambda a_, b_: b_.x - a_.x < 0.07 and abs((a_.y + b_.y) / 2 - sc_.y) < 0.07 and abs(b_.z - sc_.z) < 0.05 and b_.z - a_.z > 0.05)(*ib(c))]
quill = min(qs, key=lambda c: abs(ib(c)[1].z - sc_.z)); qa, qb = ib(quill); zc = qa.z + 0.025
for v in quill:
    if v.co.z > zc: v.co += RAISE * AXIS
bm.to_mesh(bodyIron.data); bm.free()
for o in (grips, stem, bars): o.data.transform(Matrix.Translation(RAISE * AXIS))
print('QUILL', len(quill), 'verts, z', round(qa.z, 3), '-', round(qb.z, 3), 'raised', RAISE)

# seatpost: the loose piece of the frame's alloy mesh that stands up under the saddle goes with the Seat
lo_s, hi_s = box([o for o in seat if not has(o, 'Spring')]); seat_c = (lo_s + hi_s) / 2
bm = bmesh.new(); bm.from_mesh(bodyIron.data); bm.verts.ensure_lookup_table(); seen = set(); isl = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; seen.add(v.index); cur = []
    while st:
        x = st.pop(); cur.append(x)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    isl.append(cur)
def ibox(c): return V([min(v.co[i] for v in c) for i in range(3)]), V([max(v.co[i] for v in c) for i in range(3)])
cands = []
for c in isl:
    a, b = ibox(c); w = b - a
    if w.x < 0.06 and w.y < 0.08 and w.z > 0.04 and b.z < hi_s.z and b.z > lo_s.z - 0.08: cands.append((abs((a.y + b.y) / 2 - seat_c.y), c))
post = min(cands, key=lambda t: t[0])[1]; pa, pb = ibox(post)
pv = set(v.index for v in post)
postme = bpy.data.meshes.new('post'); pbm = bmesh.new(); vmap = {}
for v in post: vmap[v.index] = pbm.verts.new(v.co)
for f in bm.faces:
    if all(v.index in pv for v in f.verts): pbm.faces.new([vmap[v.index] for v in f.verts])
pbm.to_mesh(postme); pbm.free(); postme.materials.append(M['Alloy'])
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in pv], context='VERTS'); bm.to_mesh(bodyIron.data); bm.free()
postob = bpy.data.objects.new('SeatPost', postme); bpy.context.scene.collection.objects.link(postob); seat.append(postob)
# seat tube: from the bottom bracket up through the seatpost; its top is the highest frame vertex near that line
ptop = V(((pa.x + pb.x) / 2, (pa.y + pb.y) / 2, pb.z)); pbot = V(((pa.x + pb.x) / 2, (pa.y + pb.y) / 2, pa.z))
U = (ptop - BB); U.x = 0; U.normalize()
def along(p): return (p - BB).dot(U)
def off(p): q = p - BB; return (q - q.dot(U) * U).length
ST_TOP_T = max(along(v.co) for v in body.data.vertices if off(v.co) < 0.035)
ST_TOP = BB + ST_TOP_T * U
clamp = BB + along(ptop) * U; SEAT0 = along(ptop) - ST_TOP_T
leather = next(o for o in seat if has(o, 'Bicycle-Seat_Bicycle-Seat')); ll, lh = box(leather)
sit_y = ll.y + 0.3 * (lh.y - ll.y); sit_z = max(v.co.z for v in leather.data.vertices if abs(v.co.y - sit_y) < 0.02 and abs(v.co.x) < 0.03)
SIT_DY, SADDLE_UP = sit_y - clamp.y, sit_z - clamp.z
print('SEAT tube', tuple(round(c, 3) for c in U), 'top', tuple(round(c, 3) for c in ST_TOP), 'exposure', round(SEAT0, 3), 'sit dy', round(SIT_DY, 3), 'saddle up', round(SADDLE_UP, 3))

# crank: right crank straight up (phase 0), pedals level
pR, pL = centre(pedR), centre(pedL); v = pR - BB; a_cur = math.atan2(v.y, v.z)
Rc = Matrix.Translation(BB) @ Matrix.Rotation(a_cur, 4, 'X') @ Matrix.Translation(-BB)
for o in crank + pedL + pedR: o.data.transform(Rc)
pR, pL = centre(pedR), centre(pedL)
for o, pc in [(o, pR) for o in pedR] + [(o, pL) for o in pedL]: o.data.transform(Matrix.Translation(pc) @ Matrix.Rotation(-a_cur, 4, 'X') @ Matrix.Translation(-pc))
pR, pL = centre(pedR), centre(pedL); CRANK = (math.hypot((pR - BB).y, (pR - BB).z) + math.hypot((pL - BB).y, (pL - BB).z)) / 2; PEDAL_X = (abs(pR.x) + abs(pL.x)) / 2
print('CRANK', round(CRANK, 3), 'pedal x', round(PEDAL_X, 3), 'turned', round(math.degrees(a_cur), 1), 'R', tuple(round(c, 3) for c in pR - BB))

# grips: centre, and the direction from the stem end to the free end
gbm = bmesh.new(); gbm.from_mesh(grips.data)
st_c = centre(stem); GRIP, GAX = [], []
for sgn in (-1, 1):
    vs = [v.co.copy() for v in gbm.verts if v.co.x * sgn > 0]; c = sum(vs, V()) / len(vs)
    cov = [[sum((p[i] - c[i]) * (p[j] - c[j]) for p in vs) for j in range(3)] for i in range(3)]
    d = V((1, 0.3, 0.1))
    for _ in range(50): d = V([sum(cov[i][j] * d[j] for j in range(3)) for i in range(3)]).normalized()
    ends = sorted(vs, key=lambda p: (p - c).dot(d)); e0, e1 = ends[0], ends[-1]
    if (e0 - st_c).length > (e1 - st_c).length: d = -d
    GRIP.append(c); GAX.append(d)
gbm.free()
print('GRIPS', [tuple(round(x, 3) for x in g) for g in GRIP], [tuple(round(x, 2) for x in d) for d in GAX])

# chain: the belt round the chainring and the sprocket, a 7 x 6 mm band on the chain line
r1 = (box(ring)[1].z - box(ring)[0].z) / 2 - 0.005; r2 = (box(cog)[1].z - box(cog)[0].z) / 2 - 0.004; cx = centre(ring).x
C2 = V((R.y, R.z)); C1 = V((BB.y, BB.z))
cloud = [C1 + r1 * V((math.cos(t), math.sin(t))) for t in (2 * math.pi * i / 90 for i in range(90))] + [C2 + r2 * V((math.cos(t), math.sin(t))) for t in (2 * math.pi * i / 40 for i in range(40))]
def hull(P):
    P = sorted(set((round(p.x, 6), round(p.y, 6)) for p in P))
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo_, up_ = [], []
    for p in P:
        while len(lo_) >= 2 and cr(lo_[-2], lo_[-1], p) <= 0: lo_.pop()
        lo_.append(p)
    for p in reversed(P):
        while len(up_) >= 2 and cr(up_[-2], up_[-1], p) <= 0: up_.pop()
        up_.append(p)
    return [V(p) for p in lo_[:-1] + up_[:-1]]
H = hull(cloud); per = sum((H[(i + 1) % len(H)] - H[i]).length for i in range(len(H))); N = 96; loop = []
acc = 0; i = 0; seg = (H[1] - H[0]).length
for k in range(N):                                                # resample evenly along the hull
    t = k * per / N
    while acc + seg < t: acc += seg; i += 1; seg = (H[(i + 1) % len(H)] - H[i % len(H)]).length
    a = H[i % len(H)]; b = H[(i + 1) % len(H)]; loop.append(a + (b - a) * ((t - acc) / max(seg, 1e-9)))
cbm = bmesh.new(); rings = []
for k, p in enumerate(loop):
    tg = (loop[(k + 1) % N] - loop[k - 1]).normalized(); n = V((tg.y, -tg.x))
    cen = (C1 + C2) / 2
    if n.dot(p - cen) < 0: n = -n
    rings.append([cbm.verts.new(V((cx + dx, p.x + n.x * dn, p.y + n.y * dn))) for dx, dn in ((-0.0035, -0.003), (0.0035, -0.003), (0.0035, 0.003), (-0.0035, 0.003))])
for k in range(N):
    A, B = rings[k], rings[(k + 1) % N]
    for j in range(4): cbm.faces.new((A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]))
bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces[:])
chme = bpy.data.meshes.new('chain'); cbm.to_mesh(chme); cbm.free(); chme.materials.append(M['Black'])
chob = bpy.data.objects.new('ChainLoop', chme); bpy.context.scene.collection.objects.link(chob)
meshes = [o for o in meshes if o not in chain]
for o in chain: bpy.data.objects.remove(o)

# lamps: a round lamp on the front of the stem, a red one under the end of the rack
def cyl(bm_, c, axis, r, h, n, mside, mcap, mi):
    ax_ = axis.normalized(); t1 = ax_.orthogonal().normalized(); t2 = ax_.cross(t1)
    a0 = [bm_.verts.new(c - ax_ * h / 2 + r * (math.cos(2 * math.pi * k / n) * t1 + math.sin(2 * math.pi * k / n) * t2)) for k in range(n)]
    a1 = [bm_.verts.new(c + ax_ * h / 2 + r * (math.cos(2 * math.pi * k / n) * t1 + math.sin(2 * math.pi * k / n) * t2)) for k in range(n)]
    for k in range(n): f = bm_.faces.new((a0[k], a0[(k + 1) % n], a1[(k + 1) % n], a1[k])); f.material_index = mi[mside]
    f = bm_.faces.new(a1); f.material_index = mi[mcap]; f = bm_.faces.new(list(reversed(a0))); f.material_index = mi['Black']
def cube(bm_, c, half, m, mi):
    r_ = bmesh.ops.create_cube(bm_, size=1.0)
    for v_ in r_['verts']: v_.co = c + V((v_.co.x * 2 * half[0], v_.co.y * 2 * half[1], v_.co.z * 2 * half[2]))
    for f in bm_.faces:
        if all(v_ in r_['verts'] for v_ in f.verts): f.material_index = mi[m]
lbm = bmesh.new(); mi = {'Black': 0, 'LampW': 1, 'LampR': 2, 'Alloy': 3}
sl, sh = box(stem); lampF = V((0, sh.y + 0.03, (sl.z + sh.z) / 2 - 0.07))
cube(lbm, lampF + V((0, -0.022, 0.025)), (0.006, 0.02, 0.004), 'Alloy', mi)          # bracket up to the stem
cyl(lbm, lampF, V((0, 1, 0)), 0.024, 0.045, 16, 'Black', 'LampW', mi)
rl, rh = box(rack); lampR = V((0, rl.y - 0.012, rh.z - 0.03))
cube(lbm, lampR, (0.028, 0.012, 0.018), 'Black', mi); cube(lbm, lampR + V((0, -0.0125, 0)), (0.024, 0.001, 0.014), 'LampR', mi)
lme = bpy.data.meshes.new('lamps'); lbm.to_mesh(lme); lbm.free()
for n_ in ('Black', 'LampW', 'LampR', 'Alloy'): lme.materials.append(M[n_])
lob = bpy.data.objects.new('Lamps', lme); bpy.context.scene.collection.objects.link(lob)

# objects
def join(objs, name, origin, parent=None):
    objs = [o for o in objs if o.name in bpy.data.objects]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
        if len(objs) > 1: bpy.ops.object.join()
    o = objs[0]; o.name = name; o.data.name = name
    o.data.transform(Matrix.Translation(-origin)); o.location = origin if parent is None else origin - parent.location
    if parent is not None: o.parent = parent
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    print('OBJ', name, sum(len(p.vertices) - 2 for p in o.data.polygons)); return o
rest = [o for o in bpy.data.objects if o.type == 'MESH' and o not in wheelF + wheelR + crank + pedL + pedR + seat]
bikeob = join(rest, 'Bike', V((0, 0, 0)))
seatob = join(seat, 'Seat', ST_TOP)
join(wheelF, 'WheelF', F); join(wheelR, 'WheelR', R)
crk = join(crank, 'Crank', BB); join(pedL, 'PedalL', pL, crk); join(pedR, 'PedalR', pR, crk)
bikeob['wheelR'] = WHEEL_R; bikeob['gear'] = round(WHEEL_R * RATIO, 4); bikeob['seat0'] = round(SEAT0, 4); bikeob['u'] = [round(c, 5) for c in U]
for m in list(bpy.data.materials):
    if not m.users: bpy.data.materials.remove(m)
for me in list(bpy.data.meshes):
    if not me.users: bpy.data.meshes.remove(me)
geom = {'BB': list(BB), 'U_ST': list(U), 'ST_TOP': list(ST_TOP), 'SEAT0': SEAT0, 'SADDLE_UP': SADDLE_UP, 'SIT_DY': SIT_DY, 'CRANK': CRANK, 'PEDAL_X': PEDAL_X,
        'GRIP': [list(g) for g in GRIP], 'GRIP_AXIS': [list(d) for d in GAX], 'WHEEL_R': WHEEL_R, 'R_AX': list(R), 'F_AX': list(F), 'ARM_REACH': ARM_REACH}
json.dump({k: ([round(x, 5) for x in v] if isinstance(v, list) and v and not isinstance(v[0], list) else [[round(x, 5) for x in q] for q in v] if isinstance(v, list) else round(v, 5)) for k, v in geom.items()}, open(GEOM, 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=True)
print('OUT', os.path.getsize(OUT), 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
