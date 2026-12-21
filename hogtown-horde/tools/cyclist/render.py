# Cycles stills of the cyclist: blender -b -P render.py -- out.png side|three|front|top samples [frame] a.glb [b.glb ...]
# Imports the glbs (bike, rider), plays the rider's first action at the given frame, lights it like a street at night.
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, VIEW, SAMPLES = a[0], a[1], int(a[2]); rest = a[3:]
FRAME = int(rest[0]) if rest and rest[0].lstrip('-').isdigit() else 0; GLBS = rest[1:] if rest and rest[0].lstrip('-').isdigit() else rest
ACT = None
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for g in GLBS: bpy.ops.import_scene.gltf(filepath=g)
for o in sc.objects:
    if o.type == 'ARMATURE' and o.animation_data:
        ad = o.animation_data; want = __import__('os').environ.get('CLIP', 'Ride')
        tr = next((t for t in ad.nla_tracks if t.name == want), None)
        if tr and tr.strips: ad.action = tr.strips[0].action
        for t in ad.nla_tracks: t.mute = True
sc.frame_set(FRAME)
import os, math
rig = next((o for o in sc.objects if o.type == 'ARMATURE' and 'seat' in o.keys()), None); clip = os.environ.get('CLIP', 'Ride')
bk = sc.objects.get('Bike'); U = Vector(bk['u']) if bk and 'u' in bk.keys() else Vector((0, -math.cos(math.radians(73)), math.sin(math.radians(73))))
if rig and 'Seat' in sc.objects: sc.objects['Seat'].location += (rig['seat'] - (bk['seat0'] if bk and 'seat0' in bk.keys() else 0.16)) * U   # bike.py's was built at 0.16
ph = 2 * math.pi * FRAME / 24 if clip == 'Ride' else (rig['stopPhase'] if rig else 0)
for o in sc.objects:
    if o.name == 'Crank': o.rotation_mode = 'XYZ'; o.rotation_euler.x = -ph
    if o.name.startswith('Pedal'): o.rotation_mode = 'XYZ'; o.rotation_euler.x = ph
if clip == 'Stop' and rig:
    piv = bpy.data.objects.new('lean', None); sc.collection.objects.link(piv)
    for o in list(sc.objects):
        if o.parent is None and o is not piv and o.type in ('MESH', 'ARMATURE', 'EMPTY'): o.parent = piv
    piv.rotation_euler.y = -rig['stopLean']
if clip == 'Fall' and rig:                                                                  # the bike tips onto its left side as the game does it
    piv = bpy.data.objects.new('tip', None); sc.collection.objects.link(piv)
    for o in list(sc.objects):
        if o.parent is None and o is not piv and o.type in ('MESH', 'EMPTY') and not (o.name.startswith('Rider') or o.parent == rig): o.parent = piv
    piv.rotation_euler.y = -math.radians(82) * min(1.0, FRAME / 24 / rig.get('fallTip', 0.45)) ** 2
    if os.environ.get('WIDE'): P_WIDE = True
w = sc.world = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.06, 0.07, 1)
def light(kind, loc, energy, col, size=1.0):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = col
    if kind == 'AREA': d.size = size
    o = bpy.data.objects.new(kind, d); o.location = loc; sc.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 0.9)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
light('AREA', (2.5, -1.5, 3.2), 900, (1.0, 0.92, 0.8), 2.5); light('AREA', (-2.5, 1.5, 2.0), 300, (0.6, 0.75, 1.0), 2.5); light('AREA', (0, 3, 1.2), 150, (1, 1, 1), 2)
bpy.ops.mesh.primitive_plane_add(size=20); fl = sc.objects[-1] if False else bpy.context.active_object
m = bpy.data.materials.new('floor'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.09, 0.09, 0.1, 1); b.inputs['Roughness'].default_value = 0.7; fl.data.materials.append(m)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
P = {'side': ((4.2, 0, 1.0), (0, 0, 0.95)), 'three': ((3.0, 2.8, 1.7), (0, 0, 0.9)), 'front': ((0.3, 4.4, 1.1), (0, 0, 0.9)), 'top': ((1.4, -1.2, 2.6), (0, 0, 0.5)),
     'left': ((-3.6, 0, 0.85), (0, 0, 0.8)), 'back': ((-1.6, -3.4, 1.3), (0, 0, 0.75)), 'close': ((1.3, 0.9, 1.0), (0, 0.1, 0.55)), 'wide': ((3.4, 4.6, 2.4), (-0.4, 0.7, 0.4)), 'wfront': ((-0.3, 5.6, 1.6), (-0.4, 0.7, 0.45))}
loc, tgt = P[VIEW]; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False; sc.cycles.device = 'CPU'; sc.render.resolution_x = 1280; sc.render.resolution_y = 800
sc.view_settings.view_transform = 'Filmic' if 'Filmic' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'AgX'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('OUT', OUT)
