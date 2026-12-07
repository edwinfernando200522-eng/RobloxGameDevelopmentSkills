---
name: roblox-character-animation
description: >
  Build and verify high-quality Roblox animations for R15 characters, NPCs,
  bosses, and monsters, including locomotion, idle, block, attacks, hit reacts,
  and death. Use when the user asks to animate a rig or improve animation
  smoothness. Do not assume a character name, rig location, or asset IDs.
---

# Roblox character animation

Work on a copy or staging rig. Discover the rig and its joint model before generating animation data. Keep the original model and scripts untouched unless the user explicitly asks for integration.

## Required workflow

1. Inspect the target model: Humanoid/Animator, R15 or other rig type, Motor6D/Bone/AnimationConstraint joints, joint names, facing direction, dimensions, existing animation data, and scripts that reference it.
2. If the Animation Editor needs Motor6D joints, create a verified copy and preserve the original. Compare the copy's rest pose against the source before authoring.
3. Choose the smallest animation set that satisfies the request. Adapt locomotion to the character; do not force walk/run onto a flying or non-humanoid creature.
4. Author key poses with anticipation, contact, overshoot, recovery, overlap, and secondary motion. Bake smooth curves at an appropriate sample rate rather than shipping sparse hand-typed poses.
5. Add gameplay markers such as `Hit`, `Footstep`, `Roar`, or `Land` at the actual event time. Match marker names to the consuming script.
6. Build in bounded calls/batches if the connected Luau surface has command-size or yielding limits. Keep reusable generation logic in a script or reference file, not in a giant prompt.
7. Verify numerically and visually where possible: grounded feet, hands not penetrating the floor, joint-step limits, loop seams, marker times, keyframe counts, and rest-pose integrity. Do not claim playback verification unless playback was actually observed.
8. Hand off asset IDs and publishing instructions when publishing is unavailable. Never publish or save the place unless authorized.

## Safety invariants

- Never assume standard R15 sign conventions; calibrate against the inspected rig.
- Never mutate the user's original model merely to make an animation tool work.
- Clear temporary shared state and staging objects after successful integration.
- Keep a failed generation available only long enough to diagnose it, then clean it up without deleting unrelated user work.

Read `references/animation-quality.md` for the default set, batching strategy, FK checks, and marker conventions.
Read `../roblox-game-build/references/studio-capabilities.md` before calling `mcp__Roblox_Studio__execute_luau`.
Use `scripts/dense_animation_engine.luau` as the full implementation example. It preserves the original setup and bake engine; execute its sections as separate bounded calls, replace the example rig path, and add/adapt the animation definitions for the inspected rig.

