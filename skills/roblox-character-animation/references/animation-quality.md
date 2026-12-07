# Animation quality reference

## Default set, adapt as needed

Idle, Walk, Run, Block, BlockHit, four distinct attacks when the user asks for attacks, HitReact, and Death. Use character-specific alternatives such as Hover or Fly for non-grounded characters.

## Quality targets

- Use 15 fps for slow loops and 30 fps for locomotion, attacks, and reactions unless the motion or budget justifies another rate.
- Use spline or curve interpolation for authored motion, then bake stable keyframes. Linear baked samples are acceptable when the curve has already been evaluated.
- Add overlap/drag between torso, head, arms, elbows, and hands.
- Add breathing, weight shifts, head stabilization, heel strike/toe-off, recoil, shake, or wrist follow-through where appropriate.
- Ground feet during grounded motion and check the dead pose against the floor.
- Close loop seams with a duplicate first pose at the end of a loop.

## Verification

Record per-animation duration, loop state, priority, keyframe count, and markers. Check the original model remains unchanged. Use forward kinematics or an anchored inspection copy when Edit mode cannot show live Motor6D transforms. Report what was calculated versus what was actually watched.

