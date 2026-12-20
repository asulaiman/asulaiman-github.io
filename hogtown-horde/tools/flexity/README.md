# TTC Flexity Outlook (streetcar) build

Fully procedural: no third-party model. The script lofts the real car's cross-section along stations, with the
livery bands (red / white / black window strip), kerb-side doors, window pillars, a raked windscreen nose, a lit
interior (seats, grab rails, ceiling light), bellows, roof fairings, pantograph and bogies. Game-length 15 m in
three sections, the same footprint as the hand-built tram (collision hw 1.2, height 3.4, pantograph to the 5.6 m wire).

```
python3 make_decals.py decals.png
blender -b -P flexity.py -- tram.glb decals.png      # ~7k triangles, ~370 KB
python3 ../rocketbox/glb2json.py ../../models tram.glb  # output dir first, then the .glb files
```
The game swaps the `Sign` material for its per-route canvas sign, flips that mesh's V coordinate once
(canvas textures flip Y; glTF ones don't), and makes `Glass` see-through. Headlights read from their emissive lenses and bloom (no glow sprites or light pool).
