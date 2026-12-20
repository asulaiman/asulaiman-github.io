# Cycles beauty renders of the Hogtown Horde street fixtures: blender -b -P render.py -- fixtures.glb street|lantern out.png
import bpy, sys, math
from mathutils import Vector
GLB, SHOT, OUT = sys.argv[sys.argv.index('--') + 1:][:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
src = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}

def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def glow(name, col, k):
    m = bpy.data.materials.get(name)
    if not m: return
    b = bsdf(m); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = k
glow('LampLens', (1.0, 0.93, 0.82), 40); glow('SigRed', (1.0, 0.12, 0.05), 14); glow('PedFace', (1, 1, 1), 0)
glow('Paper', (1.0, 0.2, 0.08), 0.35)

def matl(name, col, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = bsdf(m)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
def plane(name, size, loc, m):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = (*size, 1); o.data.materials.append(m); return o
def light(kind, loc, energy, col, rot=(0, 0, 0), size=0.1, spot=None):
    d = bpy.data.lights.new(kind + 'L', kind); d.energy = energy; d.color = col
    if kind in ('POINT', 'SPOT', 'AREA'): d.shadow_soft_size = size
    if spot: d.spot_size = spot; d.spot_blend = 0.6
    o = bpy.data.objects.new(kind, d); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); return o
def cam(loc, at, lens):
    d = bpy.data.cameras.new('C'); d.lens = lens; o = bpy.data.objects.new('C', d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o

w = sc.world = bpy.data.worlds.new('night'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.018, 0.03, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0

if SHOT == 'street':
    src['Lantern'].hide_render = True
    sl = src['StreetLight']; sl.location = (-7.6, 2.2, 0); sl.rotation_euler = (0, 0, math.pi)  # arm reaches out over the road
    plane('Road', (40, 60), (0, 10, 0), matl('Asphalt', (0.035, 0.037, 0.042), 0.32))
    for s in (-1, 1): plane('Walk', (6, 60), (s * 9, 10, 0.15), matl('Concrete', (0.12, 0.12, 0.125), 0.6))
    for s_ in (-1, 1): plane('Facade', (40, 30), (s_ * 12, 10, 15), matl('Facade', (0.05, 0.045, 0.045), 0.9)).rotation_euler = (math.pi / 2, 0, math.pi / 2)
    light('SPOT', (-6.1, 2.2, 6.3), 2600, (1.0, 0.9, 0.78), spot=math.radians(115), size=0.25)
    light('POINT', (-2.4, -0.9, 6.3), 5, (1.0, 0.12, 0.05), size=0.1); light('POINT', (5.6, -0.95, 3.3), 3, (1.0, 0.12, 0.05), size=0.1)
    light('SUN', (0, 0, 20), 0.06, (0.55, 0.65, 1.0), rot=(math.radians(50), 0, math.radians(30)))
    light('AREA', (0, -9, 5), 700, (0.62, 0.7, 0.92), rot=(math.radians(90), 0, 0), size=10)
    cam((-1.2, -6.4, 4.2), (-2.6, 0.4, 5.2), 22); res = (1280, 720)
else:
    src['Signal'].hide_render = src['StreetLight'].hide_render = True
    L = src['Lantern']; L.location = (0, 0, 0)
    for i, (x, z, r) in enumerate([(-0.95, 0.12, 0.4), (0.95, 0.05, -0.3)]):
        c = L.copy(); c.data = L.data; sc.collection.objects.link(c); c.location = (x, 0.5, z); c.rotation_euler = (0, 0, r)
    for x, z in [(0, 0), (-0.95, 0.12), (0.95, 0.05)]:
        light('POINT', (x, 0.5 if x else 0, z - 0.12), 2.5, (1.0, 0.4, 0.18), size=0.12)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=2, location=(x, 0.5 if x else 0, z + 1.55)); bpy.context.object.data.materials.append(matl('Cord', (0.02, 0.02, 0.025), 0.6))
    plane('Wall', (8, 6), (0, 2.6, 0), matl('Brick', (0.06, 0.03, 0.025), 0.85)).rotation_euler = (math.pi / 2, 0, 0)
    light('AREA', (1.5, -3, 1.5), 40, (0.5, 0.6, 0.9), rot=(math.radians(70), 0, math.radians(25)), size=3)
    cam((0.3, -3.6, -0.35), (0, 0.3, -0.05), 50); res = (1280, 720)

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 64
sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('RENDERED', OUT)
