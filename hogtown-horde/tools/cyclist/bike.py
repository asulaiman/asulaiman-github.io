# Hogtown Horde cyclist: a city hybrid bike, built from scratch. Blender coordinates: X = rider's right, Y = forward, Z = up,
# origin on the ground midway between the axles. As a script: blender -b -P bike.py -- bike.glb
# Objects (the game drives them): Bike (frame, fork, bar, chain, fenders, rack, lamps), Seat (seatpost and saddle, origin at the top
# of the seat tube so a rider's saddle height is one slide along the tube), WheelF / WheelR (origin at the axle, spin about X),
# Crank (origin at the bottom bracket, turns about X) with PedalL / PedalR as children (origin at the spindle, kept level).
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, Quaternion

V = Vector
R_AX, F_AX = V((0, -0.51, 0.348)), V((0, 0.51, 0.348))          # axles; tyre outer radius 0.348
BB = V((0, -0.075, 0.278))
U_ST = V((0, -math.cos(math.radians(73)), math.sin(math.radians(73))))   # seat tube, bottom to top
ST_TOP = BB + 0.43 * U_ST
D_HT = V((0, math.cos(math.radians(71)), -math.sin(math.radians(71))))   # steering axis, pointing down
HT_TOP = V((0, 0.305, 0.815)); HT_BOT = HT_TOP + 0.15 * D_HT
STEM0 = HT_TOP - 0.045 * D_HT; BAR = STEM0 + 0.09 * V((0, math.cos(math.radians(14)), math.sin(math.radians(14))))
GRIP = [V((s * 0.245, BAR.y - 0.03, BAR.z + 0.028)) for s in (-1, 1)]    # grip centres, left then right
CRANK, PEDAL_X = 0.17, 0.125                                           # crank length; pedal centres at x = +-0.125
SEAT0 = 0.16                                                            # seatpost exposure the Seat object is built at
SADDLE_UP = 0.075                                                       # saddle top above the seatpost top
WHEEL_R = 0.348

def lin(h):
    c = [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255]
    return [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c] + [1]
MAT = {}
def mat(name, col, rough=0.5, metal=0.0, emit=None, k=1.0):
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit is not None: b.inputs['Emission Color'].default_value = lin(emit); b.inputs['Emission Strength'].default_value = k
    MAT[name] = m; return m
def mats():
    mat('Frame', 0x2A6EA8, 0.3, 0.3); mat('Black', 0x16171A, 0.55); mat('Alloy', 0xB4B8BE, 0.28, 1.0); mat('Tyre', 0x18191B, 0.85)
    mat('LampW', 0xF4F2EA, 0.2, 0, 0xFFF6E6, 4); mat('LampR', 0xA01010, 0.2, 0, 0xFF2010, 4)

class Part:
    def __init__(s, name):
        s.name, s.bm, s.mats = name, bmesh.new(), []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def ring_faces(s, A, B, m, closed=True):
        n = len(A)
        for k in range(n if closed else n - 1):
            f = s.bm.faces.new([A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]]); f.material_index = s.mi(m)
    def cap(s, ring, m, flip=False):
        f = s.bm.faces.new(list(reversed(ring)) if flip else ring); f.material_index = s.mi(m)
    def sweep(s, pts, r, m, seg=8, closed=False, caps=False, prof=None, up=None):
        """Sweep a circle (or prof: [(u, v)] in the normal/binormal plane) along pts. r may be a list (taper)."""
        pts = [V(p) for p in pts]; n = len(pts)
        T = [((pts[(i + 1) % n] if closed or i < n - 1 else pts[i]) - (pts[i - 1] if closed or i > 0 else pts[i])).normalized() for i in range(n)]
        N = (up.cross(T[0]) if up is not None else T[0].orthogonal()).normalized(); rows = []
        for i in range(n):
            if i:
                ax = T[i - 1].cross(T[i])
                if ax.length > 1e-7: N = Quaternion(ax.normalized(), T[i - 1].angle(T[i])) @ N
            B = T[i].cross(N); ri = r[i] if isinstance(r, (list, tuple)) else r
            P = prof or [(math.cos(2 * math.pi * k / seg), math.sin(2 * math.pi * k / seg)) for k in range(seg)]
            rows.append([s.bm.verts.new(pts[i] + ri * (u * N + v * B)) for u, v in P])
        for i in range(n if closed else n - 1): s.ring_faces(rows[i], rows[(i + 1) % n], m)
        if caps and not closed: s.cap(rows[0], m, True); s.cap(rows[-1], m)
        return rows
    def tube(s, a, b, r, m, seg=8, r1=None, caps=False):
        return s.sweep([a, b], [r, r if r1 is None else r1], m, seg, caps=caps)
    def lathe(s, c, prof, m, seg=32, caps=False):
        """Lathe [(radius, x)] about the X axis through c."""
        rows = [[s.bm.verts.new(c + V((x, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg)))) for k in range(seg)] for r, x in prof]
        for i in range(len(rows) - 1): s.ring_faces(rows[i], rows[i + 1], m)
        if caps: s.cap(rows[0], m, True); s.cap(rows[-1], m)
        return rows
    def box(s, c, h, m, rot=None):
        rot = rot or Matrix.Identity(3); c = V(c)
        vs = [s.bm.verts.new(c + rot @ V((sx * h[0], sy * h[1], sz * h[2]))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            f = s.bm.faces.new([vs[i] for i in q]); f.material_index = s.mi(m)
    def finish(s, origin=V((0, 0, 0)), parent=None, smooth=40):
        bmesh.ops.translate(s.bm, verts=s.bm.verts, vec=-origin)
        bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces)
        me = bpy.data.meshes.new(s.name); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        for p in me.polygons: p.use_smooth = True
        me.use_auto_smooth = True; me.auto_smooth_angle = math.radians(smooth)
        ob = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(ob); ob.location = origin
        if parent: ob.parent = parent; ob.location = origin - parent.location
        print('OBJ', s.name, sum(len(p.vertices) - 2 for p in me.polygons)); return ob

def bez(p0, p1, p2, n=8): return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in (i / n for i in range(n + 1))]
def arc(c, R, a0, a1, n, x=0.0):  # points on a circle about the X axis: angle from +Y toward +Z
    return [c + V((x, R * math.cos(a0 + (a1 - a0) * i / n), R * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def wheel(name, c, rear):
    W = Part(name); Al, Ty, Bk = MAT['Alloy'], MAT['Tyre'], MAT['Black']
    W.lathe(c, [(0.3045, -0.0095), (0.296, -0.0085), (0.296, 0.0085), (0.3045, 0.0095), (0.3155, 0.0112), (0.3155, -0.0112), (0.3045, -0.0095)], Al, 56)  # rim
    W.lathe(c, [(0.3150, 0.0108), (0.3225, 0.0172), (0.3320, 0.0190), (0.3410, 0.0165), (0.3468, 0.0090), (0.3480, 0.0),
                (0.3468, -0.0090), (0.3410, -0.0165), (0.3320, -0.0190), (0.3225, -0.0172), (0.3150, -0.0108)], Ty, 56)          # tyre
    W.lathe(c, [(0.008, -0.062), (0.016, -0.05), (0.018, -0.04), (0.029, -0.038), (0.029, -0.032), (0.016, -0.03), (0.016, 0.03), (0.029, 0.032),
                (0.029, 0.038), (0.018, 0.04), (0.016, 0.05), (0.008, 0.062)], Al, 14, caps=True)                                      # hub, flanges, axle
    W.lathe(c, [(0.04, -0.047), (0.081, -0.047), (0.081, -0.0445), (0.04, -0.0445)], MAT['Alloy'], 28, caps=False)                    # disc rotor
    if rear:
        for k in range(8): r = 0.064 - k * 0.0055; x = 0.022 + k * 0.0042; W.lathe(c, [(0.02, x), (r, x), (r, x + 0.0022), (0.02, x + 0.0022)], Bk, 22)  # cassette
    fl = [(-0.035, 1), (0.035, 0)] if not rear else [(-0.035, 1), (0.019, 0)]
    for k in range(32):                                                                     # 32 spokes, three-cross
        side = k % 2; fx = fl[side][0]; ra = 2 * math.pi * k / 32; dirn = 1 if (k // 2) % 2 else -1
        fa = ra + dirn * 3 * 2 * math.pi / 16 * 0.92
        a = c + V((fx, 0.026 * math.cos(fa), 0.026 * math.sin(fa))); b = c + V((fx * 0.08, 0.2985 * math.cos(ra), 0.2985 * math.sin(ra)))
        W.tube(a, b, 0.0011, Al, 3)
    return W

def build(seat=SEAT0):
    mats(); Fr, Bk, Al, Ty = MAT['Frame'], MAT['Black'], MAT['Alloy'], MAT['Tyre']
    B = Part('Bike')
    # frame: seat tube, top tube, down tube, head tube, stays
    B.tube(BB - 0.015 * U_ST, ST_TOP, 0.0158, Fr, 12)
    B.tube(ST_TOP - 0.03 * U_ST, ST_TOP + 0.012 * U_ST, 0.0185, Bk, 12)                              # seat clamp collar
    tt0 = BB + 0.40 * U_ST; tt1 = HT_TOP + 0.028 * D_HT
    B.sweep(bez(tt0, (tt0 + tt1) / 2 + V((0, 0, 0.012)), tt1, 6), [0.0165] * 4 + [0.018, 0.02, 0.021], Fr, 12)
    dt0 = BB + V((0, 0.02, 0.028)); dt1 = HT_BOT - 0.03 * D_HT
    B.sweep(bez(dt0, (dt0 + dt1) / 2 + V((0, 0, -0.01)), dt1, 6), [0.024, 0.023, 0.0215, 0.0205, 0.02, 0.021, 0.023], Fr, 12)
    B.tube(HT_TOP - 0.012 * D_HT, HT_BOT + 0.008 * D_HT, 0.0215, Fr, 14, caps=True)
    B.tube(HT_TOP - 0.028 * D_HT, HT_TOP - 0.008 * D_HT, 0.0225, Bk, 14, caps=True)                  # headset cups
    B.tube(HT_BOT + 0.004 * D_HT, HT_BOT + 0.016 * D_HT, 0.0225, Bk, 14, caps=True)
    B.tube(BB + V((-0.036, 0, 0)), BB + V((0.036, 0, 0)), 0.021, Fr, 14, caps=True)                   # bottom bracket shell
    ss0 = BB + 0.385 * U_ST
    for sx in (-1, 1):
        drop = R_AX + V((sx * 0.066, 0.012, 0.0))
        B.sweep(bez(ss0 + V((sx * 0.014, -0.006, 0)), (ss0 + drop) / 2 + V((sx * 0.024, 0, 0.01)), drop, 6), [0.0105, 0.0095, 0.009, 0.0085, 0.008, 0.0075, 0.0075], Fr, 8)
        cs0 = BB + V((sx * 0.03, -0.01, 0.0))
        B.sweep(bez(cs0, (cs0 + drop) / 2 + V((sx * 0.026, 0, -0.008)), drop, 6), [0.0125, 0.012, 0.011, 0.01, 0.009, 0.0085, 0.0085], Fr, 8)
        B.box(R_AX + V((sx * 0.066, 0.002, 0.004)), (0.003, 0.022, 0.018), Fr)                          # dropouts
        B.box(F_AX + V((sx * 0.052, -0.004, 0.006)), (0.003, 0.014, 0.016), Fr)
    # fork: steerer, crown, curved legs
    crown = HT_BOT + 0.03 * D_HT
    B.box(crown, (0.058, 0.018, 0.012), Fr, Matrix.Rotation(math.radians(-19), 3, 'X'))
    for sx in (-1, 1):
        p0 = crown + V((sx * 0.05, 0, -0.004)); p2 = F_AX + V((sx * 0.05, 0, 0.004)); p1 = crown + 0.27 * D_HT + V((sx * 0.052, 0, 0))
        B.sweep(bez(p0, p1, p2, 8), [0.0145, 0.014, 0.0135, 0.0125, 0.0115, 0.0105, 0.0095, 0.009, 0.0085], Fr, 10)
    # brakes: calipers on the left fork leg and left chainstay, hoses up to the levers
    B.box(F_AX + V((-0.058, -0.035, 0.055)), (0.012, 0.03, 0.022), Bk, Matrix.Rotation(math.radians(-40), 3, 'X'))
    B.box(R_AX + V((-0.072, 0.07, 0.03)), (0.012, 0.03, 0.022), Bk, Matrix.Rotation(math.radians(8), 3, 'X'))
    # cockpit: stem, riser bar, grips, levers, bell
    B.tube(HT_TOP - 0.008 * D_HT, STEM0 - 0.012 * D_HT, 0.0168, Bk, 12, caps=True)
    B.tube(STEM0 - 0.01 * V((0, 0.97, 0.24)), BAR + 0.012 * V((0, 0.97, 0.24)), 0.0165, Bk, 10, caps=True)
    B.tube(BAR + V((-0.03, 0, 0)), BAR + V((0.03, 0, 0)), 0.021, Bk, 12, caps=True)
    bar = [V((x, BAR.y - (0.03 if abs(x) > 0.15 else 0.03 * (abs(x) / 0.15) ** 2), BAR.z + (0.028 if abs(x) > 0.15 else 0.028 * min(1, abs(x) / 0.1)))) for x in
           (-0.315, -0.25, -0.18, -0.14, -0.1, -0.06, 0, 0.06, 0.1, 0.14, 0.18, 0.25, 0.315)]
    B.sweep(bar, [0.0111] * 5 + [0.0159] * 3 + [0.0111] * 5, Bk, 10, caps=True, up=V((0, 0, 1)))
    for g in GRIP:
        sx = 1 if g.x > 0 else -1
        B.tube(V((sx * 0.183, g.y, g.z)), V((sx * 0.318, g.y, g.z)), 0.0165, Ty, 12, caps=True)
        B.tube(V((sx * 0.318, g.y, g.z)), V((sx * 0.322, g.y, g.z)), 0.0175, Bk, 12, caps=True)
        B.box(V((sx * 0.172, g.y + 0.005, g.z + 0.008)), (0.014, 0.018, 0.016), Bk)                        # lever clamp
        B.sweep([V((sx * 0.168, g.y + 0.018, g.z + 0.006)), V((sx * 0.2, g.y + 0.045, g.z - 0.004)), V((sx * 0.27, g.y + 0.05, g.z - 0.01))], 0.0055, Al, 6, caps=True)
        hose = [V((sx * 0.17, g.y + 0.0, g.z + 0.02)), V((sx * 0.12, g.y + 0.06, g.z + 0.03)), V((sx * 0.04, HT_TOP.y + 0.06, HT_TOP.z - 0.02))]
        if sx < 0: hose += [V((-0.04, crown.y + 0.05, crown.z - 0.02)), F_AX + V((-0.06, -0.01, 0.2)), F_AX + V((-0.058, -0.03, 0.08))]
        else: hose += [V((0.03, HT_BOT.y - 0.02, HT_BOT.z - 0.02)), BB + V((0.025, 0.12, 0.06)), BB + V((-0.03, -0.12, -0.0)), R_AX + V((-0.072, 0.11, 0.04))]
        B.sweep(hose, 0.0026, Bk, 5)
    B.lathe(GRIP[0] + V((0.075, 0.0, 0.022)), [(0.0, -0.006), (0.019, -0.006), (0.019, 0.0), (0.012, 0.006), (0.0, 0.008)], Al, 14)  # bell
    # drivetrain: chain loop (static), front derailleur stub, rear derailleur cage
    cx, ringR, cogR = 0.055, 0.094, 0.036; d = R_AX - BB; L = d.length                               # chain: a belt round chainring and cog
    td = math.atan2(d.z, d.y); be = math.asin((ringR - cogR) / L); a_top = td - math.pi / 2 + be; a_bot = td + math.pi / 2 - be
    ch = [R_AX + V((cx, cogR * math.cos(a), cogR * math.sin(a))) for a in (a_top + (a_bot - a_top) * i / 8 for i in range(9))]
    ch += [BB + V((cx, ringR * math.cos(a), ringR * math.sin(a))) for a in (a_bot + (a_top + 2 * math.pi - a_bot) * i / 16 for i in range(17))]
    B.sweep(ch, 1.0, Al, closed=True, prof=[(-0.0035, -0.003), (0.0035, -0.003), (0.0035, 0.003), (-0.0035, 0.003)], up=V((1, 0, 0)))
    B.box(R_AX + V((0.07, -0.02, -0.075)), (0.008, 0.028, 0.045), Bk, Matrix.Rotation(math.radians(-15), 3, 'X'))          # rear derailleur
    B.box(BB + 0.16 * U_ST + V((0.035, 0.012, 0)), (0.012, 0.02, 0.016), Bk)                                                  # front derailleur
    # fenders: shallow channel section, struts to the dropouts
    fprof = [(0.008, -0.029), (0.0, -0.025), (-0.006, -0.012), (-0.008, 0.0), (-0.006, 0.012), (0.0, 0.025), (0.008, 0.029),
             (0.0055, 0.025), (-0.0025, 0.012), (-0.0045, 0.0), (-0.0025, -0.012), (0.0055, -0.025)]               # u points at the axle
    for c, a0, a1 in ((F_AX, math.radians(25), math.radians(200)), (R_AX, math.radians(-15), math.radians(118))):
        B.sweep(arc(c, 0.372, a0, a1, 26), 1.0, Bk, closed=False, caps=True, prof=fprof, up=V((1, 0, 0)))
        for sx in (-1, 1):
            for a in ((a0 + 0.35, ) if c is F_AX else (a0 + 0.2, )):
                p = c + V((sx * 0.024, 0.366 * math.cos(a), 0.366 * math.sin(a))); B.tube(p, c + V((sx * 0.058, 0, 0.012)), 0.0022, Al, 5)
    # rear rack, lamps, kickstand
    rz = R_AX.z + 0.36
    for sx in (-1, 1):
        B.sweep([V((sx * 0.062, -0.2, rz - 0.005)), V((sx * 0.065, -0.4, rz)), V((sx * 0.065, -0.6, rz)), V((sx * 0.06, -0.635, rz - 0.01))], 0.0055, Bk, 6, caps=True)
        B.tube(V((sx * 0.065, -0.585, rz - 0.004)), R_AX + V((sx * 0.07, -0.02, 0.012)), 0.0055, Bk, 6)
        B.tube(V((sx * 0.065, -0.44, rz - 0.004)), R_AX + V((sx * 0.07, 0.01, 0.014)), 0.0055, Bk, 6)
        B.tube(V((sx * 0.062, -0.2, rz - 0.005)), BB + 0.37 * U_ST + V((sx * 0.018, -0.02, 0)), 0.0045, Bk, 6)
    for y in (-0.27, -0.36, -0.45, -0.54): B.tube(V((-0.065, y, rz)), V((0.065, y, rz)), 0.004, Bk, 5)
    B.box(V((0, -0.642, rz - 0.022)), (0.03, 0.01, 0.014), Bk); B.box(V((0, -0.6525, rz - 0.022)), (0.024, 0.002, 0.009), MAT['LampR'])
    lamp = HT_BOT + 0.05 * D_HT + V((0, 0.035, 0.012))
    B.tube(lamp + V((0, -0.025, 0)), lamp + V((0, 0.03, 0)), 0.02, Bk, 14, caps=True)
    B.sweep([lamp + V((0, 0.0302, 0)), lamp + V((0, 0.0322, 0))], 0.016, MAT['LampW'], 14, caps=True)
    B.sweep([BB + V((-0.045, -0.06, -0.012)), BB + V((-0.07, -0.25, 0.02)), BB + V((-0.074, -0.34, 0.035))], 0.0065, Bk, 6, caps=True)
    bike = B.finish()
    # crank, pedals
    C = Part('Crank')
    ring = []
    for k in range(84):
        a = 2 * math.pi * k / 84; r = 0.0965 if k % 2 else 0.0925; ring.append((r, a))
    for x0, x1 in ((0.052, 0.056),):
        o = [C.bm.verts.new(BB + V((x0, r * math.cos(a), r * math.sin(a)))) for r, a in ring]; o1 = [C.bm.verts.new(BB + V((x1, r * math.cos(a), r * math.sin(a)))) for r, a in ring]
        i0 = [C.bm.verts.new(BB + V((x0, 0.072 * math.cos(a), 0.072 * math.sin(a)))) for r, a in ring]; i1 = [C.bm.verts.new(BB + V((x1, 0.072 * math.cos(a), 0.072 * math.sin(a)))) for r, a in ring]
        C.ring_faces(o, o1, Al); C.ring_faces(i1, i0, Al); C.ring_faces(o1, i1, Al); C.ring_faces(i0, o, Al)
    for k in range(4):                                                                          # spider arms
        a = math.pi / 2 + k * math.pi / 2 + math.pi / 4; C.tube(BB + V((0.058, 0, 0)), BB + V((0.056, 0.078 * math.cos(a), 0.078 * math.sin(a))), 0.007, Al, 6)
    C.tube(BB + V((-0.068, 0, 0)), BB + V((0.068, 0, 0)), 0.011, Al, 10, caps=True)
    for sx, up in ((1, 1), (-1, -1)):                                                             # right arm points up at phase 0
        a = BB + V((sx * 0.066, 0, 0)); b = BB + V((sx * 0.072, 0, up * CRANK))
        C.sweep([a, (a + b) / 2 + V((sx * 0.004, 0, 0)), b], [0.017, 0.013, 0.012], Al, 8, caps=True)
    crank = C.finish(BB)
    for sx, nm, up in ((-1, 'PedalL', -1), (1, 'PedalR', 1)):
        P = Part(nm); pc = BB + V((sx * PEDAL_X, 0, up * CRANK))
        P.tube(pc + V((-sx * 0.05, 0, 0)), pc + V((sx * 0.048, 0, 0)), 0.0055, Al, 8, caps=True)
        P.box(pc + V((sx * 0.006, 0, 0)), (0.043, 0.044, 0.0085), Bk)
        for dy in (-0.046, 0.046): P.box(pc + V((sx * 0.006, dy, 0)), (0.045, 0.004, 0.012), Bk)
        P.finish(pc, crank)
    # seat
    S = Part('Seat'); top = ST_TOP + seat * U_ST
    S.tube(ST_TOP - 0.06 * U_ST, top, 0.0136, Al, 12)
    S.box(top + V((0, 0, 0.012)), (0.016, 0.025, 0.012), Al)
    for sx in (-1, 1): S.sweep([top + V((sx * 0.018, -0.085, 0.036)), top + V((sx * 0.02, -0.04, 0.018)), top + V((sx * 0.02, 0.04, 0.018)), top + V((sx * 0.012, 0.085, 0.04))], 0.0035, Al, 5)
    rings = []
    for i in range(15):                                                                            # saddle: wide tail to narrow nose, padded top
        t = i / 14; y = -0.12 + 0.27 * t; w = 0.02 + 0.06 * (1 - t) ** 0.8; zt = top.z + SADDLE_UP - 0.008 * t + 0.004 * (1 - t) ** 4; h = 0.032 - 0.01 * t
        ring = []
        for k in range(16):
            a = 2 * math.pi * k / 16; ca, sa = math.cos(a), math.sin(a)
            x, z = (w * ca, zt - (1 - sa) * 0.45 * h) if sa >= 0 else (w * ca * (1 - 0.2 * -sa), zt - 0.45 * h + sa * 0.55 * h)
            ring.append(S.bm.verts.new(V((x, top.y + y, z))))
        rings.append(ring)
    for i in range(14): S.ring_faces(rings[i], rings[i + 1], Bk)
    S.cap(rings[0], Bk, True); S.cap(rings[-1], Bk)
    S.finish(ST_TOP)
    wheel('WheelF', F_AX, False).finish(F_AX); wheel('WheelR', R_AX, True).finish(R_AX)
    return bike

if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]
    bpy.ops.wm.read_factory_settings(use_empty=True); build()
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_apply=True)
    print('OUT', os.path.getsize(out))
