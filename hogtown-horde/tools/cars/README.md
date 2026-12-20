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

## Wrecks

`models/wrecks.json` holds six abandoned and burned-out cars from four CC BY 4.0 Sketchfab packs (authors and links in `img/CREDITS.md`):

| Kind | Source | Triangles | Length (m) |
|---|---|---|---|
| `rust` | Rashad Ibrahimli, "Abandoned Generic Sedan 1": rusted sedan, hood up, front doors ajar | 9,591 | 4.55 |
| `smash` | Rashad Ibrahimli, "Crashed Abandoned Car": crushed SUV | 8,330 | 4.45 |
| `cop` | Renafox, "Free Burned Police Cars": the upright car | 11,229 | 5.10 |
| `flip` | Renafox, "Free Burned Police Cars": the car on its roof | 10,349 | 5.10 |
| `wagon` | Renafox, "Burned-out Cars": the estate | 1,957 | 4.70 |
| `shell` | Renafox, "Burned-out Cars": the saloon | 1,494 | 4.60 |

```
blender -b -P wrecks.py -- wrecks.glb dir=<folder holding sedan1.glb crashed.glb police.glb burned.glb>
gltfpack -i wrecks.glb -o packed/wrecks.glb -kn -km -ke -vp 14 -vn 8 -vt 12 -cc
python3 ../rocketbox/glb2json.py ../../models packed/wrecks.glb
```

What `wrecks.py` does:
- **Split:** the two-car packs become one wreck each.
- **Orientation and size:** puts each car's long axis on Blender +Y, nose forward, like `cars.json`, and scales it to a real car's length.
- **Clean-up:** swings the rusty sedan's rear doors shut (fitted about the hinge pivots the model carries) and joins everything into `Wreck_<kind>`.
- **Textures:** reduces them to 512 px base colour and 256 px normal and metal/rough maps, all JPEG. The sources are PNG, so the exporter is told JPEG outright.
- **Extras:** `halfW`, `len` and `top`, in metres.

The pack is 0.83 MB as a glb and 1.1 MB as JSON.

In the game:
- **Spawning:** a parked car becomes a wreck 30% of the time at the start, rising to 55% by 1.5 km. Driving cars are never wrecks.
- **Hit box:** half-width 0.95 m, length `len` − 0.35, height `top` capped at 1.4 m, so every wreck can be jumped like an SUV. The hint is "Wreck! Jump or dodge".
- **Fallback:** `?classic`, or a failed load, leaves every parked car intact.
