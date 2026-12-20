# Cars (sedan, crossover, EV, compact)

Modelled from scratch in Blender with no third-party mesh or texture. Each body is lofted from four curves taken from `SPECS`:
side-view roof and underside, plan-view width, and beltline. It uses 66 sine-spaced sections. Each section has tumblehome above the
beltline and is refined with Catmull-Rom.

The ends are closed with bulged concentric caps. Wheel arches are cut with exact booleans, and the arch tunnels and underside become
black trim.

Everything else is a patch projected onto the body by BVH ray casts, so it follows the curvature:
- side glass with a black surround clipped by the A and C pillars, the B-pillar, the windshield, the rear glass and the EV glass roof;
- headlight lenses with a DRL strip and projector lenses, indicators, a grille with chrome slats, the lower intake;
- tail lamps and the light bar;
- door seams, handles, sills or SUV cladding.

| Object | Triangles | Notes |
|---|---|---|
| `Car_sedan` | 14,900 | 4.75 m, 0.33 m wheels, full-width light bar |
| `Car_suv` | 15,400 | 4.65 m crossover with cladding and roof rails; also the police car |
| `Car_ev` | 15,000 | 4.72 m, glass roof, no grille, flush handles |
| `Car_compact` | 14,700 | 3.65 m hatch |
| `Wheel_<kind>_0..3` | 1,072 (shared) | One mesh per kind: tyre, five split-spoke alloy, disc, caliper and lug nuts. The left pair are mirrored with scale x = -1 |

```
blender -b -P cars.py -- cars.glb [kind ...]                                     # prints triangles per car
gltfpack -i cars.glb -o cars_q.glb -kn -km -ke -vp 14 -vn 8 -vc 8                # gltfpack 0.21 (npm), KHR_mesh_quantization, 1.73 -> 1.06 MB
python3 ../rocketbox/glb2json.py ../../models cars_q.glb                         # then rename cars_q.json to cars.json
blender -b -P render.py -- cars.glb sedan front3|rear3|side|front|wheel still.png 32 8E1B1B   # Cycles stills, paint colour last
```

Blender coordinates: X right, Y forward (the nose), Z up, with the origin on the ground at the centre of the car.

Data the game reads from the model:
- **`Paint` vertex colour (`AO`):** baked ambient occlusion: darker low down, round the arches and under the beltline. The game
  multiplies it into the car's paint.
- **Extras on each `Car_<kind>` node:**
  - `wheelR`: the wheel radius, used for rolling;
  - `roof`: `[height, y]` of the roof's middle, where the taxi sign and police light bar go;
  - `halfW`: the widest half width, where the police decals go.
- **`Plate_<kind>_front/rear`:** quads sized 2.67:1 for the game's Ontario plate textures. The game builds their UVs from each
  quad's own bounds, because gltfpack drops UVs on untextured primitives.

In the game (`models/cars.json` loader and `buildCarModel` in `index.html`):
- **Orientation:** the model is turned half a turn so the nose faces +z, toward the player.
- **Materials:**
  - `Paint` becomes the clear-coat car paint in the car's colour, with vertex colours on.
  - `Glass` uses the game's glass. `LampW` and `LampR` bloom.
  - `Amber` is the shared hazard blink.
  - Everything else is double-sided.
- **Taxi and police:** the taxi sign, police light bar and decals are added on top at the positions from the extras.
- **Moving cars:** driving cars roll their four wheels at `speed / wheelR`.
- **Fallback:** `?classic`, or a failed load, keeps the hand-built cars.
