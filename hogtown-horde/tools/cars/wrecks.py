# Hogtown Horde wrecked cars, from four CC BY 4.0 Sketchfab packs (authors and links in img/CREDITS.md).
#   blender -b -P wrecks.py -- out.glb dir=folder_with_the_downloaded_glbs
# Expects sedan1.glb (rashad-brahimli, Abandoned Generic Sedan 1), crashed.glb (rashad-brahimli, Crashed Abandoned Car),
# police.glb (kryik1023, Free Burned Police Cars) and burned.glb (kryik1023, Burned-out Cars) in that folder.
# Each wreck becomes one mesh 'Wreck_<kind>' with its origin on the ground at its centre and its nose along Blender +Y (as the cars in
# cars.json, so the game turns both the same way), scaled to a real car's length. The two packs that hold a pair of cars are split
# into one wreck each. The rusty sedan's rear doors are swung shut (the front doors stay ajar and the hood up). Extras: halfW, len, top (metres) for the game's hit box.
# Textures are reduced to 512 px (base colour) and 256 px (normal, metal/rough), JPEG.
import bpy, bmesh, sys, os, math, hashlib
from mathutils import Vector as V, Matrix

a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; DIR = dict(s.split('=', 1) for s in a[1:])['dir']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# kind: (file, mesh objects by name prefix, length in metres, extra half turn after the long axis is put on Y)
WRECKS = {
    'rust':   ('sedan1.glb',  None,                 4.55, False),
    'smash':  ('crashed.glb', None,                 4.45, False),
    'cop':    ('police.glb',  ('Object004',),       5.10, True),
    'flip':   ('police.glb',  ('Object005',),       5.10, False),
    'wagon':  ('burned.glb',  ('default001',),      4.70, False),
    'shell':  ('burned.glb',  ('default002',),      4.60, False),
}
FLIP = set(s for s in os.environ.get('WRECK_FLIP', '').split(',') if s)   # used while checking which end is the nose

def bake(objs):
    """Apply every parent transform into the mesh data and unparent, so the mesh vertices are in world space."""
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix()
        if mw.determinant() < 0: o.data.flip_normals()

def swing_shut(door, pivot, side):
    """Turn a door about the vertical through its hinge to where it is thinnest across the car, with its free end toward the back
    (+Y in the source sedan, whose nose is at -Y)."""
    vs = [v.co.copy() for v in door.data.vertices]; best = None
    for i in range(-200, 201):
        t = math.radians(i * 0.5); c, s = math.cos(t), math.sin(t)
        xs = [pivot.x + (v.x - pivot.x) * c - (v.y - pivot.y) * s for v in vs]; ys = [pivot.y + (v.x - pivot.x) * s + (v.y - pivot.y) * c for v in vs]
        if sum(ys) / len(ys) < pivot.y: continue
        w = max(xs) - min(xs)
        if best is None or w < best[0]: best = (w, t)
    R = Matrix.Translation(pivot) @ Matrix.Rotation(best[1], 4, 'Z') @ Matrix.Translation(-pivot); door.data.transform(R)
    print('  door', door.name, 'turned', round(math.degrees(best[1]), 1), 'width', round(best[0], 2))

def long_axis_yaw(o):
    """Angle that turns the mesh's main horizontal axis (2D PCA of its vertices) onto +Y."""
    ps = [v.co for v in o.data.vertices]; n = len(ps); mx = sum(p.x for p in ps) / n; my = sum(p.y for p in ps) / n
    sxx = sum((p.x - mx) ** 2 for p in ps); syy = sum((p.y - my) ** 2 for p in ps); sxy = sum((p.x - mx) * (p.y - my) for p in ps)
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)                                            # direction of the main axis from +X
    return math.pi / 2 - ang

files = {}
for kind, (fn, pick, L, turn) in WRECKS.items():
    path = os.path.join(DIR, fn)
    if fn not in files:
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in before]
        files[fn] = new
        if fn == 'sedan1.glb':                                                            # rear doors shut; hinge empties carry the pivots
            piv = {o.children[0].name: o.matrix_world.translation.copy() for o in new if o.type == 'EMPTY' and o.name.startswith('ARXA') and o.children}
            bake([o for o in new if o.type == 'MESH'])
            for o in new:
                if o.name in piv: swing_shut(o, piv[o.name], 1)
        else: bake([o for o in new if o.type == 'MESH'])
    ms = [o for o in files[fn] if o.type == 'MESH' and (pick is None or o.name.startswith(pick))]
    for o in ms: o.select_set(False)
    if len(ms) > 1:
        with bpy.context.temp_override(active_object=ms[0], selected_editable_objects=ms, selected_objects=ms): bpy.ops.object.join()
    w = ms[0]; w.name = 'Wreck_' + kind; w.data.name = w.name
    while len(w.data.uv_layers) > 1: w.data.uv_layers.remove(w.data.uv_layers[-1])
    if w.data.uv_layers: w.data.uv_layers[0].name = 'UVMap'
    yaw = long_axis_yaw(w) + (math.pi if (turn ^ (kind in FLIP)) else 0)
    w.data.transform(Matrix.Rotation(yaw, 4, 'Z'))
    ps = [v.co for v in w.data.vertices]; lo = V([min(p[i] for p in ps) for i in range(3)]); hi = V([max(p[i] for p in ps) for i in range(3)])
    s = L / (hi.y - lo.y); c = (lo + hi) / 2
    w.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation(V((-c.x, -c.y, -lo.z))))
    ps = [v.co for v in w.data.vertices]; lo = V([min(p[i] for p in ps) for i in range(3)]); hi = V([max(p[i] for p in ps) for i in range(3)])
    w['halfW'] = round(max(-lo.x, hi.x), 3); w['len'] = round(hi.y - lo.y, 3); w['top'] = round(hi.z, 3)
    for i, m in enumerate(w.data.materials):
        if m and not m.name.startswith('Wreck_'): m.name = 'Wreck_' + kind + ('' if i == 0 else str(i))
    print('WRECK', kind, 'tris', sum(len(p.vertices) - 2 for p in w.data.polygons), 'size', tuple(round(x, 2) for x in hi - lo), 'scale', round(s, 4), 'yaw', round(math.degrees(yaw), 1))

keep = {o for o in bpy.data.objects if o.name.startswith('Wreck_')}
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o)
for o in keep: o.location = (0, 0, 0)
for m in list(bpy.data.meshes):
    if not m.users: bpy.data.meshes.remove(m)
for m in list(bpy.data.materials):
    if not m.users: bpy.data.materials.remove(m)

seen = {}
for im in list(bpy.data.images):
    if not im.packed_file: continue
    h = hashlib.md5(im.packed_file.data).hexdigest()
    if h in seen:
        im.user_remap(seen[h])
        if not im.users: bpy.data.images.remove(im)
    else: seen[h] = im
def uses(im):
    return [(m.name, l.to_socket.name) for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image == im
            for out in n.outputs for l in out.links]
for im in seen.values():
    roles = uses(im)
    if not roles: continue
    S = int(os.environ.get('WRECK_BASE', 512)) if any(sock == 'Base Color' for _, sock in roles) else int(os.environ.get('WRECK_DETAIL', 256)); w, h = im.size
    im.scale(min(w, S), max(1, int(h * min(w, S) / w)))
    im.file_format = 'PNG' if any(sock == 'Alpha' for _, sock in roles) else 'JPEG'
    print('IMG', im.name, sorted({mn for mn, _ in roles}), (w, h), '->', tuple(im.size), im.file_format)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=True, export_image_format='JPEG', export_jpeg_quality=80)              # the sources are PNG; AUTO would keep them PNG
print('OUT', os.path.getsize(OUT))
