# Elemental Fighters advanced moveset (stored reference)

Built by the Elemental Fighters v4 kit (`roblox-procedural-character-pipeline`). All clips are 181 keyframes (0..180) sampled over the stated duration, ease into and out of the Idle pose, and carry event markers by frame index (time = frame x duration / 180).

| Clip | Duration | Events (s) |
|---|---|---|
| FlipJump | 1.20 | Anticipation 0.04, Takeoff 0.28, Tuck 0.47, Apex 0.79, Open 1.04, PrepareLand 1.19 |
| FlipLand | 0.60 | Land 0.10, Compress 0.20, Control 0.40, Recovered 0.59 |
| FlipJumpLand (stitched) | 1.80 | the two above; Land at 1.30; 241 keys |
| CastLeft | 0.80 | Charge 0.04, Sweep 0.25, **Release 0.37**, EndCast 0.54, Recovered 0.76 |
| CastRight | 0.85 | Charge 0.04, Sweep 0.27, **Release 0.42**, EndCast 0.60, Recovered 0.81 |
| CastBoth | 1.15 | Charge 0.05, Gather 0.43, **Release 0.68**, EndCast 0.88, Recovered 1.11 |
| HitLeft / HitRight | 0.50 | Hit 0.00, Recoil ~0.09, Control 0.31, Recovered 0.49 |
| HitBody | 0.65 | Hit 0.00, Recoil 0.16, Control 0.40, Recovered 0.63 |
| HitStagger | 0.90 | Hit 0.01, Recoil 0.25, Footstep 0.38, Control 0.55, Recovered 0.88 |

Animation priorities used by the exporter: hit reactions highest (Action-class, interrupt actions), casts and flips Action2-class, locomotion lower.

## Mapping a cast into `CombatConfig`

```lua
CastRight = {
	Startup = 0.42,      -- time to the Release marker (server spawns the projectile here)
	Active = 0.10,       -- window in which the projectile/AoE hit volume exists or the launch is valid
	Recovery = 0.30,     -- EndCast 0.60 -> Recovered 0.81 plus control return
	Cancel = nil,
	HitStop = 0.08, Damage = 18, Range = 60, Tier = "Heavy",
}
```

## Flip as mobility

`Takeoff` 0.28 to `Land` 1.30 (stitched clip) is the airborne window. Give it a cooldown and a stamina cost. Grant i-frames only inside that window (server clock). Return control at `Control`.

## Event-frame rules the data was built with

Event frames stay within 0..180; `Release` aligns with full hand extension; `Land` aligns with ground contact; FlipJump's final pose equals FlipLand's first pose (stitching is seamless).

Machine-readable curves and timings: `skills/roblox-procedural-character-pipeline/references/advanced_skills.json`.
