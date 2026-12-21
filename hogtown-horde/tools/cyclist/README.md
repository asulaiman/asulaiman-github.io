# Cyclists (bike + Rocketbox riders)

The bike is "Old Bicycle" by Tidominer (Sketchfab, CC BY 4.0; credit in `img/CREDITS.md`), an upright roadster rigged for the game by
`sfbike.py`. The earlier hybrid built from scratch by `bike.py` is kept but no longer loaded. Each rider is a Microsoft Rocketbox avatar (MIT) posed onto the bike in Blender. Rocketbox
has no cycling animation, so `rider.py` builds the clips itself, frame by frame:
- hips on the saddle;
- two-bone IK from the legs to the pedals, with ankling;
- two-bone IK from the arms to the grips, with the clavicles and forearm pronation;
- torso lean fitted to the reach;
- fingers curled round the grips, head up.

| File | What it is |
|---|---|
| `models/bike.json` | Roadster, about 21,000 triangles, meshopt-compressed (0.2 MB). Objects: `Bike` (frame, fork, swept-back bars, rear rack, chain loop, lamps), `Seat` (sprung saddle and seatpost), `WheelF` and `WheelR`, `Crank` with `PedalL` and `PedalR` as children |
| `models/cyclist_courier.json` | Male_Adult_04 with a courier bag. The bag is skinned to the spine: Spine1, blending to Spine2 across the shoulder blades |
| `models/cyclist_commuter.json` | Female_Adult_12 with a vented helmet skinned to the head |

```
blender -b -P sfbike.py -- old.glb bike.glb bike_geom.json                    # old.glb: the Sketchfab download
python3 prep_tex.py <rocketbox avatar dir> texdir                              # TGA -> body/head jpg, opacity png, normal maps
blender -b -P rider.py -- Male_Adult_04.fbx tex_m cyclist_courier.glb courier bike_geom.json
blender -b -P rider.py -- Female_Adult_12.fbx tex_f cyclist_commuter.glb commuter bike_geom.json
gltfpack -i bike.glb -o packed/bike.glb -kn -km -ke -vp 14 -vn 8 -cc
python3 ../rocketbox/glb2json.py ../../models packed/bike.glb cyclist_courier.glb cyclist_commuter.glb
CLIP=Ride|Stop blender -b -P render.py -- still.png side|three|front|back 64 0 bike.glb cyclist_courier.glb
```

What `sfbike.py` does to the source:
- **Frame and size:** turns it to X = rider's right, Y = forward, Z = up, origin on the ground midway between the axles, and scales it to
  26-inch wheels (0.33 m). At the source's 28 inches the frame is too tall for the Rocketbox riders.
- **Bars:** raises the quill stem 11 cm up the steering axis. The source's bars sit level with the saddle, which bent the riders double
  (60-75° of lean); with the stem up they ride at 40° (courier) and 57° (commuter).
- **Parts:** groups the source parts into the objects above. The seatpost is cut out of the frame mesh so it slides with the saddle, and the
  crank is turned so the right crank points up at phase 0, with the pedals kept level.
- **Chain:** replaces the modelled chain (34,000 triangles) with a plain loop round the chainring and sprocket.
- **Lamps and materials:** adds a front lamp and a red rear lamp, and renames the materials `Frame`, `Alloy`, `Tyre`, `Black`, `Grip`,
  `Saddle`, `LampW`, `LampR`.
- **Outputs:** writes the contact points to `bike_geom.json` for `rider.py`: bottom bracket, crank length (164 mm), pedal offset, seat
  tube (69°), sit point, grip centres and grip direction. `Bike` carries `wheelR`, `gear` (road per radian of crank), `seat0` (the
  seatpost exposure it was built at) and `u` (seat tube direction) for the game.

Given `bike_geom.json`, `rider.py`:
- solves the saddle height from those points instead of `bike.py`'s constants;
- turns the hands half-way toward the swept-back grips (`GRIP_TURN`), so each grip lies diagonally across the palm;
- fits the torso lean for bent elbows (`ARM_REACH` 0.86 of arm length, against 0.93 on the hybrid's flat bar).

Clips on each rider:
- `Ride`: 25 frames, one crank turn. Crank angle = 2π·t/duration, with the right crank up at 0.
- `Stop`: waiting at a crossing. The right foot stays on the pedal at `stopPhase` (60°), the hips slide forward off the saddle, and the left toe is on the road.

- `Fall`: 37 frames (1.5 s), knocked off by a puck. The rider tips with the bike for a quarter second, is thrown forward and left with the left
  arm out to brace, lands on the left shoulder and hip ahead of the front wheel, and rolls onto the back with the knees up. The limbs blend
  ride → fling → sprawl, the pelvis carries the whole body, and every frame from the impact on is dropped onto the road by the mesh's lowest vertex.
  The bike is not in the clip: the game tips it onto its left side over `fallTip` seconds (82° × (t / fallTip)²); `render.py` does the same with `CLIP=Fall`.

The rider armature `Rider` carries glTF extras:
- `seat`: seatpost exposure for this rider's leg length;
- `stopLean`: the lean angle at a stop. The game applies it to the bike and rider together;
- `stopPhase`;
- `kind`;
- `fallTip`: how long the bike takes to tip over in the `Fall` clip.

In the game (`buildCyclistModel` and `cycPose` in `index.html`):
- **Bike:** the frame is tinted per cyclist. The seat is moved along `u` by the rider's `seat` minus `seat0`, and the wheel radius and gearing come from the extras.
- **Riding:** the wheels roll with the road. The crank turns at road speed ÷ `gear` (0.33 × 2.7), and the `Ride` clip's time follows the crank, so the feet stay on the pedals.
- **Stopping:** stopped cyclists blend over about 0.3 s to `Stop`, the crank turns to `stopPhase`, and the whole group leans by `stopLean`.
- **Fallback:** `?classic`, or a failed load, keeps the hand-built cyclist.
