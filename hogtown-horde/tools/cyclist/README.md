# Cyclists (bike + Rocketbox riders)

The bike is modelled from scratch in Blender. Each rider is a Microsoft Rocketbox avatar (MIT) posed onto the bike in Blender. Rocketbox
has no cycling animation, so `rider.py` builds the clips itself, frame by frame:
- hips on the saddle;
- two-bone IK from the legs to the pedals, with ankling;
- two-bone IK from the arms to the grips, with the clavicles and forearm pronation;
- torso lean fitted to the reach;
- fingers curled round the grips, head up.

| File | What it is |
|---|---|
| `models/bike.json` | Hybrid commuter bike, about 11,700 triangles. Objects: `Bike` (frame, fork, bars, chain loop, derailleurs, fenders, rack, lamps, kickstand), `Seat`, `WheelF` and `WheelR` (32 three-cross spokes, disc rotor, cassette on the rear), `Crank` with `PedalL` and `PedalR` as children |
| `models/cyclist_courier.json` | Male_Adult_04 with a courier bag. The bag is skinned to the spine: Spine1, blending to Spine2 across the shoulder blades |
| `models/cyclist_commuter.json` | Female_Adult_12 with a vented helmet skinned to the head |

```
blender -b -P bike.py -- bike.glb
python3 prep_tex.py <rocketbox avatar dir> texdir                              # TGA -> body/head jpg, opacity png, normal maps
blender -b -P rider.py -- Male_Adult_04.fbx tex_m rider_m.glb courier
blender -b -P rider.py -- Female_Adult_12.fbx tex_f rider_f.glb commuter
python3 ../rocketbox/glb2json.py ../../models bike.glb rider_m.glb rider_f.glb   # then rename to cyclist_courier / cyclist_commuter
CLIP=Ride|Stop blender -b -P render.py -- still.png side|three|front|back 64 0 bike.glb rider_m.glb
```

Bike geometry, in Blender units (metres, Y forward, Z up, origin on the ground midway between the axles):
- axles at y = ±0.51, wheel radius 0.348, bottom bracket at (0, -0.075, 0.278);
- 73° seat tube, 71° head angle, 170 mm cranks;
- the `Seat` origin is the top of the seat tube, and it was built at 0.16 m of seatpost exposure.

Clips on each rider:
- `Ride`: 25 frames, one crank turn. Crank angle = 2π·t/duration, with the right crank up at 0.
- `Stop`: waiting at a crossing. The right foot stays on the pedal at `stopPhase` (60°), the hips slide forward off the saddle, and the left toe is on the road.

The rider armature `Rider` carries glTF extras:
- `seat`: seatpost exposure for this rider's leg length;
- `stopLean`: the lean angle at a stop. The game applies it to the bike and rider together;
- `stopPhase`;
- `kind`.

In the game (`buildCyclistModel` and `cycPose` in `index.html`):
- **Bike:** the frame is tinted per cyclist and the seat is raised by the rider's `seat` along the seat tube.
- **Riding:** the wheels roll with the road. The crank turns at road speed ÷ (0.348 × 2.8), and the `Ride` clip's time follows the crank, so the feet stay on the pedals.
- **Stopping:** stopped cyclists blend over about 0.3 s to `Stop`, the crank turns to `stopPhase`, and the whole group leans by `stopLean`.
- **Fallback:** `?classic`, or a failed load, keeps the hand-built cyclist.
