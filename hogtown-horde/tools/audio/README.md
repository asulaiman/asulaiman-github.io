# Sound

Recorded sound for Hogtown Horde: Freesound CC0 recordings (credits in `img/CREDITS.md`), cut and encoded by `build.py`.

```
python3 build.py <dir of Freesound HQ previews named <id>.mp3> ../../audio
```

| File | What it is | In the game |
|---|---|---|
| `audio/amb.mp4` | Stereo loop, 28 s: rain on a Toronto street under distant Toronto traffic | Always on, quieter on the title and gone while paused |
| `audio/horde.mp4` | Stereo loop, 11.5 s: a crowd of zombies groaning | Swells as your lead on the horde shrinks; full when you are caught |
| `audio/tram.mp4` | A TTC streetcar passing, binaural, recorded in Toronto | Started so its loudest moment lands as you run past a streetcar, panned to its side |
| `audio/drone.mp4` | Stereo loop, 30 s: a dark drone (music bed) | Under the whole run (well above the rain: it is bass-heavy, so it needs the level to carry on phone speakers), louder as the horde closes; quieter on the title and results screens |
| `audio/drums.mp4` | Stereo loop, 64 beats at 140 bpm: cinematic chase drums | Always on in a run, driving harder (to over twice the level) as the horde closes in; cut when you are caught |
| `audio/sfx.mp4` + `sfx.json` | Mono sprite of one-shots, several takes each: `step` 8, `splash` 6, `groan` 16, `shot` 4, `thwack` 2, `windup` 2, `hordeSwell`, `tramBell`, plus `howl` 4, `yelp`, `bell` 2, `brake`, `crash` 3, `horn` 3, `carPass`, `thunder` 3, `whoosh` 6, `grunt` 4, `skid` 3, `hurt` 3, `hit`, `bite`, `token` 2, `puckGet` 4, `coffee`, `chime`, `stinger`, `dry` | See below |

- **Footsteps:** on every footfall the rig detects; a splash instead when the foot is in a puddle; a heavier step on landing a jump.
- **Zombies:** each zombie within about 40 m groans every 3–6.5 s, panned and attenuated by distance, at most three at once. Hits get a stick thwack and a groan.
- **Slapshot:** a stick swish on the wind-up; at the strike a real puck crack, layered with a stick slap and soft-saturated so a 2 ms spike doesn't set its level.
- **Game over:** a horror stinger as the results come up.
- **Streetcars:** the bell as one comes into view, then the recorded pass-by.
- **Runner:** a whoosh on a lane switch, a grunt on the jump (whoosh and grunt on the double jump), a skid on a slide, a dry click when out of pucks. Getting hit is a thud (or a bite) and a pain grunt.
- **Street:** coyotes howl as they come into view and again up close (the howls are compressed so they carry over the rain), and yelp twice with a thud when hit; cyclists ring their bell, squeak to a stop and crash when knocked down; driving cars honk and pass on the wet road (timed like the streetcar); thunder follows each lightning flash.
- **Pickups:** a TTC token clinks, a puck clacks, a Tim Hortons cup is a sip. A new district plays the old TTC subway chime.

How it is built:
- **Loops:** written as a periodic extension (the loop's tail before it, its head after it), so any window of the loop's length is seamless. That holds whatever priming delay the AAC decoder leaves; the game loops between `loopStart` and `loopEnd` from `sfx.json`.
- **One-shots:** found by onset detection, matched by loudness under a −1 dBFS peak ceiling, faded in and out.
- **Mix:** game gains are set from measured loudness, with rain about −26 LUFS and footsteps just above it. The recorded buses sit at 1/2.6 to cancel the make-up gain the synth tones need.
- **Format:** AAC in `.mp4`, which Safari decodes everywhere; Ogg and Opus it does not. About 2.4 MB in all, loaded after the first tap.
- **Fallback:** without the files (or with `?nosound`), the original synth tones play.
