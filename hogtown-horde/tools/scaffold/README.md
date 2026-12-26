# Scaffold bridge build (the slide-under obstacle)

Fully procedural Blender model, no third-party mesh. One object, `Scaffold`, about 9,700 triangles in 13 materials. The game clones it
for every scaffold row in place of the old pipe-and-plank frame.

| Part | What it is |
|---|---|
| Towers | Four 48.3 mm standards per side on screw jacks, base plates and sole boards, with ledgers, transoms, sway bracing on every face, couplers at the joints and a ladder in the right tower |
| Bridge | Two aluminium lattice beams spanning the street, a boarded upper deck (one board missing, one kicked askew), toe boards, guardrails, two caged work lights underneath |
| Netting | Sheer safety-orange debris netting on both faces, open enough that foes behind it stay visible, folded, with a hole punched in one panel and a torn flap hanging off another |
| Lower lift | Hung from the beams on suspension tubes: a boarded lift whose 8-ft OSB fascia carries painted chevrons, a LOW CLEARANCE 1.4 m sign, two flashing amber barricade lamps, sagging caution tape and a board hanging off the end |
| Sidewalk | OSB hoarding sheets stencilled POST NO BILLS, SIDEWALK CLOSED and DANGER signs, caution tape across the closed sidewalk |

```
# Poly Haven 1k JPGs in ph/: raw_plank_wall_diff_1k.jpg, oriented_strand_board_diff_1k.jpg (CC0)
python3 make_tex.py ph tex                                      # boards, hazard, hoard, signs (.jpg), net (.png)
blender -b -P scaffold.py -- scaffold.glb tex                   # prints triangles and the lowest point over the lanes
python3 ../rocketbox/glb2json.py ../../models scaffold.glb      # output dir first, then the .glb files
blender -b -P render.py -- scaffold.glb still.png 128           # Cycles still for docs/scaffold.jpg (CPU, about 90 s)
```

Positions are game units (metres; Blender X = game x, Blender Z = up, Blender -Y = game +z toward the player), centred on the
scaffold entity. Gameplay constraints the model keeps:
- Nothing over the lanes and gutters (|x| < 4.4) comes lower than 1.08 m. The game's hit box starts at 1.0 m, and the runner slides at 0.7 m.
  `scaffold.py` prints the lowest point so a change can't quietly break the slide.
- The towers stay inside |x| ≤ 5.36, so zombies swerving round the end (out to |x| ≥ 5.75) clear the hoarding.

In the game (`models/scaffold.json` loader in `index.html`):
- `Net` is drawn transparent and two-sided, without depth writes or shadows. `Tape` is two-sided.
- `Amber` lenses share the flashing hazard material (`blinkMat`). `WorkLight` becomes an emissive panel that blooms.
- `?classic`, or a failed load, keeps the built-in frame. Scaffolds already on the road when the model arrives keep it too.
