# Cycles still of the scaffold bridge at night: blender -b -P render.py -- scaffold.glb out.png [samples]
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; GLB, OUT = a[0], a[1]; SAMPLES = int(a[2]) if len(a) > 2 else 48
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB); sc = bpy.context.scene
def G(x, y, z): return (x, -z, y)                                 # game units -> Blender
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
for name, col, k in (('WorkLight', (1, 0.95, 0.86), 30), ('Amber', (1, 0.55, 0.12), 12)):
    m = bpy.data.materials.get(name)
    if m: b = bsdf(m); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = k
def matl(name, col, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = bsdf(m)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
def plane(size, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = (*size, 1); o.data.materials.append(m); return o
def light(kind, loc, energy, col, at=None, size=0.1, spot=None):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = col
    if kind != 'SUN': d.shadow_soft_size = size
    if spot: d.spot_size = spot; d.spot_blend = 0.5
    o = bpy.data.objects.new(kind, d); o.location = loc; sc.collection.objects.link(o)
    if at: o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
w = sc.world = bpy.data.worlds.new('night'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.014, 0.022, 0.03, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
plane((40, 60), (0, 0, 0), matl('Asphalt', (0.03, 0.032, 0.036), 0.28))                                   # wet road
for s in (-1, 1):
    plane((3.2, 60), (s * 6.4, 0, 0.15), matl('Walk', (0.1, 0.1, 0.105), 0.55))
    plane((60, 20), (s * 8.2, 0, 10), matl('Facade', (0.045, 0.04, 0.038), 0.85), (math.pi / 2, 0, math.pi / 2))
light('SPOT', G(-6.2, 7.0, 4.5), 1600, (1.0, 0.82, 0.6), G(-2.0, 0, 0.5), 0.25, math.radians(80))          # sodium-ish street lamp
light('SPOT', G(6.5, 7.0, -6.0), 900, (0.75, 0.85, 1.0), G(2.5, 0, -1.0), 0.25, math.radians(75))          # LED lamp behind
light('AREA', G(0, 2.85, 0), 120, (1, 0.95, 0.86), G(0, 0, 0), 2.0)                                       # spill from the work lights
light('SUN', (0, 0, 10), 0.08, (0.6, 0.7, 1.0), (3, 6, 0))
d = bpy.data.cameras.new('C'); d.lens = 26; cam = bpy.data.objects.new('C', d); sc.collection.objects.link(cam)
cam.location = G(-6.4, 1.5, 6.6); cam.rotation_euler = (Vector(G(0.4, 2.35, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
try: sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.view_settings.view_transform = 'AgX' if 'AgX' in [v.identifier for v in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
sc.view_settings.exposure = 0.6; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('OUT', OUT)
