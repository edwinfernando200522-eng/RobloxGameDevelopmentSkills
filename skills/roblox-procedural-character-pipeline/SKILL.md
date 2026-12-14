---
name: roblox-procedural-character-pipeline
description: Build a set of rigged, textured, animation-ready Roblox characters entirely from code, then export them as skinned GLBs and Roblox KeyframeSequence (.rbxmx) clips with event markers. Use when several characters must share one R15 skeleton and one animation set, when animation must be generated from curves and verified by assertions, when stitching chained clips (jump+land), when exporting caged avatars, or when modifying the Elemental Fighters (Air, Water, Fire, Ground) kit. Complements roblox-reference-mesh (static AI meshes) and roblox-animation-director (animation craft).
---

# Roblox Procedural Character Pipeline

Use this route when you need **many characters on one rig with one shared animation set**, deterministic rebuilds, and clips that are verified by code. For a single static prop from a picture use `roblox-reference-mesh`; for animation craft rules use `roblox-animation-director`.

The reference implementation is the **Elemental Fighters v4 kit** in `references/elemental-kit-source/` (Python 3.10+, numpy, scipy, Pillow only; no Roblox connection, no Blender, no online generation). It produced four fighters (Air, Water, Fire, Ground), 15 clips each, four caged variants, 15 `.rbxmx` KeyframeSequences, a stitched FlipJumpLand clip and an `Events.json`. Its build ran green (all assertions passed, ~27 s) on Python 3.12 with newer numpy/scipy/Pillow than the pinned versions (numpy 2.5.4, scipy 1.18.1, Pillow 13.0.0; the kit pins numpy 2.2.6, scipy 1.15.3, Pillow 12.3.0 on Python 3.10); it has not been opened in Roblox Studio or Blender, so visual review and engine playback remain to be done.

## 1. Pipeline at a glance

```
final_char.py   build geometry + skin + atlas + placeholder animation -> GLB (+ caged GLB)
export4.py      re-scale GLBs, replace placeholder tracks with the real clips (move3/move4)
rb4.py          write one KeyframeSequence .rbxmx per clip, markers, Events.json, BuildRig.luau
post4.py        stitch FlipJump + FlipLand -> FlipJumpLand (241 keys), preserve event frames
check4.py       assert: 15 clips, 181 samples, monotone times, markers match, weights sum to 1, all GLBs share identical animation data
rebuild.py      runs: final_char, export4, rb4, post4, board, check4
```

Each build replaces its own generated outputs: work in a fresh writable copy and keep the original kit intact.

## 2. The skeleton (shared by every character)

17 nodes, parent-first: `Root`, `HumanoidRootNode`, `LowerTorso`, `UpperTorso`, `Head`, then per side `UpperArm`, `LowerArm`, `Hand`, `UpperLeg`, `LowerLeg`, `Foot` (Left then Right). Motors for R15: Root, Waist, Neck, Shoulder, Elbow, Wrist, Hip, Knee, Ankle. Rest positions are authored in a 2D art-space and converted by `world(v) = (v - [0,220,0]) * [0.01, -0.01, 0.01]`. Offsets are rest positions relative to the parent. **Joint order and bind transforms must stay identical between `final_char.py` and `move3.py`** - both files define the skeleton; edit both together.

## 3. Procedural geometry

- Primitives: `loft(rows, ...)` (ring cross-sections stacked along an axis), `cord(points, radius, ...)` (a tube along a polyline, used for hair locks, straps), `ellipse`, `band`, built from `tri`/`strip`/`cap`.
- Each triangle vertex carries position, UV and **two joint indices with a blend weight**. `weight()` blends by height (e.g. upper arm to elbow to wrist) using smoothstep so bends are soft.
- **Determinism:** each character seeds its RNG (`391 + id`) so rebuilds are identical.
- **Textures:** one 2048x1024 atlas per character: the supplied turnaround art, a face crop mapped by a portrait projection, outfit art mapped by body-space UV functions, and a swatch area for flat colours (`uv(colour)` allocates 15x15 swatches). **Preserve atlas dimensions and panel positions when repainting.**
- Normals are smoothed across shared positions but creases are kept (dot threshold), then vertices are de-duplicated.
- Unique per-character numbers (`pick(air, water, fire, ground)`) hold palette and proportion tweaks so one function builds all four.

## 4. Export and the asset contract

- GLB 2.0 with one skin (17 joints, inverse bind matrices from rest positions), one skinned mesh per body part (`<Joint>_Geo`), a PBR material using the atlas, and animations with `extras = { events, loop }`.
- Caged variants append cage meshes from `assets/cage.npz` (processed Roblox body cage template data) for layered-clothing style fitting.
- All characters carry **identical animation data** (`check4.py` compares byte-for-byte). That is the point of the pipeline: change a clip once, rebuild all four.

## 5. Animation as code

- `move3.py` `frame(name, t)` generates Idle, Walk, Run, Jump, Knockdown, Surf with PCHIP/Hermite curves, two-bone leg solves for planted feet, aim-based arm swings and gait contact solved on a measured stride; `H` stores the measured vertical extent of the demo rig and `S = H / reference` rescales.
- `move4.py` `pose4(name, t)` generates the advanced clips (see `roblox-combat-engine/references/elemental-moveset.md` and `references/advanced_skills.json`): flips with squat/drive/tuck/spin curves and parabolic lift, casts with load/release/settle curves and palm roll, hit reactions with staggered delays so the spine follows the chest.
- Post-processing every clip: hemisphere-consistent quaternions, Gaussian smoothing of the spine/arm joints with edge weights, ease to the Idle pose at both ends (except where a clip must chain), final assertions (`FlipJump` last pose == `FlipLand` first pose).
- 181 samples per clip (frames 0..180), time = `linspace(0, duration, 181)`.

## 6. Roblox export details (`rb4.py`)

- One `KeyframeSequence` per clip: `Loop` true only for Idle, Walk, Run, Surf. Priority mapping: Idle 0, Walk/Run 1, Jump/Surf/casts/flips 2, Knockdown and Hit clips 3.
- Each keyframe holds a **Pose tree mirroring the joint hierarchy**; the root pose carries translation.
- Coordinate conversion between the authoring space and Roblox: a reflection `diag(-1, 1, -1)` applied as `F R F` to rotations and `F d` to translation.
- `HumanoidRootNode` is exported as `HumanoidRootPart`.
- `KeyframeMarker` items attach at the exact frame index of each event (`Name`, `Value`).
- Assertions: 181 `Keyframe`, `181 x 16` `Pose`, marker count equals the event list.
- `BuildRig.luau` is generated from rest positions so a Studio rig can be created with matching joint offsets.

## 7. Stitching chained clips (`post4.py`)

Resample each part to a chosen key count (here 160 + 80) with `rint(linspace(0, 180, n+1))`, **force every event frame to be present** by snapping the nearest sample to it, offset the second clip by the first clip's duration, skip its duplicate first key, and re-emit markers with new times. Assert the join poses are equal within 1e-6 before stitching and the result has the expected key and marker counts (241 keys, 10 markers).

## 8. How to change things safely

| Goal | Edit | Keep in sync |
|---|---|---|
| Geometry, skinning, atlas layout, cages | `final_char.py` | joint order and binds with `move3.py`; image size and panel positions |
| Idle/Walk/Run/Jump/Knockdown/Surf | `move3.py` `frame()` and helper curves | `H` (measured extent), events, durations |
| Flips, casts, recoil | `move4.py` `pose4()`, `extra`, `events` | FlipJump last == FlipLand first; events in 0..180; Release at hand extension; Land at ground contact |
| Clip count, length or sampling | all of `export4`, `rb4`, `post4`, `check4` | the fixed assumptions (15 clips, 181 samples, 241 stitched, `181*16` poses) |

Keep the five temporary placeholder tracks in `final_char.py`; `export4.py` replaces them.

## 9. Verification (separate automated from visual from engine)

1. `python scripts/rebuild.py` must finish with "Fighter checks passed".
2. Inspect `Studio/Events.json` and the printed event times.
3. **Visual:** render contact sheets or open in Blender (`bl4.py`) and check foot planting, body clearance (arm through torso), loop seams, contact timing. The automated checks cannot see these.
4. **Engine:** import the `.rbxmx` into a Studio rig and play each clip; confirm markers fire and priorities interrupt correctly.
5. Report the three result classes separately.

## 10. Licensing and rights

The kit's inputs (turnarounds, prepared artwork, cage data) must be used only where you have the rights. Keep private unless every input is redistributable. Third-party tool and model terms apply.

## 11. Files

- `references/elemental-kit-source/` - the Python/Luau source and build notes. **Assets are not included** (turnaround PNGs, `heads.png`, `outfits.png`, `fabric.png`, `cage.npz`); they live in the original kit and are required to run it.
- `references/advanced_skills.json` - machine-readable timings, events and curve tables for the advanced clips.
