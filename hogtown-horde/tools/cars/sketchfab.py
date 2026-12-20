# Hogtown Horde cars from DanielZhabotinsky's "Low poly model" series on Sketchfab (CC BY 4.0, fictional makes; see img/CREDITS.md).
#   blender -b -P sketchfab.py -- out.glb sedan=kiri10.glb suv=urban10.glb ...
# For each car it:
# - turns the model nose-forward along Blender +Y and puts its origin on the ground at its centre (the game turns it half a turn);
# - joins everything except the wheels and number plates into 'Car_<kind>';
# - keeps one wheel mesh per car, centred on its axle and shared by four 'Wheel_<kind>_<i>' objects (the right pair mirrored), so the
#   game can roll them;
# - swaps the US plates for 2.67:1 quads 'Plate_<kind>_front/rear' that take the game's Ontario plate textures;
# - splits the lamp parts out of the shared lights atlas into their own materials: LampHead, LampBrake, LampBlink, LampBar (police
#   lightbar), LampSign (taxi beacon). The game makes them glow, blink and flash;
# - renames the paint to 'Paint_<kind>' (flat colour, recoloured per car in the game) or 'Livery_<kind>' (textured: police, taxi).
# The series shares one set of textures, so images are de-duplicated across cars and reduced to 256-512 px (JPEG unless they carry alpha).
import bpy, bmesh, sys, os, math, hashlib
from mathutils import Vector as V, Matrix

a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; CARS = [s.split('=', 1) for s in a[1:]]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
LAMPS = (('Headlights_Glass', None), ('Taillights_Glass', None), ('Headlights', 'LampHead'), ('Brakelights', 'LampBrake'), ('linkers', 'LampBlink'),
         ('Lightbar', 'LampBar'), ('Taxi_Beacon', 'LampSign'))
lampmat = {}

def bbox(objs):
    ws = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return V((min(w.x for w in ws), min(w.y for w in ws), min(w.z for w in ws))), V((max(w.x for w in ws), max(w.y for w in ws), max(w.z for w in ws)))

def lamp_material(src, name):
    """One material per lamp role for the whole file (the atlas image is shared), named so the game can find it."""
    if name not in lampmat: m = src.copy(); m.name = name; lampmat[name] = m
    return lampmat[name]

def plate_quad(kind, end, c, facing):
    """2.67:1 quad (the game's plate canvas) centred on the old plate, facing +Y (front) or -Y (rear), 3 mm proud."""
    bm = bmesh.new(); hw, hh = 0.19, 0.071; c = c + V((0, 0.004 * facing, 0))
    vs = [bm.verts.new(c + V((sx * hw, 0, sz * hh))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs if facing < 0 else list(reversed(vs)))
    me = bpy.data.meshes.new(f'Plate_{kind}_{end}'); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.get('Plate') or bpy.data.materials.new('Plate'); me.materials.append(m)
    o = bpy.data.objects.new(f'Plate_{kind}_{end}', me); sc.collection.objects.link(o); return o

for kind, path in CARS:
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:                                                                     # bake the import hierarchy into the meshes
        mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
        uvs = o.data.uv_layers                                                           # every material samples TEXCOORD_0; the rest are lightmap sets
        while len(uvs) > 1: uvs.remove(uvs[-1])
        if len(uvs): uvs[0].name = 'UVMap'
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    R = Matrix.Rotation(math.pi / 2, 4, 'Z')                                             # Sketchfab nose +X -> Blender +Y
    for o in meshes: o.data.transform(R)
    wheels = [o for o in meshes if '_Wheel' in o.name and 'Steering' not in o.name]; plates = [o for o in meshes if 'umberplate' in o.name]
    lo, hi = bbox([o for o in meshes if o not in plates]); wl, wh = bbox(wheels)
    T = Matrix.Translation(V((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -wl.z)))
    for o in meshes: o.data.transform(T)
    # number plates -> game plate quads
    quads = []; meshes = [o for o in meshes if o not in plates]
    for o in plates:
        l, h = bbox([o]); c = (l + h) / 2; o_end = 'front' if c.y > 0 else 'rear'; quads.append(plate_quad(kind, o_end, c, 1 if c.y > 0 else -1))
        bpy.data.objects.remove(o, do_unlink=True)
    # materials: paint or livery, and the lamp roles
    for o in meshes:
        for slot in o.material_slots:
            m = slot.material
            if m is None: continue
            if 'odymat' in m.name:
                tex = m.use_nodes and any(n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links) for n in m.node_tree.nodes)
                m.name = ('Livery_' if tex else 'Paint_') + kind
            for key, role in LAMPS:                                                      # first match wins: lamp glass keeps the atlas
                if key in o.name:
                    if role: slot.material = lamp_material(m, role)
                    break
    # wheels: one shared mesh from the front-left wheel, centred on its axle
    fl = next((w for w in wheels if w.name.split('_Wheel')[1].split('_')[1].startswith('FL')), wheels[0])
    l, h = bbox([fl]); ctr = (l + h) / 2; r = (h.z - l.z) / 2
    wme = fl.data.copy(); wme.transform(Matrix.Translation(-ctr)); wme.name = 'Wheel_' + kind
    axles = []; body = [o for o in meshes if o not in wheels]
    for w in wheels:
        l, h = bbox([w]); axles.append((l + h) / 2); bpy.data.objects.remove(w, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in body: o.select_set(True)
    bpy.context.view_layer.objects.active = body[0]; bpy.ops.object.join(); car = bpy.context.active_object; car.name = car.data.name = 'Car_' + kind
    for i, c in enumerate(sorted(axles, key=lambda c: (-c.y, c.x))):
        wo = bpy.data.objects.new(f'Wheel_{kind}_{i}', wme); sc.collection.objects.link(wo); wo.parent = car; wo.location = c
        if c.x > 0: wo.scale = (-1, 1, 1)                                                 # right side: the left wheel mirrored
    for q in quads: q.parent = car
    lo, hi = bbox([car]); top = [car.matrix_world @ v.co for v in car.data.vertices if v.co.z > hi.z - 0.08 and abs(v.co.x) < 0.3]
    names = {s.material.name for s in car.material_slots if s.material}
    car['wheelR'] = round(r, 3); car['roof'] = [round(hi.z, 3), round(sum(p.y for p in top) / max(1, len(top)), 3)]; car['halfW'] = round(hi.x, 3)
    car['len'] = round(hi.y - lo.y, 3); car['own'] = [n for n in ('LampBar', 'LampSign') if n in names]
    print('CAR', kind, os.path.basename(path), 'tris', sum(len(p.vertices) - 2 for p in car.data.polygons), 'wheel', sum(len(p.vertices) - 2 for p in wme.polygons),
          'size', tuple(round(x, 2) for x in hi - lo), 'r', round(r, 3), 'mats', sorted(names))

# de-duplicate images across cars by content, then shrink them
seen = {}
for im in list(bpy.data.images):
    if not im.packed_file: continue
    h = hashlib.md5(im.packed_file.data).hexdigest()
    if h in seen:
        im.user_remap(seen[h])
        if not im.users: bpy.data.images.remove(im)
    else: seen[h] = im
def uses(im):
    """(material name, socket name) for every node that samples this image."""
    return [(m.name, l.to_socket.name) for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image == im
            for out in n.outputs for l in out.links]
for im in seen.values():
    roles = uses(im)
    if not roles: continue
    big = any(sock == 'Base Color' and mn.startswith(('UCB_Lights_and_Glass', 'Lamp', 'Livery')) for mn, sock in roles)   # lamps, glass and liveries carry the detail
    s = 512 if big else 256; w, h = im.size
    im.scale(min(w, s), max(1, int(h * min(w, s) / w)))                                 # always rescale, so the exporter re-encodes it
    im.file_format = 'PNG' if any(sock == 'Alpha' for _, sock in roles) else 'JPEG'
    print('IMG', im.name, sorted({mn for mn, _ in roles})[:3], (w, h), '->', tuple(im.size), im.file_format)
for m in list(bpy.data.materials):
    if not m.users: bpy.data.materials.remove(m)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=True, export_image_format='AUTO', export_jpeg_quality=82)
print('OUT', os.path.getsize(OUT))
