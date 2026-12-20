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
- `bike.json`: the hybrid commuter bike, modelled for this game from scratch in Blender with `tools/cyclist/bike.py` (no third-party model).
- `cars.json`: six cars by Daniel Zhabotinsky (sketchfab.com/DanielZhabotinsky) from Sketchfab, licensed CC BY 4.0 (creativecommons.org/licenses/by/4.0/): "Kiri '10 - Low poly model" (sketchfab.com/3d-models/kiri-10-low-poly-model-7fd6e15785fa4aa9bfd6e31eb7c97ba6), "Urban '10 - Low poly model" (sketchfab.com/3d-models/urban-10-low-poly-model-2866efdfa943484391ef8313768e074d), "Sigil '07 - Low poly model" (sketchfab.com/3d-models/sigil-07-low-poly-model-22abe5284d4c4b55920b8462eb24a8c1), "Ace '11 - Low Poly model" (sketchfab.com/3d-models/ace-11-low-poly-model-055ff8a21b8d4d279debca089e2fafcd), "Urban '10 Cop Enforcer - Low poly model" (sketchfab.com/3d-models/urban-10-cop-enforcer-low-poly-model-745830362bb342128ef6509345606ffe) and "Illinois '90 Taxi #1 - Low poly model" (sketchfab.com/3d-models/illinois-90-taxi-1-low-poly-model-72d91f4bce814818b3cd1f2de60f8ef2). Changes: re-oriented, parts joined, wheels shared per car, number plates replaced with the game's Ontario plates, lamp parts given their own materials, lightmap UVs dropped, textures de-duplicated and reduced to 256-512 px in Blender with `tools/cars/sketchfab.py`, then quantized and meshopt-compressed with gltfpack from meshoptimizer (github.com/zeux/meshoptimizer, MIT licence). The paint colour is set per car in the game.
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
