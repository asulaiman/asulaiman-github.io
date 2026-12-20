# Cars

The game's cars are six models from Daniel Zhabotinsky's "Low poly model" series on Sketchfab. They are CC BY 4.0, use fictional
makes and badges, and the author also grants unconditional use. All six share one texture set. `sketchfab.py` prepares them in
Blender, gltfpack packs them, and the result is `models/cars.json`.

| Game kind | Model | Triangles (body + one wheel) | Length |
|---|---|---|---|
| sedan | Kiri '10 | 9,200 + 905 | 4.35 m |
| suv | Urban '10 | 12,700 + 905 | 4.29 m |
| ev | Sigil '07 | 11,800 + 1,241 | 4.33 m |
| compact | Ace '11 | 14,650 + 905 | 3.84 m |
| police | Urban '10 Cop Enforcer (own livery, push bar, lightbar) | 15,330 + 1,001 | 4.36 m |
| taxi | Illinois '90 Taxi #1 (own livery, roof beacon, push bar) | 16,220 + 862 | 5.21 m |

```
python3 fetch_sketchfab.py dl                     # needs SKETCHFAB_TOKEN; prints the argument list for the next step
blender -b -P sketchfab.py -- cars_sf.glb sedan=dl/kiri10.glb suv=dl/urban10.glb ev=dl/sigil07.glb compact=dl/ace11.glb police=dl/urban10cop.glb taxi=dl/illinois90taxi.glb
gltfpack -i cars_sf.glb -o cars.glb -kn -km -ke -vp 14 -vn 8 -vt 12 -cc   # gltfpack 0.21 (npm): quantized + meshopt, 4.5 -> 2.2 MB
python3 ../rocketbox/glb2json.py ../../models cars.glb
```

What `sketchfab.py` does to each model:
- **Orientation:** turns it nose-forward along Blender +Y, origin on the ground at its centre. The game turns it half a turn.
- **Body:** joins everything except the wheels and number plates into `Car_<kind>`. The interior and steering wheel stay, because you can see them through the glass.
- **Wheels:** keeps the front-left wheel as one mesh, centred on its axle. Four `Wheel_<kind>_<i>` objects share it, with the right pair mirrored, so the game can roll them.
- **Plates:** replaces the US plates with 2.67:1 quads, `Plate_<kind>_front/rear`, which take the game's Ontario plate textures.
- **Lamps:** splits the lamp parts out of the shared lights atlas into `LampHead`, `LampBrake`, `LampBlink`, `LampBar` (police lightbar) and `LampSign` (taxi beacon).
- **Paint:** renames the flat paint to `Paint_<kind>`, which is recoloured per car in the game. Textured liveries become `Livery_<kind>` and are kept.
- **Clean-up:** drops the lightmap UV sets, which nothing samples.
- **Textures:** de-duplicates them across cars by content and reduces them to 512 px (lights atlas, liveries) or 256 px. Everything is JPEG unless a material reads its alpha.

Node extras on `Car_<kind>`:
- `wheelR`: wheel radius;
- `roof`: `[height, y]`;
- `halfW`;
- `len`;
- `own`: lamp roles the model brings itself, so the game doesn't add its own taxi sign or police bar.

In the game (`models/cars.json` loader and `buildCarModel` in `index.html`):
- **Loading:** uses `examples/js/libs/meshopt_decoder.js` from three r128.
- **Paint:** `Paint_*` becomes the clear-coat car paint in the car's colour.
- **Lamps:** they glow through their own atlas, and the materials are shared by all cars.
  - Headlights are warm white; brakelights and the taxi beacon glow steadily.
  - `LampBlink` blinks with the game's hazard timing.
  - `LampBar` is tinted red, then blue, so only one colour of lens lights at a time.
- **Moving cars:** driving cars roll their wheels at `speed / wheelR`.
- **Fallback:** `?classic`, a missing decoder, or a failed load keeps the hand-built cars.

`cars.py` and `render.py` are the earlier from-scratch Blender cars: a lofted body with ray-projected trim. They are kept for reference
and are not loaded by the game. `cars.py` builds four kinds into a glb with no third-party content, if a licence-free fallback is ever
wanted.
