# Animation quality reference

## Default set, adapt as needed

Idle, Walk, Run, Block, BlockHit, four distinct attacks when the user asks for attacks, HitReact, and Death. Use character-specific alternatives such as Hover or Fly for non-grounded characters.

Suggested baseline for an R15 boss/NPC: Idle 4.0s loop, Walk 1.0s loop, Run 0.6s loop, Block 1.6s loop, BlockHit 0.45s, Attack1 1.1s, Attack2 1.6s, Attack3 1.8s, Attack4 2.0s, HitReact 0.6s, Death 2.3s. Adjust to the rig and gameplay instead of treating these numbers as mandatory.

## Quality targets

- Use 15 fps for slow loops and 30 fps for locomotion, attacks, and reactions unless the motion or budget justifies another rate.
- Use spline or curve interpolation for authored motion, then bake stable keyframes. Linear baked samples are acceptable when the curve has already been evaluated.
- Add overlap/drag between torso, head, arms, elbows, and hands.
- Add breathing, weight shifts, head stabilization, heel strike/toe-off, recoil, shake, or wrist follow-through where appropriate.
- Ground feet during grounded motion and check the dead pose against the floor.
- Close loop seams with a duplicate first pose at the end of a loop.

## Verification

Record per-animation duration, loop state, priority, keyframe count, and markers. Check the original model remains unchanged. Use forward kinematics or an anchored inspection copy when Edit mode cannot show live Motor6D transforms. Report what was calculated versus what was actually watched.

## Luau batching pattern

Use `mcp__Roblox_Studio__execute_luau` with `datamodel_type: "Edit"` and the current `studio_id`. A practical pattern is: inspect once, define a reusable engine in `shared.BL`, add one or two animation definitions per call, bake in batches, clone into `AnimSaves`, print a per-animation summary, then clear `shared.BL`. Keep calls comfortably small (the original workflow used about 6 KB as a cautionary ceiling); if parsing fails, split the call before changing the logic. Yield with `task.wait()` after large insertions. Never use `shared.BL` as a reason to alter the original rig.

## Marker conventions

Put markers on the impact keyframe, not merely near it: `Hit` for damage windows, `Roar` for roar effects, `Land` for a landing, and `Footstep` for locomotion. Confirm the consuming script listens with `AnimationTrack:GetMarkerReachedSignal()` and uses the same names.

