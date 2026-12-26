# Photo credits

The building-front images in this folder are cropped, darkened and
recoloured from photographs on Wikimedia Commons; `kensington-cheese` is
also perspective-corrected. Each derived image (and its `-glow`
companion) is shared under the same licence as its source.

| Files | Source photo | Author | Licence |
|---|---|---|---|
| `chinatown-a*.jpg` | [Chinatown Toronto August 2017 05.jpg](https://commons.wikimedia.org/wiki/File:Chinatown_Toronto_August_2017_05.jpg) | Arild Vågen | CC BY-SA 4.0 |
| `queen-steves*.jpg`, `queen-neon*.jpg`, `queen-mural.jpg` | [Steve's Music Store Toronto storefront, April 2026 (2).jpg](https://commons.wikimedia.org/wiki/File:Steve%27s_Music_Store_Toronto_storefront,_April_2026_(2).jpg) | Qviri | CC BY-SA 4.0 |
| `queen-horseshoe*.jpg` | [Horseshoe Tavern in Toronto, September 2 2026.jpg](https://commons.wikimedia.org/wiki/File:Horseshoe_Tavern_in_Toronto,_September_2_2026.jpg) | Dillan Payne | CC BY-SA 4.0 |
| `yorkville-hemingways.jpg` | [Hemingway's and Dimmi Bar in Toronto, September 19 2026.jpg](https://commons.wikimedia.org/wiki/File:Hemingway%27s_and_Dimmi_Bar_in_Toronto,_September_19_2026.jpg) | Dillan Payne | CC BY-SA 4.0 |
| `yorkville-100.jpg` | [100 Yorkville Av Chanel 2023 jeh.jpg](https://commons.wikimedia.org/wiki/File:100_Yorkville_Av_Chanel_2023_jeh.jpg) | Jim Henderson | CC BY 4.0 |
| `kensington-cheese*.jpg` | [Cheese store in Toronto.jpg](https://commons.wikimedia.org/wiki/File:Cheese_store_in_Toronto.jpg) | LingLass | CC0 |
| `uptown-keg*.jpg` | [The Keg at Yonge and Eglinton in Toronto.jpg](https://commons.wikimedia.org/wiki/File:The_Keg_at_Yonge_and_Eglinton_in_Toronto.jpg) | Raysonho | CC0 |

CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/ · CC BY 4.0: https://creativecommons.org/licenses/by/4.0/

## 3D models (`../models/`)

- `zombie.json`: "Zombie Basic" from the Zombie Apocalypse Kit by Quaternius (quaternius.com), CC0 1.0. Trimmed to five animations and colour-graded in Blender.
- `coyote.json`: "Fox" from the Khronos glTF Sample Assets. Model by PixelMannen (CC0 1.0); rigging and animation by tomkranis (CC BY 4.0); glTF conversion by @AsoboStudio and @scurest (CC BY 4.0). Recoloured as a coyote, welded and smooth-shaded in Blender.
- `street.json`: street props from Poly Haven (polyhaven.com), CC0 1.0: "Metal Trash Can", "Concrete Road Barrier", "Utility Box 01", "Trashbag" and "Old Tyre". Cut from up to 61k to 1.2k–2.5k triangles each, textures reduced to 256–512 px and combined into one file in Blender.
- `tram.json`: the TTC Flexity Outlook streetcar, modelled for this game from scratch in Blender with `tools/flexity/flexity.py` (no third-party model). Proportions and livery checked against a photo of car 4412 on Wikimedia Commons ("Flexity Outlook 4412 TTC Streetcar", CC BY 2.0), used as reference only; nothing from the photo is in the model. The "TTC" badge is plain text, not the official logo artwork.
- `fixtures.json`: the LED cobra-head street light, the signal mast and corner pole with yellow signal heads and a pedestrian head, and the Chinatown paper lantern, modelled for this game from scratch in Blender with `tools/fixtures/fixtures.py` (no third-party model). The pedestrian hand and walker faces are drawn by `tools/fixtures/make_ped.py`.
- `scaffold.json`: the tube-and-coupler scaffold bridge, modelled for this game from scratch in Blender with `tools/scaffold/scaffold.py` (no third-party model). Board and OSB textures from "Raw Plank Wall" and "Oriented Strand Board" on Poly Haven (polyhaven.com), CC0 1.0, reduced to 512 px; the chevrons, stencil, signs, caution tape and debris netting are drawn by `tools/scaffold/make_tex.py`.
- `cntower.json`: the CN Tower, modelled for this game from scratch in Blender with `tools/cntower/cntower.py` from its published heights (no third-party model or texture).
- `bike.json`: "Old Bicycle" by Tidominer (sketchfab.com/tidominer) from Sketchfab (sketchfab.com/3d-models/old-bicycle-17ab00cb733443a2b552a2b620a68087), licensed CC BY 4.0 (creativecommons.org/licenses/by/4.0/). Changes, made in Blender with `tools/cyclist/sfbike.py`: re-oriented and scaled to 26-inch wheels, the quill stem raised 11 cm, parts grouped into frame, seat, wheels, crank and pedals for animation, the modelled chain replaced with a simple loop, front and rear lamps added, materials recoloured and renamed; then quantized and meshopt-compressed with gltfpack. The frame colour is set per cyclist in the game. (The earlier scratch-built hybrid, `tools/cyclist/bike.py`, is kept in the repository but no longer loaded.)
- `cars.json`: six cars by Daniel Zhabotinsky (sketchfab.com/DanielZhabotinsky) from Sketchfab, licensed CC BY 4.0 (creativecommons.org/licenses/by/4.0/): "Kiri '10 - Low poly model" (sketchfab.com/3d-models/kiri-10-low-poly-model-7fd6e15785fa4aa9bfd6e31eb7c97ba6), "Urban '10 - Low poly model" (sketchfab.com/3d-models/urban-10-low-poly-model-2866efdfa943484391ef8313768e074d), "Sigil '07 - Low poly model" (sketchfab.com/3d-models/sigil-07-low-poly-model-22abe5284d4c4b55920b8462eb24a8c1), "Ace '11 - Low Poly model" (sketchfab.com/3d-models/ace-11-low-poly-model-055ff8a21b8d4d279debca089e2fafcd), "Urban '10 Cop Enforcer - Low poly model" (sketchfab.com/3d-models/urban-10-cop-enforcer-low-poly-model-745830362bb342128ef6509345606ffe) and "Illinois '90 Taxi #1 - Low poly model" (sketchfab.com/3d-models/illinois-90-taxi-1-low-poly-model-72d91f4bce814818b3cd1f2de60f8ef2). Changes: re-oriented, parts joined, wheels shared per car, number plates replaced with the game's Ontario plates, lamp parts given their own materials, lightmap UVs dropped, textures de-duplicated and reduced to 256-512 px in Blender with `tools/cars/sketchfab.py`, then quantized and meshopt-compressed with gltfpack from meshoptimizer (github.com/zeux/meshoptimizer, MIT licence). The paint colour is set per car in the game.
- `wrecks.json`: four packs from Sketchfab, licensed CC BY 4.0 (creativecommons.org/licenses/by/4.0/): "Abandoned Generic Sedan 1 - Game Ready" (sketchfab.com/3d-models/abandoned-generic-sedan-1-game-ready-6a2169dafc254f399387a679305bb1bf) and "Crashed Abandoned Car - Game Ready" (sketchfab.com/3d-models/crashed-abandoned-car-game-ready-66ef51a84c9843dda53bf0b4b9020011) by Rashad Ibrahimli (sketchfab.com/rashad-brahimli); "Free Burned Police Cars" (sketchfab.com/3d-models/free-burned-police-cars-ad16f7085cb047b494997cf9efed5059) and "Burned-out Cars" (sketchfab.com/3d-models/burned-out-cars-701066df6b914fd08318524c7ccd96a7) by Renafox (sketchfab.com/kryik1023). Changes, made in Blender with `tools/cars/wrecks.py`: the two-car packs split into one wreck each, re-oriented and scaled to real car lengths, the rusty sedan's rear doors swung shut, parts joined, textures reduced to 256-512 px JPEG; then quantized and meshopt-compressed with gltfpack.
- `zoo.json`: four animals from Sketchfab, licensed CC BY 4.0 (creativecommons.org/licenses/by/4.0/): "Giraffe" by BlueMesh (sketchfab.com/3d-models/giraffe-522c042aad9f4348a74c2985ec3f99f9), "Animated Rhinoceros Walking Animal Loop" by LasquetiSpice (sketchfab.com/3d-models/32abc12d4fe44bd0b116b294194d9615), "White Tiger (RIGGED ANIMATED)" by MotionStreamStudios (sketchfab.com/3d-models/white-tiger-rigged-animated-9dd099d283e54f99b7cbd40b531b1a29) and "Realistic Animated Bear 3D Model" by WildMesh_3D (sketchfab.com/3d-models/realistic-animated-bear-3d-model-bffc3c87d2d148ff8533e1cc8a11c9f1). Changes, made in Blender with `tools/zoo/animals.py`: frozen in one pose, reduced, rescaled, textures cut to one colour map; the tiger is tinted orange, and a bleached copy of the bear stands in as the polar bear.
- `zombie_chubby.json`, `zombie_ribcage.json`, `zombie_arm.json`: "Zombie Chubby", "Zombie Ribcage" and "Zombie Arm" from the same Quaternius Zombie Apocalypse Kit, CC0 1.0, graded the same way.
- `rb_construction.json`, `rb_police.json`, `rb_business.json`, `rb_man.json`, `rb_woman.json`, `rb_nurse.json`: Construction_Male_02, Police_Male_01, Business_Male_03, Male_Adult_05, Female_Adult_04 and Medical_Female_01 from the Microsoft Rocketbox Avatar Library (github.com/microsoft/Microsoft-Rocketbox), MIT licence, with its walk_bruised, walk_injured, run_injured and run_fast_01 animations. Their hit and death animations (hit-chest, death-b) come from Mesh2Motion (see below). Textures repainted as zombies (dead skin, grime, blood), animations retargeted and partly re-posed with arms reaching forward, and textures reduced to 256–768 px in Blender. The licence notice:

  > MIT License. Copyright (c) 2020 Microsoft. Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

  The Quaternius zombies listed in this section are still in `models/` and come back with `?toon`.
- `trees.json`: three street trees generated with EZ-Tree by Daniel Greenheck (github.com/dgreenheck/ez-tree), MIT licence, from its Ash Medium, Oak Medium and Ash Small presets (bark and leaf textures ship with the library). Leaves thinned for late autumn and turned greyscale so the game tints each one; textures reduced to 128–256 px.

## Road and sidewalk textures

- `street-detail.jpg`, `street-asphalt-nor.jpg`, `street-pavement-nor.jpg`: built from "Asphalt 03" and "Concrete Pavement" on Poly Haven (polyhaven.com), CC0 1.0. Colour maps reduced to contrast-normalised luminance and packed into one image; normal maps resized to 512 px.

## Runner

- `runner.json`: Male_Adult_17 from the Microsoft Rocketbox Avatar Library (github.com/microsoft/Microsoft-Rocketbox), MIT licence (notice above), textures reduced in Blender. Animations (sprint, jump-air, roll, slide, golf-drive used as the slapshot, death-b, hit-chest) from Mesh2Motion (github.com/Mesh2Motion/mesh2motion-app), CC0, retargeted from its UE-style rig to the Rocketbox skeleton in Blender with `tools/rocketbox/rb_retarget.py`.
- `cyclist_courier.json`, `cyclist_commuter.json`: Male_Adult_04 and Female_Adult_12 from the Microsoft Rocketbox Avatar Library (github.com/microsoft/Microsoft-Rocketbox), MIT licence (notice above), textures reduced in Blender. Posed onto the bike with `tools/cyclist/rider.py`, which solves the pedalling and foot-down clips by inverse kinematics (no third-party animation). The courier bag and the helmet are modelled from scratch.

## Sound

All recorded sound comes from [Freesound](https://freesound.org) and is CC0 (public domain dedication): free for any use, credit not required.
The game uses Freesound's high-quality previews, cut, looped, levelled and encoded to AAC by `tools/audio/build.py` (files in `audio/`). Thanks to the recordists:

| Freesound | Recording | By | Used for |
|---|---|---|---|
| [520953](https://freesound.org/s/520953/) | Rainy Toronto | redpanda69 | rain loop |
| [451074](https://freesound.org/s/451074/) | street light traffic skyline medium crowd pedestrians +distant metro t | kyles | city loop |
| [763805](https://freesound.org/s/763805/) | CREAHmn_Crowd Of Zombies Groaning_ShaneVincent_GSC24_XY-AKG214-96k.wav | ShangusBurger | horde loop |
| [764032](https://freesound.org/s/764032/) | CREAHmn_Crowd Of Zombies Groaning, Increasing Intensity_ShaneVincent_G | ShangusBurger | game-over swell |
| [616611](https://freesound.org/s/616611/) | 120731 Streetcar pass, binaural, Toronto.wav | TRP | streetcar pass |
| [497559](https://freesound.org/s/497559/) | 11-1 Tram bell | 16HPanskaWillheimova_Sara | streetcar bell |
| [575316](https://freesound.org/s/575316/) | run road.wav | taure | footsteps |
| [861369](https://freesound.org/s/861369/) | Splashing Footsteps Shallow Water | ChristopherJngs | splashes |
| [531566](https://freesound.org/s/531566/) | puddle footsteps.wav | patchytherat | splashes |
| [841834](https://freesound.org/s/841834/) | Small Puddle Splash | Robo9418 | splash |
| [196718](https://freesound.org/s/196718/) | SZ_Zombies_04.wav | PaulMorek | zombie groans |
| [196719](https://freesound.org/s/196719/) | SZ_Zombies_03.wav | PaulMorek | zombie groans |
| [196720](https://freesound.org/s/196720/) | SZ_Zombies_02.wav | PaulMorek | zombie groans |
| [196721](https://freesound.org/s/196721/) | SZ_Zombies_01.wav | PaulMorek | zombie groans |
| [196722](https://freesound.org/s/196722/) | SZ_Zombies_06.wav | PaulMorek | zombie groans |
| [196723](https://freesound.org/s/196723/) | SZ_Zombies_05.wav | PaulMorek | zombie groans |
| [445993](https://freesound.org/s/445993/) | Zombie moan 1 | Breviceps | zombie groans |
| [445994](https://freesound.org/s/445994/) | Zombie moan 2 | Breviceps | zombie groans |
| [445995](https://freesound.org/s/445995/) | Zombie moan 3 | Breviceps | zombie groans |
| [217263](https://freesound.org/s/217263/) | Deep Zombie 3.wav | JarredGibb | zombie groans |
| [217265](https://freesound.org/s/217265/) | Deep Zombie 1.wav | JarredGibb | zombie groans |
| [217268](https://freesound.org/s/217268/) | Deep Zombie 6.wav | JarredGibb | zombie groans |
| [217271](https://freesound.org/s/217271/) | Deep Zombie 9.wav | JarredGibb | zombie groans |
| [754438](https://freesound.org/s/754438/) | Zombie Groan 0 | OwNathan | zombie groans |
| [754439](https://freesound.org/s/754439/) | Zombie Groan 1 | OwNathan | zombie groans |
| [754440](https://freesound.org/s/754440/) | Zombie Groan 2 | OwNathan | zombie groans |
| [450719](https://freesound.org/s/450719/) | hockey outdoor puck hit board clean cu.flac | kyles | slapshot crack |
| [813416](https://freesound.org/s/813416/) | Hitting with a hockey stick | Luisa_Sanchez | slapshot slap, puck hit |
| [816836](https://freesound.org/s/816836/) | hitting with a hockey stick 2 edit | Luisa_Sanchez | puck hit |
| [802462](https://freesound.org/s/802462/) | Stick - Whoosh 4 (typical stick swing) | Sadiquecat | wind-up |
| [422512](https://freesound.org/s/422512/) | Swinging staff whoosh (strong) 10.wav | Nightflame | wind-up |
| [558720](https://freesound.org/s/558720/) | dogs-howling-yelping-distance-far-02.wav | Gerent | coyote howls |
| [558722](https://freesound.org/s/558722/) | dogs-howling-yelping-distance-far-07.wav | Gerent | coyote howls |
| [558724](https://freesound.org/s/558724/) | dogs-howling-yelping-distance-far-05.wav | Gerent | coyote howls |
| [558719](https://freesound.org/s/558719/) | dogs-howling-yelping-distance-far-03.wav | Gerent | coyote howls |
| [452180](https://freesound.org/s/452180/) | bark yelp dog small int.flac | kyles | coyote yelp when hit |
| [383595](https://freesound.org/s/383595/) | bicycle-bell_02.wav | newagesoup | bike bell |
| [323129](https://freesound.org/s/323129/) | Bicycle_Bell_from_BikeKitchen_Augsburg_09.wav | geraldfiebig | bike bell |
| [187343](https://freesound.org/s/187343/) | Rubber Shoe Squeak.wav | baidonovan | bike brake squeak |
| [534156](https://freesound.org/s/534156/) | bicycle crash 4.wav | bouncyballblue | cyclist crash |
| [534157](https://freesound.org/s/534157/) | bicycle crash 3.wav | bouncyballblue | cyclist crash |
| [534158](https://freesound.org/s/534158/) | bicycle crash 2.wav | bouncyballblue | cyclist crash |
| [457425](https://freesound.org/s/457425/) | boedie_alfa_romeo_MiTo_honking_car_horn.wav | boedie | car horn |
| [462862](https://freesound.org/s/462862/) | Passing Car (Wet road) | Breviceps | car pass-by on wet road |
| [744716](https://freesound.org/s/744716/) | Thunder 01 | Emulius | thunder |
| [744720](https://freesound.org/s/744720/) | Thunder 05 | Emulius | thunder |
| [744719](https://freesound.org/s/744719/) | Thunder 04 | Emulius | thunder |
| [494796](https://freesound.org/s/494796/) | Jacket/Cloth Rustle 10 | brandondelehoy | lane-switch whoosh |
| [495390](https://freesound.org/s/495390/) | Foley_Clothes_Jacket_Whoosh_Sequence_Stereo.wav | Nox_Sound | lane-switch and double-jump whoosh |
| [808213](https://freesound.org/s/808213/) | jump_grunt_01 | arther1974 | jump grunt |
| [808215](https://freesound.org/s/808215/) | jump_grunt_02 | arther1974 | jump grunt |
| [808216](https://freesound.org/s/808216/) | jump_grunt_03 | arther1974 | jump grunt |
| [507730](https://freesound.org/s/507730/) | EffortNoise.wav | Keskaowl | jump grunt |
| [630008](https://freesound.org/s/630008/) | SLIDING ON GRAVEL.wav | trexlasso | slide skid |
| [504379](https://freesound.org/s/504379/) | Boots Gravel Feet Slide  1_9 | Joao_Janz | slide skid |
| [504357](https://freesound.org/s/504357/) | Boots Gravel Feet Slide  1_4 | Joao_Janz | slide skid |
| [547193](https://freesound.org/s/547193/) | Voice_AdultMale_PainGrunts_14.wav | MrFossy | hurt grunt |
| [547201](https://freesound.org/s/547201/) | Voice_AdultMale_PainGrunts_03.wav | MrFossy | hurt grunt |
| [547207](https://freesound.org/s/547207/) | Voice_AdultMale_PainGrunts_05.wav | MrFossy | hurt grunt |
| [276600](https://freesound.org/s/276600/) | body_hit.wav | insanity54 | hit thud |
| [445987](https://freesound.org/s/445987/) | Horror / Zombie - Biting on bones | Breviceps | zombie bite |
| [510731](https://freesound.org/s/510731/) | Coin dropped on table 4 | HoseNoseSounds | TTC token pickup |
| [510732](https://freesound.org/s/510732/) | Coin dropped on table 3 | HoseNoseSounds | TTC token pickup |
| [118604](https://freesound.org/s/118604/) | air hockey smack.WAV | krb21 | puck pickup |
| [336542](https://freesound.org/s/336542/) | Taking a sip | giddster | Tim Hortons sip |
| [720572](https://freesound.org/s/720572/) | Old Toronto Subway Chime | chungus43A | new-district chime (TTC subway) |
| [881271](https://freesound.org/s/881271/) | Empty Weapon Dry Fire | Qvantor | out of pucks |
| [674735](https://freesound.org/s/674735/) | Atmosphere_Drone_Dark_Loop_Stereo.wav | Nox_Sound | music: dark drone loop |
| [877282](https://freesound.org/s/877282/) | cinematic_drum_loop_shortsword_140 | harrisonlace | music: chase drums (rise as the horde closes in) |
| [725225](https://freesound.org/s/725225/) | Plucked Horror Stinger | zombieallen | game-over stinger |
| [735365](https://freesound.org/s/735365/) | Small Dog Cry | haulaway | coyote yelp when hit |
