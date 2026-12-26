# Hogtown Horde zoo animals, from four CC BY 4.0 Sketchfab models (authors and links in img/CREDITS.md).
#   blender -b -P animals.py -- out.glb folder_with_the_glbs
# Each animal is frozen in one animation frame, reduced, given a single base-colour texture, and written as 'Zoo_<kind>' with its origin on
# the ground at its centre and its nose along Blender +Y, scaled to a real animal's height. The white tiger is recoloured to an orange
# Amur tiger with a pale belly; the polar bear is a bleached copy of the grizzly.
import bpy, sys, os, math
import numpy as np
from mathutils import Vector as V, Matrix
OUT, DIR = sys.argv[sys.argv.index('--') + 1:]
# kind: (file, action name part, frame, skipped mesh name parts, height m, nose at +Y already, triangles, texture px)
A = {'giraffe': ('giraffe.glb', None, 1, ('Circle',), 5.0, True, 2400, 512),
     'rhino':   ('rhino.glb', None, 1, (), 1.75, False, 2400, 512),
     'tiger':   ('tiger.glb', None, 1, (), 1.05, False, 3000, 512),
     'grizzly': ('bear.glb', 'Stand_Idle_01', 40, (), 1.35, False, 2800, 512),
     'polar':   ('bear.glb', 'Walk_Object', 8, (), 1.5, False, 2800, 512)}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; done = []
def base_image(m):
    for n in m.node_tree.nodes:
        key = {'BSDF_PRINCIPLED': 'Base Color', 'BSDF_DIFFUSE': 'Color'}.get(n.type)            # metal/rough or specular/gloss source
        if key and n.inputs[key].links:
            st = [n.inputs[key].links[0].from_node]
            while st:
                q = st.pop()
                if q.type == 'TEX_IMAGE': return q.image, 'Alpha' in n.inputs and bool(n.inputs['Alpha'].links)
                st += [l.from_node for i in q.inputs for l in i.links]
    return None, False
for kind, (fn, act, fr, skip, H, fwd, tris, px) in A.items():
    before = set(bpy.data.objects); acts0 = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=os.path.join(DIR, fn)); new = [o for o in bpy.data.objects if o not in before]
    if act:
        ac = [x for x in bpy.data.actions if x not in acts0 and x.name.startswith(act)]; print(kind, 'actions', [x.name for x in ac][:6])
        for o in new:
            if o.type == 'ARMATURE' and o.animation_data and ac:
                o.animation_data.use_nla = False; o.animation_data.action = ac[0]
                if hasattr(o.animation_data, 'action_slot') and ac[0].slots: o.animation_data.action_slot = ac[0].slots[0]
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); parts = []
    for o in new:
        if o.type != 'MESH' or o.name.startswith('Icosphere') or any(s in o.name for s in skip) or not o.data.materials: continue
        e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, depsgraph=dg); me.transform(e.matrix_world)
        if e.matrix_world.determinant() < 0: me.flip_normals()
        p = bpy.data.objects.new('p', me); sc.collection.objects.link(p); parts.append(p)
    n = sum(len(p.data.polygons) for p in parts)
    for p in parts:
        if n > tris and len(p.data.polygons) > 800:
            md = p.modifiers.new('d', 'DECIMATE'); md.ratio = tris / n
            with bpy.context.temp_override(object=p, active_object=p): bpy.ops.object.modifier_apply(modifier='d')
    mats = {}
    for p in parts:
        for i, m in enumerate(p.data.materials):
            if m.name not in mats:
                im, al = base_image(m); al = False; nm = bpy.data.materials.new(f'Zoo_{kind}_{len(mats)}'); nm.use_nodes = True; b = nm.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.85; b.inputs['Metallic'].default_value = 0
                if im:
                    c = im.copy(); c.name = nm.name; z = px if im.size[0] >= 1024 and not mats else px // 2 if im.size[0] >= 1024 else 64; c.scale(z, z); a = np.array(c.pixels[:], dtype=np.float32).reshape(-1, 4)
                    if kind == 'polar':
                        l = a[:, :3].mean(1); l = np.clip(0.62 + (l - l.mean()) * 0.9, 0.05, 0.95); dark = a[:, :3].mean(1) < 0.035
                        a[:, 0] = l; a[:, 1] = l * 0.95; a[:, 2] = l * 0.84; a[dark, :3] = 0.04
                    c.pixels[:] = a.ravel().tolist(); c.pack(); c.file_format = 'PNG' if al else 'JPEG'
                    t = nm.node_tree.nodes.new('ShaderNodeTexImage'); t.image = c; nm.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
                    if al: nm.node_tree.links.new(t.outputs[1], b.inputs['Alpha']); nm.blend_method = 'CLIP'
                else: b.inputs['Base Color'].default_value = (0.02, 0.015, 0.01, 1)
                print('  mat', m.name, '->', nm.name, im and im.name, 'alpha', al); mats[m.name] = nm
            p.data.materials[i] = mats[m.name]
        while len(p.data.uv_layers) > 1: p.data.uv_layers.remove(p.data.uv_layers[-1])
        if p.data.uv_layers: p.data.uv_layers[0].name = 'UVMap'
        while p.data.color_attributes: p.data.color_attributes.remove(p.data.color_attributes[0])
    if len(parts) > 1:
        with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_editable_objects=parts, selected_objects=parts): bpy.ops.object.join()
    w = parts[0]; w.name = 'Zoo_' + kind; w.data.name = w.name
    if not fwd: w.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
    ps = np.array([v.co for v in w.data.vertices]); lo, hi = ps.min(0), ps.max(0); s = H / (hi[2] - lo[2]); c = (lo + hi) / 2
    w.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation(V((-c[0], -c[1], -lo[2]))))
    if kind == 'tiger':   # orange back fading to a white belly, chin and paws, as vertex colour over the white tiger's stripes
        ca = w.data.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
        for v in w.data.vertices:
            k = min(1, max(0, (v.co.z - 0.38) / 0.22)) if v.normal.z > -0.35 else 0.0
            if v.co.z < 0.38: k = 0.55 * min(1, max(0, (v.co.z - 0.06) / 0.1))
            ca.data[v.index].color = (1, 1 - 0.58 * k, 1 - 0.88 * k, 1)
    for p in w.data.polygons: p.use_smooth = True
    print('ZOO', kind, len(w.data.polygons), 'polys, size', [round(float(x) * s, 2) for x in hi - lo]); done.append(w)
    for o in new: bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o not in done: bpy.data.objects.remove(o)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_image_quality=82, export_animations=False)
print('OUT', os.path.getsize(OUT))
