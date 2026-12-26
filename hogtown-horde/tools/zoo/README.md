# Zoo animals

`models/zoo.json` holds the giraffe, rhino, tiger, grizzly and polar bear in the Toronto Zoo district. They are static, about 2,400 to
3,000 triangles each, with one 512 px colour texture (smaller for secondary parts).

Sources (Sketchfab, CC BY 4.0; links in `img/CREDITS.md`), saved as `giraffe.glb`, `rhino.glb`, `tiger.glb` and `bear.glb` in one folder:

| file | Sketchfab uid |
|---|---|
| giraffe.glb | 522c042aad9f4348a74c2985ec3f99f9 |
| rhino.glb | 32abc12d4fe44bd0b116b294194d9615 |
| tiger.glb | 9dd099d283e54f99b7cbd40b531b1a29 |
| bear.glb | bffc3c87d2d148ff8533e1cc8a11c9f1 |

    blender -b -P animals.py -- zoo.glb <folder>
    gltfpack -i zoo.glb -o packed/zoo.glb -kn -km -ke -vp 14 -vn 8 -vt 12 -cc

Then inline the binary chunk as a base64 data URI to get `zoo.json`, as for the other models.

The tiger is a white tiger tinted orange with vertex colours; the polar bear is the brown bear with a bleached texture. In the game the
animals are placed by `zooPen()` in `index.html`, and hidden beyond 110 m.
