
## rb_retarget.py (runner + zombie rebuild)

Same import/material path as rb_build.py, but each clip can come from a Rocketbox `.fbx` or a Mesh2Motion `.glb` (decompress meshopt first: `npx @gltf-transform/cli copy in.glb out.glb`).

```
blender -b -P rb_retarget.py -- <avatar.fbx> <texdir> <out.glb> Name=clip[:loop][:arms] ...
# runner
... Male_Adult_17.fbx ptex/Male_Adult_17 runner.glb Run=sprint.glb:loop Air=jump-air.glb Roll=roll.glb Slide=slide.glb:loop Shot=golf-drive.glb Death=death-b.glb Hit=hit-chest.glb
# zombie
... Police_Male_01.fbx ztex/Police_Male_01 rb_police.glb Walk=m_walk_bruised.fbx:loop:0 Run=m_run_injured.fbx:loop Run_Arms=m_run_fast_01.fbx:loop:0.85 HitReact=hit-chest.glb Death=death-b.glb
```
Then `python3 glb2json.py ../../models out.glb`.
