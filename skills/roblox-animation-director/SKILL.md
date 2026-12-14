---
name: roblox-animation-director
description: Direct and verify high-quality Roblox character animation - combat strikes, casts, flips, hit reactions, locomotion, emotes, deaths. Use to author poses and timing that read at game speed, choose FK versus IK, run readability checks (silhouette, anticipation, strong poses), add smear frames, set event markers, check loop seams, foot planting and contact timing, and honestly verify a clip. Pairs with roblox-character-animation (dense Luau KeyframeSequence engine) and roblox-procedural-character-pipeline (code-built clips).
---

# Roblox Animation Director

An animation is good when it **reads at game speed**, hits **on the frame the gameplay needs**, and **survives every rig and loop it will meet**. Numbers prove a pose matches the spec; only *looking* proves the spec is the right move.

## 1. Author in FK

A Roblox `KeyframeSequence` is a tree of per-joint rotations (one per `Motor6D`): that is FK. Driving a rig with IK targets round-trips through a solver Roblox never asked for: position-only targets leave limb roll free (blocky parts snap faces between frames, which on textured avatars looks like colours changing), the solver hops between equally good branches (limbs pop), and it is slow. FK has no branches or roll ambiguity and exports 1:1. Use IK only where a limb must touch an exact world point (foot planting, hand on a prop) and then read the roll and branch traps.

If a rig's FK controls appear inert, look for an IK/FK switch before concluding they are dead. Calibrate sign conventions on any rig you have not used: sweep a joint, measure which way it moves, record it.

## 2. Make it read in Roblox, not in real life

- **30 fps** authoring. A combat move runs **0.3-0.7 s**. Take *mechanics* from how the move really works and *timing* from game feel.
- **Five poses:** idle/guard, anticipation, contact, follow-through, recovery.
- **Ease per segment**, not one smoothstep for everything: ease *in* to accelerate into the strike, ease *out* to settle. A uniform ease-out decelerates into the contact frame and the strike turns mushy.
- **Alternate fast and slow.** Slow-after-fast gives impact; slow-before-fast gives anticipation. All fast is unreadable, all slow is boring.
- **Exaggerate** beyond human range; game animation reads off the silhouette.
- **Limits that catch people out:** keep shoulder + elbow flexion under ~120 total in a guard; a high kick needs the upper leg rotated past about -120 degrees or the leg merges with the torso.
- **Preview on a plain grey rig.** A busy avatar texture turns a blocky rig into a jumble and you end up debugging the costume.

## 3. Readability checks (run on every contact key)

| Check | Pass condition |
|---|---|
| Extension | Striking limb fully extended at contact |
| Torso | Rotated enough toward the target to add range (then overshoot in the follow-through) |
| Off-hand | Counterbalances; not dangling |
| Head | Faces the target, not the floor |
| Silhouette | Flat-fill the character black on white; you can still tell what is happening; limbs do not overlap the torso from the main camera |
| Anticipation | A dash/strike has a beat of motion the other way first |
| Projectiles | Ease out (stretch and drift) instead of 0 to full speed in one frame |

A "meh" pose can be right when deliberate. Decide, do not drift into it.

## 4. Dense, smooth, grounded (production baking)

- Author sparse **key poses**, interpolate each joint channel with a monotone cubic (PCHIP) or Hermite spline, then **bake dense keys**: ~15 fps for slow loops (idle, block), ~30 fps for locomotion, attacks, reactions. Hand-placing 3-7 keys is not shippable.
- **Overlap/drag:** each joint trails the main motion by a few hundredths of a second (head after torso, forearm after upper arm, hand after forearm).
- **Secondary motion:** breathing, weight shift, head stabilisation while walking, wrist flop, roar shake.
- **Anticipation, overshoot, settle** on every attack.
- **Grounded:** feet stay planted (solve leg chains with a two-bone solve from the hip to a planted foot target, raise the root to keep reach valid); hands reach the floor on slams; the dead body lies *on* the floor.
- **Loops:** the last key equals the first (one-frame duplicate removed on export), derivatives match; check the seam by looping the clip.
- **Continuity:** keep quaternion signs in one hemisphere across frames (flip when dot < 0), then low-pass filter rotation channels lightly (sigma ~1.8-2.3 frames) with an edge weight so first and last frames stay exact. Blend into and out of the idle reference pose over ~8-17 frames so clips chain without pops.
- **Chained clips** (jump + land): the final pose of the first equals the first pose of the second, asserted in the build, and event frames survive resampling.

## 5. Event markers

Name them for what gameplay and VFX need and place them on the exact frame: `Hit`/`Release` at full extension or contact, `Land` at ground contact, `Footstep` at foot plant, `Control`/`Recovered` where input returns. Markers are *cosmetic triggers*; the server's move data is the gameplay clock (`roblox-combat-engine`). Keep event frames inside the clip range and verify each marker's time equals `frame x duration / frames`.

## 6. Smear frames (optional anime technique)

On the single fastest in-between frame (1/30 s), hide the limb and show a flat, unlit stretched drawing along its travel. The eye reads speed; nobody sees the drawing. Rules: one frame only, between a wind-up key and the landed pose two frames apart; keep the limb's shadow; build the streak from the limb itself so it matches any avatar; **prepare early and play on the marker** (building on the marker draws late and leaves the limb hidden with nothing in its place). Offer it when a move reads soft or an anime look is requested; say that swirl/fringe variants are looser than the streak.

## 7. Verification protocol

1. **Assert, do not trust exit codes.** Per clip: frame count, strictly increasing times, no NaN, joint count, marker frames in range, loop seam error, chained-pose equality, foot reach errors (distance required vs leg length; report any over-reach), per-frame rotation step maxima (pop detector).
2. **Look at frames.** Contact sheet of key frames from front and side, and the finished GIF/video, not just the source images.
3. **Check on the real rig and avatar types** (R15 body proportions vary; test a tall and a short one). A clip authored on one rig breaks others you did not author.
4. **Judge against a reference side-by-side** when one exists.
5. **Never relax a tolerance to turn a check green.** Fix the spec.
6. Report separately: automated checks, visual review, engine playback. State what was not looked at.

## 8. Handoff

Animations cannot be published to Roblox from the Studio tool; the user publishes from the Animation Editor (or an Open Cloud upload pipeline) and supplies asset IDs. Set Looped and Priority correctly (idle < movement < action < reaction), name clips consistently, and list markers per clip.

## 9. Anti-patterns

3-7 hand-placed keys; one global ease; IK for everything; unchecked loop seams; markers placed by eye; real-life timing; judging on a textured avatar; trusting numbers without looking; clips that only work on one rig.
