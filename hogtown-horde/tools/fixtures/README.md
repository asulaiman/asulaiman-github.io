# Street fixtures build (street light, traffic signals, lantern)

Fully procedural Blender models, no third-party mesh. One file, three objects the game clones per intersection or lamp:

| Object | Triangles | What it is |
|---|---|---|
| `StreetLight` | ~480 | Toronto LED cobra head: base shroud, tapered octagonal pole, swept arm, lofted housing, a down-facing `LampLens` and a photocell |
| `Signal` | ~3,570 | Mast pole with arm and two yellow 3-lens heads (backplates with reflective borders, visors), plus a corner pole with a third head, a pedestrian head (`PedFace`), a push button and sign clamps |
| `Lantern` | ~660 | Ribbed Chinatown paper lantern with gold caps, a hook and a tassel |

```
python3 make_ped.py ped.png                              # pedestrian faces: hand (left half), walker (right half)
blender -b -P fixtures.py -- fixtures.glb ped.png        # ~4.7k triangles, ~170 KB
python3 ../rocketbox/glb2json.py ../../models fixtures.glb # output dir first, then the .glb files
```

`render.py` makes the Cycles stills in `docs/street-fixtures.jpg` (CPU, no denoiser needed):
`blender -b -P render.py -- fixtures.glb street|lantern out.png 48`

Positions are baked in game units (metres; Blender X = game x, Blender Z = up, Blender -Y = game +z toward the player),
matching the procedural lamp and intersection layouts, so the game only zeroes each object's origin and clones it.

In the game (`models/fixtures.json` loader in `index.html`):
- The procedural lamp and signal parts are hidden, not removed, so `?classic` or a failed load keeps the built-in versions.
- Every `LampLens` becomes the lamp's on/off emissive material (lamps still flicker and die per district).
- `SigRed` lenses share the flashing red signal material; amber and green lenses stay dark (power is out).
- Lanterns replace the red spheres, each hung on a thin cord from the span wire.

Lights read from their emissive parts, the real SpotLights and a tight bloom. There are no halo sprites or
painted light pools.
