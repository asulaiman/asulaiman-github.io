# Rocketbox avatar -> zombie GLB: retarget Rocketbox clips in world space, optional arms-forward lunge, graded textures
import bpy, sys, os, mathutils
argv = sys.argv[sys.argv.index('--') + 1:]; fbx, tex, sex, armsWalk, out = argv[0], argv[1], argv[2], float(argv[3]), argv[4]
A = os.environ.get('RB_ANIM', 'anim') + '/'  # folder of Rocketbox clip FBXs, e.g. m_walk_bruised.fbx
CLIPS = [('Walk', sex + '_walk_' + ('bruised' if sex == 'm' else 'injured'), armsWalk), ('Run', sex + '_run_injured', 0), ('Run_Arms', sex + '_run_fast_01', 0.85)]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx, ignore_leaf_bones=False)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mesh = next(o for o in bpy.data.objects if o.type == 'MESH')
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
print('XF', tuple(arm.scale), tuple(arm.rotation_euler), tuple(mesh.scale), mesh.parent.name if mesh.parent else None)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)  # metres in the file: three r128 sizes skinned meshes from raw geometry
print('XF2', tuple(arm.scale), tuple(mesh.scale), [round(v, 3) for v in mesh.dimensions])
arm.name = 'Zombie'; keep = []
W = lambda ob, b: ob.matrix_world @ ob.pose.bones[b].matrix
for name, clip, arms in CLIPS:
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=A + clip + '.fbx', ignore_leaf_bones=False)
    new = [o for o in bpy.data.objects if o not in before]
    src = next(o for o in new if o.type == 'ARMATURE' and o.animation_data and o.animation_data.action and len(o.animation_data.action.fcurves) > 100)
    fr = src.animation_data.action.frame_range
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        for k in list(pb.constraints): pb.constraints.remove(k)
        if pb.name in src.pose.bones:
            k = pb.constraints.new('COPY_ROTATION'); k.target = src; k.subtarget = pb.name
            if pb.name in ('Bip01', 'Bip01 Pelvis'): k2 = pb.constraints.new('COPY_LOCATION'); k2.target = src; k2.subtarget = pb.name
    if arms > 0:  # reach forward: track both arms toward points in front of the chest that ride along with it
        bpy.context.scene.frame_set(int(fr[0])); bpy.context.view_layer.update()
        fwd = (W(src, 'Bip01 L Toe0').translation - W(src, 'Bip01 L Foot').translation); fwd.z = 0; fwd.normalize()
        for side in 'LR':
            sh = W(src, f'Bip01 {side} UpperArm').translation; mid = (W(src, 'Bip01 L UpperArm').translation + W(src, 'Bip01 R UpperArm').translation) / 2
            e = bpy.data.objects.new(f'aim{side}', None); bpy.context.scene.collection.objects.link(e); new.append(e)
            e.parent = src; e.parent_type = 'BONE'; e.parent_bone = 'Bip01 Spine2'
            e.matrix_world = mathutils.Matrix.Translation(sh + (mid - sh) * 0.35 + fwd * 0.75 + mathutils.Vector((0, 0, -0.06)))
            for b, inf in ((f'Bip01 {side} UpperArm', arms), (f'Bip01 {side} Forearm', arms * 0.8)):
                k = arm.pose.bones[b].constraints.new('DAMPED_TRACK'); k.target = e; k.track_axis = 'TRACK_X'; k.influence = inf
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.nla.bake(frame_start=int(fr[0]), frame_end=int(fr[1]), only_selected=True, visual_keying=True, clear_constraints=True, use_current_action=False, bake_types={'POSE'})
    bpy.ops.object.mode_set(mode='OBJECT')
    act = arm.animation_data.action; act.name = name; arm.animation_data.action = None
    for fc in act.fcurves:  # in place: remove net travel (linear trend) from root/pelvis channels, keep the bob
        if ('"Bip01"' in fc.data_path or '"Bip01 Pelvis"' in fc.data_path) and fc.data_path.endswith('location'):
            kp = fc.keyframe_points; v0, v1, f0, f1 = kp[0].co[1], kp[-1].co[1], kp[0].co[0], kp[-1].co[0]
            if abs(v1 - v0) > 0.1:
                for k in kp:
                    d = (v1 - v0) * (k.co[0] - f0) / (f1 - f0); k.co[1] -= d; k.handle_left[1] -= d; k.handle_right[1] -= d
    act.use_fake_user = True; keep.append(act)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions):
    if a not in keep: bpy.data.actions.remove(a)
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
    bsdf.inputs['Roughness'].default_value = 0.82; bsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.3
print('TRIS', sum(len(p.vertices) - 2 for p in mesh.data.polygons), 'ACTS', [(a.name, a.frame_range[:]) for a in keep])
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
    export_optimize_animation_size=True, export_def_bones=False, export_image_format='AUTO', export_apply=False)
print('OUT', os.path.getsize(out))
