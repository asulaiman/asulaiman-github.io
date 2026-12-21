# Hogtown Horde cyclist rider: a Microsoft Rocketbox avatar (MIT) posed onto a bike. Rocketbox has no cycling clips, so the
# pose is solved here, frame by frame: hips on the saddle, two-bone IK for the legs to the pedals (with ankling) and for the arms to the
# grips, torso lean fitted to the reach, fingers curled round the grips, head up.
#   blender -b -P rider.py -- avatar.fbx texdir out.glb courier|commuter [bike_geom.json]
# Without bike_geom.json it fits bike.py's hybrid; with it, the bike sfbike.py wrote it for (the game's bike).
# texdir holds body.jpg, head.jpg, opacity.png, body_nor.jpg, head_nor.jpg (prep_tex.py makes them from the Rocketbox TGAs).
# Clips: Ride (one crank turn, 24 frames, crank angle = 2 pi t / duration, right crank up at 0), Stop (stopped at a crossing: right foot on
# the pedal at STOP_PHASE, left toe on the road, bike and rider leaned left by the 'stopLean' angle the game applies to both).
# Extras on the armature tell the game where the saddle goes for this rider ('seat': seatpost exposure) and how far to lean at a stop.
import bpy, bmesh, sys, os, math, json
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bike as BK

argv = sys.argv[sys.argv.index('--') + 1:]; FBX, TEX, OUT, KIND = argv[:4]
if len(argv) > 4:                                                                          # another bike: its contact points from sfbike.py
    G = json.load(open(argv[4]))
    for k in ('BB', 'U_ST', 'ST_TOP'): setattr(BK, k, V(G[k]))
    for k in ('SADDLE_UP', 'SIT_DY', 'CRANK', 'PEDAL_X', 'ARM_REACH'): setattr(BK, k, G[k])
    BK.GRIP = [V(g) for g in G['GRIP']]; BK.GRIP_AXIS = [V(g) for g in G['GRIP_AXIS']]
STOP_PHASE = math.radians(60)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 24
bpy.ops.import_scene.fbx(filepath=FBX, ignore_leaf_bones=False)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mesh = next(o for o in bpy.data.objects if o.type == 'MESH')
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
def apply_all():
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_all(); arm.rotation_euler = (0, 0, math.pi); apply_all()                       # metres, feet on z = 0, facing +Y like the bike
arm.name = 'Rider'; mesh.name = 'RiderBody'
ground = min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices)
if abs(ground) > 0.005: arm.location.z -= ground; apply_all()
upd = lambda: bpy.context.view_layer.update()
PB = arm.pose.bones; BN = arm.data.bones
for pb in PB: pb.rotation_mode = 'QUATERNION'
def reset():
    for pb in PB: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    upd()
def hd(n): return PB[n].head.copy()
def rot_about(n, q, pivot=None):
    pb = PB[n]; h = pb.head.copy() if pivot is None else pivot
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix; upd()
def basis(d, f):
    d = d.normalized(); f = (f - f.dot(d) * d).normalized(); return Matrix((d, f, d.cross(f))).transposed()
REF = {}
def ref(n, v): REF[n] = BN[n].matrix_local.to_3x3().inverted() @ V(v)                  # a direction carried by bone n, given at rest
def cur(n): return PB[n].matrix.to_3x3() @ REF[n]
def align(n, child, d_t, f_t):
    """Turn bone n about its head so the direction to `child`'s head becomes d_t, with its reference vector toward f_t."""
    d_c = hd(child) - hd(n); R = basis(d_t, f_t) @ basis(d_c, cur(n)).transposed(); rot_about(n, R.to_quaternion())
def twist(n, child, ang):
    rot_about(n, Quaternion((hd(child) - hd(n)).normalized(), ang))

S = {'L': -1, 'R': 1}                                                                      # left is -X now
for s in 'LR':
    ref(f'Bip01 {s} Thigh', (0, 1, 0)); ref(f'Bip01 {s} Calf', (0, 1, 0)); ref(f'Bip01 {s} Foot', (0, 0, 1))
    ref(f'Bip01 {s} UpperArm', (0, -1, 0)); ref(f'Bip01 {s} Forearm', (0, -1, 0)); ref(f'Bip01 {s} Hand', (S[s], 0, 0))
for n in ('Bip01 Head', 'Bip01 Neck', 'Bip01 Pelvis'): ref(n, (0, 1, 0))
REF_UP = BN['Bip01 Head'].matrix_local.to_3x3().inverted() @ V((0, 0, 1))
rest = {b.name: b.head_local.copy() for b in BN}
L1 = (rest['Bip01 L Calf'] - rest['Bip01 L Thigh']).length; L2 = (rest['Bip01 L Foot'] - rest['Bip01 L Calf']).length
fv = rest['Bip01 L Foot'] - rest['Bip01 L Toe0']; LF = math.hypot(fv.y, fv.z); G0 = math.atan2(fv.z, -fv.y)   # ball to ankle, side plane
LU = (rest['Bip01 L Forearm'] - rest['Bip01 L UpperArm']).length; LA = (rest['Bip01 L Hand'] - rest['Bip01 L Forearm']).length
LH = (rest['Bip01 L Finger2'] - rest['Bip01 L Hand']).length; HIPX = abs(rest['Bip01 L Thigh'].x)
print('LEGS', round(L1, 3), round(L2, 3), 'FOOT', round(LF, 3), round(math.degrees(G0), 1), 'ARMS', round(LU, 3), round(LA, 3), 'HAND', round(LH, 3))

def pedal(phi, s):  # pedal spindle centre for side s at crank phase phi (right crank up at 0, turning forward)
    a = phi if s == 'R' else phi + math.pi
    return BK.BB + V((S[s] * BK.PEDAL_X, BK.CRANK * math.sin(a), BK.CRANK * math.cos(a)))
def ball(phi, s): return pedal(phi, s) + V((0, 0, 0.0355))
def ankle_for(B, s, delta, up=V((0, 0, 1)), fwd=V((0, 1, 0))):
    g = G0 + delta; return B + LF * (-math.cos(g) * fwd + math.sin(g) * up) + V((-S[s] * 0.028, 0, 0))
def ankling(phi, s):
    a = phi if s == 'R' else phi + math.pi
    return math.radians(9 - 9 * math.cos(a - 0.35))                                        # toes drop through the bottom of the stroke

# saddle: sit point over the seatpost clamp; the hip joints sit above and a touch ahead of it
HIP_UP, HIP_FWD = 0.105, -0.005
def saddle_top(seat): t = BK.ST_TOP + seat * BK.U_ST; return V((0, t.y + getattr(BK, 'SIT_DY', -0.025), t.z + BK.SADDLE_UP))
def hip_centre(seat): return saddle_top(seat) + V((0, HIP_FWD, HIP_UP))
def reach(seat):
    h = hip_centre(seat); return max((ankle_for(ball(p, s), s, ankling(p, s)) - (h + V((S[s] * HIPX, 0, 0)))).length
                                      for s in 'LR' for p in [i * math.pi / 24 for i in range(48)])
SEAT = min((x / 1000 for x in range(60, 320)), key=lambda x: abs(reach(x) - 0.955 * (L1 + L2)))
print('SEAT', round(SEAT, 3), 'reach', round(reach(SEAT) / (L1 + L2), 3))

def hand_frame(s, lean_extra=0.0):
    d = V((S[s] * 0.22, 0.82, -0.5)).normalized(); u = V((S[s] * 0.12, 0.3, 1.0))
    ga = getattr(BK, 'GRIP_AXIS', None)                                                    # swept-back grips: the hand turns part way with the grip,
    if ga:                                                                                 # which then lies diagonally across the palm
        g = ga[0 if s == 'L' else 1]; ang = math.atan2(g.y, g.x) - math.atan2(0, S[s]); ang = (ang + math.pi) % (2 * math.pi) - math.pi
        R = Matrix.Rotation(GRIP_TURN * ang, 3, 'Z'); d = R @ d; u = R @ u
    u = (u - u.dot(d) * d).normalized(); return d, u
GRIP_TURN = float(os.environ.get('GRIP_TURN', 0.5))
def wrist_target(s):
    d, u = hand_frame(s); return BK.GRIP[0 if s == 'L' else 1] + 0.021 * u - 0.55 * LH * d

def torso(hip, lean, roll=0.0, yaw=0.0):
    reset(); pb = PB['Bip01 Pelvis']
    rot_about('Bip01 Pelvis', Quaternion(V((1, 0, 0)), -0.5 * lean))
    if roll: rot_about('Bip01 Pelvis', Quaternion(V((0, 1, 0)), roll))
    if yaw: rot_about('Bip01 Pelvis', Quaternion(V((0, 0, 1)), yaw))
    pb.matrix = Matrix.Translation(hip - pb.head) @ pb.matrix; upd()
    for n, k in (('Bip01 Spine1', 0.24), ('Bip01 Spine2', 0.26)): rot_about(n, Quaternion(V((1, 0, 0)), -k * lean))
    if roll: rot_about('Bip01 Spine2', Quaternion(V((0, 1, 0)), -1.6 * roll))
def fit_lean(hip):
    best = None
    for deg in range(10, 75):
        torso(hip, math.radians(deg)); e = sum(abs((wrist_target(s) - hd(f'Bip01 {s} UpperArm')).length - getattr(BK, 'ARM_REACH', 0.93) * (LU + LA)) for s in 'LR')
        if best is None or e < best[0]: best = (e, math.radians(deg))
    return best[1]

def two_bone(top, mid, end, H, A, pole, L1, L2):
    d = A - H; D = min(d.length, (L1 + L2) * 0.9995); e = d.normalized(); p = (pole - pole.dot(e) * e).normalized()
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D); h = math.sqrt(max(L1 * L1 - a * a, 0)); K = H + a * e + h * p
    align(top, mid, K - H, p); A2 = H + e * D; align(mid, end, A2 - K, p if top.endswith('Thigh') else p)
    return K
def leg(s, A, B, up=V((0, 0, 1)), pole=None):
    t, c, f, z = (f'Bip01 {s} {b}' for b in ('Thigh', 'Calf', 'Foot', 'Toe0'))
    pole = pole or V((S[s] * 0.14, 1, 0.1)).normalized()
    two_bone(t, c, f, hd(t), A, pole, (hd(c) - hd(t)).length, (hd(f) - hd(c)).length)
    align(f, z, B - hd(f), up)
def curl(s, d, u):
    k = u.cross(d).normalized()
    for fi, angs in (('1', (50, 62, 42)), ('2', (55, 65, 45)), ('3', (58, 66, 45)), ('4', (62, 66, 45)), ('0', (18, 22, 20))):
        for j, suf in enumerate(('', '1', '2')):
            n = f'Bip01 {s} Finger{fi}{suf}'
            if n in PB: rot_about(n, Quaternion(k if fi != '0' else (k + 0.6 * d).normalized(), math.radians(angs[j])))
def arm_to(s):
    c, ua, fa, hn, f2 = (f'Bip01 {s} {b}' for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger2'))
    rot_about(c, Quaternion(V((0, 0, 1)), -S[s] * math.radians(10)))                       # shoulders reach forward a little
    d, u = hand_frame(s); W = wrist_target(s); pole = V((S[s] * 0.75, -0.45, -0.5)).normalized()
    two_bone(ua, fa, hn, hd(ua), W, pole, (hd(fa) - hd(ua)).length, (hd(hn) - hd(fa)).length)
    ax = (hd(hn) - hd(fa)).normalized(); dc = cur(hn); dc = (dc - dc.dot(ax) * ax); ut = (u - u.dot(ax) * ax)    # half the pronation in the forearm
    if dc.length > 1e-4 and ut.length > 1e-4:
        ang = dc.normalized().angle(ut.normalized()); sg = 1 if dc.cross(ut).dot(ax) > 0 else -1; twist(fa, hn, 0.5 * sg * ang)
    align(hn, f2, d, u); curl(s, d, u)
def look(fwd_t, up_t=V((0, 0, 1))):
    for n, k in (('Bip01 Neck', 0.45), ('Bip01 Head', 1.0)):
        cf = cur(n); R = basis(fwd_t, up_t) @ basis(cf, PB[n].matrix.to_3x3() @ (REF_UP if n == 'Bip01 Head' else BN[n].matrix_local.to_3x3().inverted() @ V((0, 0, 1)))).transposed()
        q = Quaternion((1, 0, 0, 0)).slerp(R.to_quaternion(), k); rot_about(n, q)

HIP = hip_centre(SEAT); LEAN = fit_lean(HIP); print('LEAN', round(math.degrees(LEAN), 1))
def key(f):
    for pb in PB: pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
def ride(phi):
    torso(HIP, LEAN, roll=math.radians(2.2) * math.sin(phi), yaw=math.radians(1.5) * math.sin(phi))
    look(V((0, math.cos(math.radians(-8)), math.sin(math.radians(-8)))))                    # neck first: it carries the shoulders
    for s in 'LR': B = ball(phi, s); leg(s, ankle_for(B, s, ankling(phi, s)), B)
    for s in 'LR': arm_to(s)
# stop: the left toe reaches the road with the whole rig leaned over by LAM
def stop_targets(lam):
    tilt = Matrix.Rotation(lam, 3, 'Y')                                                    # world to bike space (rig leans -lam about Y)
    Bw = V((-0.33, BK.BB.y - 0.02, 0.027)); upb = tilt @ V((0, 0, 1)); fwd = V((0, 1, 0))
    B = tilt @ Bw; A = ankle_for(B, 'L', math.radians(32), upb, fwd); return B, A, upb
STOP_HIP = HIP + V((0, 0.075, -0.045))                                                     # slid forward off the saddle nose, weight on the left
def stop_reach(lam):
    B, A, _ = stop_targets(lam); return (A - (STOP_HIP + V((-HIPX, 0, -0.02)))).length
LAM = next((math.radians(d / 2) for d in range(8, 30) if stop_reach(math.radians(d / 2)) < 0.975 * (L1 + L2)), math.radians(14))
print('STOP lean', round(math.degrees(LAM), 1))
def stop():
    torso(STOP_HIP, LEAN * 0.82, roll=math.radians(4))
    up = Matrix.Rotation(LAM, 3, 'Y') @ V((0, 0, 1)); look(V((0, 1, 0)), up)
    B = ball(STOP_PHASE, 'R'); leg('R', ankle_for(B, 'R', math.radians(6)), B)
    B, A, upb = stop_targets(LAM); leg('L', A, B, upb, V((-0.55, 1, 0)).normalized())
    for s in 'LR': arm_to(s)

bpy.context.view_layer.objects.active = arm; ad = arm.animation_data_create(); acts = []
for name, frames, fn in (('Ride', 25, lambda f: ride(2 * math.pi * f / 24)), ('Stop', 13, lambda f: stop())):
    act = bpy.data.actions.new(name); ad.action = act
    for f in range(frames):
        if name == 'Stop' and 0 < f < 12: continue
        fn(f); key(f)
    act.use_fake_user = True; acts.append(act); ad.action = None; print('CLIP', name)

# ---------- Fall: knocked off by a puck ----------
# The game tips the bike onto its left side over FALL_TIP seconds (angle = 82 deg * (t / FALL_TIP)^2). The rider goes with it for a
# quarter second, is thrown forward and left, braces with the left arm, lands on the left shoulder and hip ahead of the front wheel,
# and rolls onto the back with the knees up. Limbs blend ride -> fling -> sprawl; the whole body is carried by the root bone (the pelvis), and every
# frame from the impact on is dropped onto the road by the skinned mesh's lowest vertex.
FALL_TIP, FALL_N = 0.45, 37
def snap(): return {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in PB}
def put(a, b=None, w=0.0):
    for pb in PB:
        qa, la = a[pb.name]
        if b is None: pb.rotation_quaternion, pb.location = qa, la
        else: qb, lb = b[pb.name]; pb.rotation_quaternion = qa.slerp(qb, w); pb.location = la.lerp(lb, w)
    upd()
def point(n, child, d, k=1.0):
    cd = (hd(child) - hd(n)).normalized(); q = Quaternion((1, 0, 0, 0)).slerp(cd.rotation_difference(d.normalized()), k); rot_about(n, q)
def relax_fingers():
    for pb in PB:
        if 'Finger' in pb.name: pb.matrix_basis = Matrix.Identity(4)
    upd()
ride(0); P_RIDE = snap()
# fling: still seated, legs on the pedals, the left arm shoots out and down to break the fall, the right flies up, head turns to the road
for nm, d, k in (('L', V((-0.85, 0.35, -0.4)), 1.0), ('R', V((0.55, 0.35, 0.75)), 1.0)):
    point(f'Bip01 {nm} UpperArm', f'Bip01 {nm} Forearm', d, k); point(f'Bip01 {nm} Forearm', f'Bip01 {nm} Hand', d + V((0, 0.25, 0.15)), 0.8)
relax_fingers()
rot_about('Bip01 Neck', Quaternion(V((0, 1, 0)), math.radians(-18))); rot_about('Bip01 Head', Quaternion(V((0, 0, 1)), math.radians(14)))
P_FLING = snap()
# sprawl, built upright and laid down by the root: hips and knees flexed (the left more), arms out with soft elbows, head turned
reset()
for nm, th, ca, sp in (('L', 55, -80, 12), ('R', 28, -38, -8)):
    rot_about(f'Bip01 {nm} Thigh', Quaternion(V((1, 0, 0)), math.radians(th))); rot_about(f'Bip01 {nm} Thigh', Quaternion(V((0, 1, 0)), math.radians(sp)))
    rot_about(f'Bip01 {nm} Calf', Quaternion(V((1, 0, 0)), math.radians(ca)))
    rot_about(f'Bip01 {nm} Foot', Quaternion(V((1, 0, 0)), math.radians(25)))
for nm, ab, el in (('L', 34, -50), ('R', -24, 32)):
    rot_about(f'Bip01 {nm} UpperArm', Quaternion(V((0, 1, 0)), math.radians(ab))); rot_about(f'Bip01 {nm} Forearm', Quaternion(V((0, 0, 1)), math.radians(el)))
rot_about('Bip01 Spine1', Quaternion(V((1, 0, 0)), math.radians(-8))); rot_about('Bip01 Neck', Quaternion(V((1, 0, 0)), math.radians(-10)))
rot_about('Bip01 Head', Quaternion(V((0, 0, 1)), math.radians(-30)))
P_LAND = snap()
Ry = lambda d: Quaternion(V((0, 1, 0)), math.radians(d)); Rx = lambda d: Quaternion(V((1, 0, 0)), math.radians(d))
QK = [(0, Quaternion()), (6, Ry(-28) @ Rx(-6)), (10, Ry(-62) @ Rx(-16)), (14, Ry(-96) @ Rx(-10)), (21, Rx(62) @ Ry(-92)), (28, Rx(86) @ Ry(-90)), (36, Rx(88) @ Ry(-89))]
PK = [(0, V((0, 0, 0))), (6, V((0, 0.12, 0))), (10, V((-0.45, 0.75, 0))), (14, V((-0.5, 1.15, 0))), (21, V((-0.55, 1.4, 0))), (28, V((-0.55, 1.5, 0))), (36, V((-0.55, 1.52, 0)))]
def track(K, f, mix):
    for (f0, a), (f1, b) in zip(K, K[1:]):
        if f0 <= f <= f1: u = (f - f0) / (f1 - f0); return mix(a, b, u * u * (3 - 2 * u))
    return K[-1][1]
def low():
    dg = bpy.context.evaluated_depsgraph_get(); ev = mesh.evaluated_get(dg); me = ev.to_mesh(); z = min((mesh.matrix_world @ v.co).z for v in me.vertices); ev.to_mesh_clear(); return z
act = bpy.data.actions.new('Fall'); ad.action = act; root = PB['Bip01 Pelvis']
for f in range(FALL_N):
    if f <= 5: put(P_RIDE, P_FLING, (f / 5) ** 0.7)
    elif f <= 17: u = (f - 5) / 12; put(P_FLING, P_LAND, u * u * (3 - 2 * u))
    else: put(P_LAND)
    anchor = hd('Bip01 Pelvis'); Q = track(QK, f, lambda a, b, u: a.slerp(b, u)); D = track(PK, f, lambda a, b, u: a.lerp(b, u))
    t = f / 24; tip = math.radians(82) * min(1.0, t / FALL_TIP) ** 2
    tip = min(tip, math.radians(82) * (6 / 24 / FALL_TIP) ** 2)                               # rides the tipping bike about the tyre contact line
    P = Quaternion(V((0, 1, 0)), -tip) @ anchor + D                                           # until it lets go (frame 6), then is thrown clear
    root.matrix = Matrix.Translation(P) @ Q.to_matrix().to_4x4() @ Matrix.Translation(-anchor) @ root.matrix; upd()
    z = low()
    if f >= 14 or z < 0: root.matrix = Matrix.Translation(V((0, 0, -z + 0.004))) @ root.matrix; upd()   # on the road from the impact on
    elif 7 <= f < 14: root.matrix = Matrix.Translation(V((0, 0, -(z) * ((f - 6) / 8) ** 0.9))) @ root.matrix; upd()  # falling the rest of the way
    key(f)
act.use_fake_user = True; acts.append(act); ad.action = None; arm['fallTip'] = FALL_TIP; print('CLIP Fall')
for a in acts: t = ad.nla_tracks.new(); t.name = a.name; t.strips.new(a.name, 0, a)
reset()
arm['seat'] = round(SEAT, 4); arm['stopLean'] = round(LAM, 4); arm['stopPhase'] = round(STOP_PHASE, 4); arm['kind'] = KIND

# ---------- accessories, skinned rigidly to one bone ----------
def bvh():
    bm = bmesh.new(); bm.from_mesh(mesh.data); bm.transform(mesh.matrix_world); return BVHTree.FromBMesh(bm), bm
def skinned(name, bm, bone, mats, split=None):
    """split = (upper bone, z0, z1): vertices blend from `bone` below z0 to the upper bone above z1."""
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(35)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.parent = arm
    vg = ob.vertex_groups.new(name=bone)
    if split:
        ug = ob.vertex_groups.new(name=split[0])
        for v in me.vertices:
            w = min(1, max(0, (v.co.z - split[1]) / (split[2] - split[1]))); w = w * w * (3 - 2 * w)
            if w < 1: vg.add([v.index], 1 - w, 'REPLACE')
            if w > 0: ug.add([v.index], w, 'REPLACE')
    else: vg.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm; print('ACC', name, len(me.polygons)); return ob
def pmat(name, col, rough=0.7, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = BK.lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
tree, tbm = bvh()
def surf(p, off):
    loc, nrm, i, dist = tree.find_nearest(p); return loc + nrm * off if loc else p
if KIND == 'courier':                                                                     # insulated delivery bag on the back, with straps
    back = min(v.co.y for v in tbm.verts if abs(v.co.x) < 0.1 and 1.05 < v.co.z < 1.3)          # shoulder blades, below the hood
    bm = bmesh.new(); M = [pmat('Bag', 0x1C1E22, 0.8), pmat('BagTrim', 0xB8BCC2, 0.35, 0.6)]
    c = V((0, back - 0.145, 1.17)); hx, hy, hz = 0.2, 0.15, 0.2
    res = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(2 * hx, 2 * hy, 2 * hz), verts=bm.verts); bmesh.ops.translate(bm, vec=c, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.035, segments=3, affect='EDGES', profile=0.5)
    for f in bm.faces: f.material_index = 0
    for z in (c.z + 0.1, c.z - 0.12):                                                       # reflective bands round the bag
        for f in bm.faces:
            fc = f.calc_center_median()
            if abs(fc.z - z) < 0.016 and abs(f.normal.z) < 0.3: f.material_index = 1
    for sx in (-1, 1):                                                                       # straps over the shoulders and under the arms
        pts = [V((sx * 0.1, back - 0.01, 1.36)), V((sx * 0.11, back + 0.04, 1.47)), V((sx * 0.12, 0.0, 1.53)), V((sx * 0.125, 0.08, 1.46)), V((sx * 0.13, 0.11, 1.33)),
               V((sx * 0.15, 0.1, 1.2)), V((sx * 0.19, 0.0, 1.12)), V((sx * 0.17, back - 0.01, 1.1))]
        pts = [surf(p, 0.012) for p in pts]; rows = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); loc, n, _, _ = tree.find_nearest(p); n = n or V((0, 0, 1)); w = t.cross(n).normalized() * 0.022
            rows.append([bm.verts.new(p + w + n * 0.003), bm.verts.new(p - w + n * 0.003), bm.verts.new(p - w - n * 0.003), bm.verts.new(p + w - n * 0.003)])
        for i in range(len(rows) - 1):
            for k in range(4): f = bm.faces.new([rows[i][k], rows[i][(k + 1) % 4], rows[i + 1][(k + 1) % 4], rows[i + 1][k]]); f.material_index = 0
    for v in bm.verts:                                                                       # the box itself stays rigid on the mid spine
        if abs(v.co.x) < hx + 0.001 and v.co.y < back - 0.004: v.tag = True
    skinned('Bag', bm, 'Bip01 Spine1', M, ('Bip01 Spine2', 1.3, 1.42))                      # it sits on the back below the upper-spine pivot
else:                                                                                      # commuter: a vented helmet over the hair
    eye = rest['Bip01 LEye']; hv = [v.co for v in tbm.verts if v.co.z > eye.z - 0.02 and abs(v.co.x) < 0.12 and eye.y - 0.21 < v.co.y < eye.y + 0.04]
    lo, hi = V([min(p[i] for p in hv) for i in range(3)]), V([max(p[i] for p in hv) for i in range(3)])
    c = (lo + hi) / 2; c.z = eye.z + 0.005; rx, ry, rz = (hi.x - lo.x) / 2 + 0.024, (hi.y - lo.y) / 2 + 0.028, hi.z - c.z + 0.022
    bm = bmesh.new(); M = [pmat('Helmet', 0xE8E8E4, 0.35), pmat('HelmetVent', 0x15161A, 0.6)]; NU, NV = 40, 12; rows_o, rows_i = [], []
    for j in range(NV + 1):
        ro, ri = [], []
        for i in range(NU):
            a = 2 * math.pi * i / NU; front = max(0.0, math.cos(a - math.pi / 2))             # lower edge: high over the brow, low at the nape
            lat = (j / NV) * math.radians(88 + 18 * (1 - front) - 12 * front); x, y = math.cos(a) * math.sin(lat), math.sin(a) * math.sin(lat); z = math.cos(lat)
            p = c + V((x * rx, y * ry, z * rz)); ro.append(bm.verts.new(p)); ri.append(bm.verts.new(c + V((x * (rx - 0.016), y * (ry - 0.016), z * (rz - 0.016)))))
        rows_o.append(ro); rows_i.append(ri)
    for j in range(NV):
        for i in range(NU):
            vent = 2 <= j <= 7 and i % 5 == 2                                                  # eight slots front to back
            f = bm.faces.new([rows_o[j][i], rows_o[j + 1][i], rows_o[j + 1][(i + 1) % NU], rows_o[j][(i + 1) % NU]]); f.material_index = 1 if vent else 0
            f = bm.faces.new([rows_i[j][(i + 1) % NU], rows_i[j + 1][(i + 1) % NU], rows_i[j + 1][i], rows_i[j][i]]); f.material_index = 1
    for i in range(NU):
        f = bm.faces.new([rows_o[NV][i], rows_i[NV][i], rows_i[NV][(i + 1) % NU], rows_o[NV][(i + 1) % NU]]); f.material_index = 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    skinned('Helmet', bm, 'Bip01 Head', M)
tbm.free()

# ---------- materials: Rocketbox textures, softened ----------
for m in mesh.data.materials:
    part = m.name.split('_')[-1]; nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for n in list(nt.nodes):
        if n.type in ('TEX_IMAGE', 'NORMAL_MAP'): nt.nodes.remove(n)
    f = next((f'{TEX}/{part}.{x}' for x in ('png', 'jpg') if os.path.exists(f'{TEX}/{part}.{x}')), None)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    if part == 'opacity': nt.links.new(t.outputs['Alpha'], bsdf.inputs['Alpha']); m.blend_method = 'CLIP'; m.alpha_threshold = 0.5
    if os.path.exists(f'{TEX}/{part}_nor.jpg'):
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(f'{TEX}/{part}_nor.jpg'); tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.78; bsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.35
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
    export_optimize_animation_size=True, export_def_bones=False, export_image_format='AUTO', export_apply=False, export_extras=True)
print('OUT', os.path.getsize(OUT), json.dumps({'seat': SEAT, 'stopLean': LAM}))
