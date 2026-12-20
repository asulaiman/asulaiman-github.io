# Cycles stills of the CN Tower at night: blender -b -P render.py -- cntower.glb full|pod|top out.png [samples]
# The shaft and pods are washed with coloured light from below, as the tower's LED system does; pod glass glows warm.
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; GLB, SHOT, OUT = a[0], a[1], a[2]; SAMPLES = int(a[3]) if len(a) > 3 else 64
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB); sc = bpy.context.scene
def G(x, y, z): return Vector((x, -z, y))
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
LED = (0.55, 0.2, 1.0)                                                                             # a violet wash, one of the tower's LED shows
def nodes(m): return m.node_tree.nodes, m.node_tree.links
def math_node(nt, op, a=None, b=None, v=None):
    n = nt.new('ShaderNodeMath'); n.operation = op
    if v is not None: n.inputs[1].default_value = v
    return n
# the game's LED wash, as emission: brighter with height, the concave flanks between the legs in shadow (shaft's Edge colour)
for name, k0, k1, use_edge in (('Concrete', 0.05, 0.5, True), ('White', 0.25, 0.6, False), ('Steel', 0.05, 0.25, False)):
    m = bpy.data.materials.get(name)
    if not m: continue
    nt, ln = nodes(m); b = bsdf(m); geo = nt.new('ShaderNodeNewGeometry'); sep = nt.new('ShaderNodeSeparateXYZ'); ln.new(geo.outputs['Position'], sep.inputs[0])
    h = math_node(nt, 'DIVIDE', v=260.0); ln.new(sep.outputs['Z'], h.inputs[0]); hc = math_node(nt, 'MINIMUM', v=1.0); ln.new(h.outputs[0], hc.inputs[0])
    st = nt.new('ShaderNodeMapRange'); st.inputs['To Min'].default_value = k0; st.inputs['To Max'].default_value = k1; ln.new(hc.outputs[0], st.inputs['Value'])
    out = st.outputs['Result']
    if use_edge:
        vc = nt.new('ShaderNodeVertexColor'); ed = nt.new('ShaderNodeSeparateColor'); ln.new(vc.outputs['Color'], ed.inputs[0])
        ao = nt.new('ShaderNodeMapRange'); ao.inputs['To Min'].default_value = 0.42; ao.inputs['To Max'].default_value = 1.6; ao.inputs['From Max'].default_value = 0.6; ln.new(ed.outputs[0], ao.inputs['Value'])
        mul = math_node(nt, 'MULTIPLY'); ln.new(out, mul.inputs[0]); ln.new(ao.outputs['Result'], mul.inputs[1]); out = mul.outputs[0]
    b.inputs['Emission Color'].default_value = (*LED, 1); ln.new(out, b.inputs['Emission Strength'])
# pod glass: 1.5 m bays (UV u x 132), mullions and transoms dark, about two in three bays lit warm
m = bpy.data.materials.get('Glass')
if m:
    nt, ln = nodes(m); b = bsdf(m); tc = nt.new('ShaderNodeTexCoord'); sep = nt.new('ShaderNodeSeparateXYZ'); ln.new(tc.outputs['UV'], sep.inputs[0])
    x = math_node(nt, 'MULTIPLY', v=132.0); ln.new(sep.outputs['X'], x.inputs[0])
    fx = math_node(nt, 'FRACT'); ln.new(x.outputs[0], fx.inputs[0]); mull = math_node(nt, 'GREATER_THAN', v=0.14); ln.new(fx.outputs[0], mull.inputs[0])
    fy = math_node(nt, 'FRACT'); ln.new(sep.outputs['Y'], fy.inputs[0]); t1 = math_node(nt, 'GREATER_THAN', v=0.07); ln.new(fy.outputs[0], t1.inputs[0])
    t2 = math_node(nt, 'LESS_THAN', v=0.93); ln.new(fy.outputs[0], t2.inputs[0])
    cell = math_node(nt, 'FLOOR'); ln.new(x.outputs[0], cell.inputs[0]); cy = math_node(nt, 'FLOOR'); ln.new(sep.outputs['Y'], cy.inputs[0])
    cy17 = math_node(nt, 'MULTIPLY', v=17.0); ln.new(cy.outputs[0], cy17.inputs[0]); cid = math_node(nt, 'ADD'); ln.new(cell.outputs[0], cid.inputs[0]); ln.new(cy17.outputs[0], cid.inputs[1])
    wn = nt.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'; ln.new(cid.outputs[0], wn.inputs['W'])
    lit = nt.new('ShaderNodeMapRange'); lit.inputs['From Min'].default_value = 0.3; lit.inputs['From Max'].default_value = 0.31; lit.inputs['To Min'].default_value = 0.15; lit.inputs['To Max'].default_value = 1.0; ln.new(wn.outputs['Value'], lit.inputs['Value'])
    k = math_node(nt, 'MULTIPLY'); ln.new(mull.outputs[0], k.inputs[0]); ln.new(t1.outputs[0], k.inputs[1]); k2 = math_node(nt, 'MULTIPLY'); ln.new(k.outputs[0], k2.inputs[0]); ln.new(t2.outputs[0], k2.inputs[1])
    k3 = math_node(nt, 'MULTIPLY'); ln.new(k2.outputs[0], k3.inputs[0]); ln.new(lit.outputs['Result'], k3.inputs[1]); k4 = math_node(nt, 'MULTIPLY', v=1.6); ln.new(k3.outputs[0], k4.inputs[0])
    b.inputs['Emission Color'].default_value = (1.0, 0.72, 0.45, 1); ln.new(k4.outputs[0], b.inputs['Emission Strength'])
m = bpy.data.materials.get('RedLight')
if m: b = bsdf(m); b.inputs['Emission Color'].default_value = (1, 0.1, 0.05, 1); b.inputs['Emission Strength'].default_value = 60
w = sc.world = bpy.data.worlds.new('night'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.03, 0.032, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
def light(kind, loc, energy, col, at=None, size=1.0, spot=None):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = col
    if kind != 'SUN': d.shadow_soft_size = size
    if spot: d.spot_size = spot; d.spot_blend = 0.8
    o = bpy.data.objects.new(kind, d); o.location = loc; sc.collection.objects.link(o)
    if at: o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
for k in range(3):                                                                                  # uplights in each valley at the foot
    a2 = math.pi / 2 + math.pi / 3 + k * 2 * math.pi / 3
    light('SPOT', G(math.cos(a2) * 24, 1, math.sin(a2) * 24), 2.5e6, LED, G(0, 300, 0), 2, math.radians(14))
for k in range(6):                                                                                  # pod underside and SkyPod floods
    a2 = k * math.pi / 3; light('SPOT', G(math.cos(a2) * 30, 300, math.sin(a2) * 30), 4e5, LED, G(0, 345, 0), 2, math.radians(40))
    light('SPOT', G(math.cos(a2) * 12, 425, math.sin(a2) * 12), 6e4, LED, G(0, 446, 0), 1, math.radians(50))
light('POINT', G(0, 470, 30), 2e5, (0.7, 0.5, 1.0), None, 3)
light('SUN', (0, 0, 10), 0.05, (0.5, 0.7, 0.8)).rotation_euler = (math.radians(70), 0, math.radians(30))
bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, 0)); g = bpy.context.object; m = bpy.data.materials.new('ground'); m.use_nodes = True
bsdf(m).inputs['Base Color'].default_value = (0.01, 0.01, 0.012, 1); g.data.materials.append(m)
d = bpy.data.cameras.new('C'); cam = bpy.data.objects.new('C', d); sc.collection.objects.link(cam); sc.camera = cam
if SHOT == 'full': d.lens = 50; loc, at, res = G(260, 120, 820), G(0, 285, 0), (720, 1280)
elif SHOT == 'pod': d.lens = 50; loc, at, res = G(70, 330, 140), G(0, 342, 0), (1280, 720)
else: d.lens = 50; loc, at, res = G(60, 440, 120), G(0, 478, 0), (720, 1280)
cam.location = loc; cam.rotation_euler = (at - loc).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
try: sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = 'Filmic'; sc.view_settings.look = 'Medium High Contrast'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('OUT', OUT)
