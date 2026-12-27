# jutan_n56 (Jutan N56)

A **flying magic carpet for two**, for FiveM. *Jutan* is Japanese for carpet. Blue-violet cloth with matte gold embroidery, a gold tassel on each corner, and a small N56 worked into the border. The cloth ripples in the wind, and it is almost silent.

> **Status: first version (v0.1.0).** The author tested it in the game on one client, with an NPC as the passenger. Not tested yet: two real players together, shops and garages, frameworks other than Qbox.

No dependencies: it does not use any framework.

## Setup
1. Put the folder in `resources/`, **named `jutan_n56`**, and add `ensure jutan_n56` to `server.cfg`.
2. Spawn it by its model name `jutan_n56` (for example `/car jutan_n56` on Qbox as an admin, or `CreateVehicle` from a script).
3. **Qbox (optional):** to let shops / garages know it, paste the entry from `install/qbx_core_vehicles.lua` into `qbx_core/shared/vehicles.lua`.

## How to fly
It always floats while someone is driving. The controls are the game's own, the same as other flying bikes. Default keys:

| | Key |
|---|---|
| Get on / off | F |
| Forward / brake | W / S |
| Turn | A / D (also turns on the spot while stopped) |
| Climb | W + Left Ctrl (nose up) |
| Descend | W + Left Shift (nose down) |
| Stop in the air | release all keys |

- **Alone** you sit in the middle. **With a passenger** the driver slides to the left and you sit side by side.
- Getting off in the air means falling. If the driver leaves, the carpet carries the passenger gently down to the ground.
- It takes damage and can be destroyed like an ordinary motorbike. No weapons, no boost.

## Known issues
- **Do not restart this resource while a carpet is spawned: players' games can crash.** Delete the carpets first.
- While stopped in the air the carpet is held in place, so other vehicles cannot push it.

## Rebuilding the model (optional)
The built files are already in `stream/`, so this is only for changing them. You need Blender 4.2 + Sollumz 2.9.x, Python with Pillow and numpy, a command-line `xml2bin` converter built on CodeWalker.Core (not included), and an XML export of the game's `mp_m_freemode_01.yft` (not included).
- Set `JUTAN_BLENDER`, `JUTAN_XML2BIN` and `JUTAN_SKELETON` (that XML), then `python -X utf8 tools/build_all.py`.
- Pattern: `tools/make_texture.py`. Shape: `tools/carpet_model.py`. Ripples and tassels: `tools/cloth_motion.py`. Sitting pose: `tools/pose.py`.
- If you change an animation, also rename its `.ycd` dictionary; otherwise connected players keep the old one.
- `tools/render_look.py` draws preview pictures; `tools/make_release.py` builds the release zip.
- `dev/` holds debug commands. It is not loaded.

## License
MIT (see `LICENSE`). Copyright (c) 2026 N.GORO & Claude.

The model, textures, animations, settings and scripts were made for this resource. The flight system and sounds are the game's own and are only referenced, not included.
