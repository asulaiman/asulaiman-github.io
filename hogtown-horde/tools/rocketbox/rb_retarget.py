# Retarget Mesh2Motion (Quaternius, CC0, UE-mannequin names, T-pose) clips onto a Rocketbox Biped avatar (A-pose)
import bpy, sys, os, mathutils
argv = sys.argv[sys.argv.index('--') + 1:]; fbx, tex, out = argv[0], argv[1], argv[2]; CL = [a.split('=') for a in argv[3:]]  # Name=file.glb|file.fbx[:loop][:arms]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx, ignore_leaf_bones=False)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mesh = next(o for o in bpy.data.objects if o.type == 'MESH')
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
arm.name = 'Runner'
TORSO = [('Bip01 Pelvis', 'pelvis'), ('Bip01 Spine', 'spine_01'), ('Bip01 Spine1', 'spine_02'), ('Bip01 Spine2', 'spine_03'), ('Bip01 Neck', 'neck_01'), ('Bip01 Head', 'head')]
LIMB = []  # (target, target child, source, source child) in parent-to-child order
for s, t in (('l', 'L'), ('r', 'R')):
    LIMB += [(f'Bip01 {t} Clavicle', f'Bip01 {t} UpperArm', f'clavicle_{s}', f'upperarm_{s}'), (f'Bip01 {t} UpperArm', f'Bip01 {t} Forearm', f'upperarm_{s}', f'lowerarm_{s}'),
             (f'Bip01 {t} Forearm', f'Bip01 {t} Hand', f'lowerarm_{s}', f'hand_{s}'), (f'Bip01 {t} Hand', f'Bip01 {t} Finger2', f'hand_{s}', f'middle_01_{s}'),
             (f'Bip01 {t} Thigh', f'Bip01 {t} Calf', f'thigh_{s}', f'calf_{s}'), (f'Bip01 {t} Calf', f'Bip01 {t} Foot', f'calf_{s}', f'foot_{s}'), (f'Bip01 {t} Foot', f'Bip01 {t} Toe0', f'foot_{s}', f'ball_{s}')]
LIMB = [l for l in LIMB if l[0] in arm.pose.bones and l[1] in arm.pose.bones]
def Wm(ob, b): return ob.matrix_world @ ob.pose.bones[b].matrix
def reset(ob):
    for pb in ob.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
keep = []
for name, spec in CL:
    path, loop, arms = (spec.split(':') + ['', '0'])[:3]; arms = float(arms or 0)
    before = set(bpy.data.objects)
    if path.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=False)
    else: bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    src = next(o for o in new if o.type == 'ARMATURE' and o.animation_data and o.animation_data.action and len(o.animation_data.action.fcurves) > 100)
    act = src.animation_data.action; fr = tuple(act.frame_range)
    for pb in arm.pose.bones:
        for k in list(pb.constraints): pb.constraints.remove(k)
    if path.endswith('.fbx'):  # Rocketbox clip: same Biped, so copy world rotations directly
        reset(arm)
        for pb in arm.pose.bones:
            if pb.name in src.pose.bones:
                c = pb.constraints.new('COPY_ROTATION'); c.target = src; c.subtarget = pb.name
                if pb.name in ('Bip01', 'Bip01 Pelvis'): c2 = pb.constraints.new('COPY_LOCATION'); c2.target = src; c2.subtarget = pb.name
        if arms > 0:  # reach forward
            bpy.context.scene.frame_set(int(fr[0])); bpy.context.view_layer.update()
            fwd = (Wm(src, 'Bip01 L Toe0').translation - Wm(src, 'Bip01 L Foot').translation); fwd.z = 0; fwd.normalize()
            for side in 'LR':
                sh = Wm(src, f'Bip01 {side} UpperArm').translation; mid = (Wm(src, 'Bip01 L UpperArm').translation + Wm(src, 'Bip01 R UpperArm').translation) / 2
                e = bpy.data.objects.new(f'aim{side}', None); bpy.context.scene.collection.objects.link(e); new.append(e)
                e.parent = src; e.parent_type = 'BONE'; e.parent_bone = 'Bip01 Spine2'
                e.matrix_world = mathutils.Matrix.Translation(sh + (mid - sh) * 0.35 + fwd * 0.75 + mathutils.Vector((0, 0, -0.06)))
                for b, inf in ((f'Bip01 {side} UpperArm', arms), (f'Bip01 {side} Forearm', arms * 0.8)):
                    c = arm.pose.bones[b].constraints.new('DAMPED_TRACK'); c.target = e; c.track_axis = 'TRACK_X'; c.influence = inf
    else:
        src.animation_data.action = None; reset(src); reset(arm)
        bpy.context.view_layer.update()
        k = (arm.matrix_world @ arm.data.bones['Bip01 Pelvis'].head_local).z / (src.matrix_world @ src.data.bones['pelvis'].head_local).z
        src.scale = [v * k for v in src.scale]; bpy.context.view_layer.update()
        for tb, tc, sb, sc in LIMB:  # pose the A-pose avatar into the source's T-pose, joint by joint
            h = Wm(arm, tb).translation; d0 = (Wm(arm, tc).translation - h).normalized(); d1 = (Wm(src, sc).translation - Wm(src, sb).translation).normalized()
            q = d0.rotation_difference(d1); M = mathutils.Matrix.Translation(h) @ q.to_matrix().to_4x4() @ mathutils.Matrix.Translation(-h) @ Wm(arm, tb)
            arm.pose.bones[tb].matrix = arm.matrix_world.inverted() @ M; bpy.context.view_layer.update()
        for tb, sb in TORSO + [(l[0], l[2]) for l in LIMB]:  # helpers ride on the source bones holding the matched target orientation
            e = bpy.data.objects.new('h_' + tb, None); bpy.context.scene.collection.objects.link(e); new.append(e)
            e.parent = src; e.parent_type = 'BONE'; e.parent_bone = sb; e.matrix_world = Wm(arm, tb).copy()
            c = arm.pose.bones[tb].constraints.new('COPY_TRANSFORMS' if tb == 'Bip01 Pelvis' else 'COPY_ROTATION'); c.target = e
        reset(arm); src.animation_data.action = act; bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.nla.bake(frame_start=int(fr[0]), frame_end=int(fr[1]), only_selected=True, visual_keying=True, clear_constraints=True, use_current_action=False, bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT'); a = arm.animation_data.action; a.name = name; arm.animation_data.action = None
    if loop:  # in place
        for fc in a.fcurves:
            if '"Bip01 Pelvis"' in fc.data_path and fc.data_path.endswith('location'):
                kp = fc.keyframe_points; v0, v1, f0, f1 = kp[0].co[1], kp[-1].co[1], kp[0].co[0], kp[-1].co[0]
                if abs(v1 - v0) > 0.1 and (f1 - f0) > 0:
                    for kk in kp: d = (v1 - v0) * (kk.co[0] - f0) / (f1 - f0); kk.co[1] -= d; kk.handle_left[1] -= d; kk.handle_right[1] -= d
    a.use_fake_user = True; keep.append(a)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    for x in list(bpy.data.actions):
        if x not in keep: bpy.data.actions.remove(x)
    print('CLIP', name, fr)
ad = arm.animation_data_create()
for a in keep: t = ad.nla_tracks.new(); t.name = a.name; t.strips.new(a.name, int(a.frame_range[0]), a)
ad.action = None
for m in mesh.data.materials:
    part = m.name.split('_')[-1]; nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for n in list(nt.nodes):
        if n.type in ('TEX_IMAGE', 'NORMAL_MAP'): nt.nodes.remove(n)
    f = next((f'{tex}/{part}_z.{x}' for x in ('png', 'jpg') if os.path.exists(f'{tex}/{part}_z.{x}')), None)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    if part == 'opacity': nt.links.new(t.outputs['Alpha'], bsdf.inputs['Alpha']); m.blend_method = 'CLIP'; m.alpha_threshold = 0.5
    if os.path.exists(f'{tex}/{part}_nor.jpg'):
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(f'{tex}/{part}_nor.jpg'); tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.75; bsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.35
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
    export_optimize_animation_size=True, export_def_bones=False, export_image_format='AUTO', export_apply=False)
print('OUT', os.path.getsize(out))
