# Cycles stills of a car: blender -b -P render.py -- cars.glb kind front3|rear3|side|front|top out.png [samples] [paint hex]
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; GLB, KIND, VIEW, OUT = a[:4]; SAMPLES = int(a[4]) if len(a) > 4 else 32; PAINT = int(a[5], 16) if len(a) > 5 else 0x8E1B1B
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB); sc = bpy.context.scene
for o in list(sc.objects):
    root = o
    while root.parent: root = root.parent
    if root.name != 'Car_' + KIND: bpy.data.objects.remove(o, do_unlink=True)
def lin(h): return [((h >> s & 255) / 255) ** 2.2 for s in (16, 8, 0)] + [1]
for m in bpy.data.materials:
    if not m.use_nodes: continue
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: continue
    if m.name == 'Paint':
        b.inputs['Base Color'].default_value = lin(PAINT); b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.05
        vc = m.node_tree.nodes.new('ShaderNodeVertexColor'); mix = m.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        mix.inputs[6].default_value = lin(PAINT); m.node_tree.links.new(vc.outputs['Color'], mix.inputs[7]); m.node_tree.links.new(mix.outputs[2], b.inputs['Base Color'])
w = sc.world = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[1].default_value = 1.0
sky = w.node_tree.nodes.new('ShaderNodeTexGradient') if False else None
bg.inputs[0].default_value = (0.08, 0.09, 0.11, 1)
def light(kind, loc, energy, col, size=1.0):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = col
    if kind == 'AREA': d.size = size
    o = bpy.data.objects.new(kind, d); o.location = loc; sc.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 0.6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
light('AREA', (3.5, 3.0, 5.0), 2500, (1.0, 0.9, 0.75), 4); light('AREA', (-4.5, -2.0, 3.0), 900, (0.55, 0.7, 1.0), 4); light('AREA', (0, 0, 7), 600, (1, 1, 1), 6)
bpy.ops.mesh.primitive_plane_add(size=40); fl = bpy.context.active_object
m = bpy.data.materials.new('floor'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.05, 0.05, 0.055, 1); b.inputs['Roughness'].default_value = 0.35; fl.data.materials.append(m)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 45
P = {'front3': ((4.6, 5.4, 2.1), (0, 0.3, 0.55)), 'rear3': ((-4.4, -5.6, 2.2), (0, -0.3, 0.6)), 'side': ((7.5, 0, 1.0), (0, 0, 0.7)), 'front': ((0, 7.5, 1.6), (0, 0, 0.6)),
     'top': ((3.5, 4.0, 5.5), (0, 0, 0.6)), 'game': ((0.6, 9.0, 3.4), (0, 0, 0.6)), 'wheel': ((2.4, 2.6, 0.7), (0.8, 1.4, 0.35))}
loc, tgt = P[VIEW]; cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False; sc.cycles.device = 'CPU'; sc.render.resolution_x = 1280; sc.render.resolution_y = 760
sc.view_settings.view_transform = 'Filmic'; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('OUT', OUT)
