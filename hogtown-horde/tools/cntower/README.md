# CN Tower (skyline landmark)

Fully procedural Blender model built from the tower's published heights, no third-party mesh or texture. Three objects, about
27,500 triangles in total, that replace the game's hand-built tower in the far skyline.

| Object | Triangles | What it is |
|---|---|---|
| `CN_Shaft` | 12,900 | Y-section shaft: three rounded legs that taper and pull in towards a hexagonal core, lofted in 65 rings to 336 m, then the rounded-hex core on to the SkyPod at 441 m. A dark glass-elevator strip runs up one valley between two legs |
| `CN_Pods` | 11,800 | Main pod: underside cone, white radome ring, LookOut and 360 Restaurant glass decks, the EdgeWalk ledge with its overhead trolley rail on 40 posts, and the roof. Higher up, the SkyPod with its own glass band |
| `CN_Antenna` | 2,750 | Stepped antenna mast to 553.3 m: white flanges, the broadcast panel skirt, maintenance platforms and five red aircraft lights |

```
blender -b -P cntower.py -- cntower.glb                         # prints triangles per object
python3 ../rocketbox/glb2json.py ../../models cntower.glb       # output dir first, then the .glb files
blender -b -P render.py -- cntower.glb full|pod|top still.png 64   # Cycles night stills for docs/cn-tower.jpg
```

Coordinates are game units (metres, y up, z toward the viewer) with the origin at the foot of the tower; `G()` converts to Blender.
Heights are taken from published figures. The leg footprint and the pod profile between those heights are estimates made from photos.

Data the game reads from the model:
- `CN_Shaft` has a vertex colour (`Edge`, red channel): 1 on the nose of each leg, 0 on the flanks. The game turns it into the bright
  LED edge on each leg and the darker flutes between the legs.
- The `CN_Shaft` node stores the elevator path as glTF extras: `lift` = `[[y, r], ...]` and `liftA` = the valley angle. The game's two lift
  lights ride that path, so they stay on the glass strip as the legs pull in.
- The pod glass has its U coordinate laid out as arc length / 1.5 m / 132 and V as deck level + height within the band. The game draws
  mullions, transoms and lit or unlit bays from it in the shader, so no texture is needed.

In the game (`models/cntower.json` loader in `index.html`):
- Every material is a custom shader on the shared tower uniforms. The LED colour cycles through the tower's light show, and the
  material fades into the skyline haze the same way the old tower did. `Concrete` with the edge colour gets the shaft shader (LED wash
  rising with height, leg noses lit, faces turned away from the viewer dark). `White`, `Steel` and `LiftGlass` are flat-lit variants.
  `Glass` draws the window bays. `RedLight` blooms.
- `?classic`, or a failed load, keeps the built-in procedural tower.
