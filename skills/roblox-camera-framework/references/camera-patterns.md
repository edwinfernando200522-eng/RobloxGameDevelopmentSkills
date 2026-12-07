# Audited camera patterns

## Survival MovementFramework.CameraRig

The audited camera rig explicitly addresses Roblox default camera accumulation: Roblox reads `Camera.CFrame.LookVector` every frame, so adding an offset without removing the prior offset compounds it. The rig binds `MovementCameraRigPre` at `Enum.RenderPriority.Camera.Value - 1` to strip the previous offset, and `MovementCameraRig` at `Camera.Value + 2` to apply the current ordered layers.

Each layer has an order and `fn(dt) -> CFrame`. Postprocessors run after layer composition as `fn(cframe, dt) -> cframe`. The rig stores `before:Inverse() * final` as `_lastOffset`, strips it on the next frame, and strips/unbinds on destroy. This is the canonical pattern for this repository.

## Survival collision and feel layers

`MovementFramework.Features.CameraCollision` uses a spherecast when available and a raycast fallback. It excludes the character, skips humanoid models with a bounded ignore loop, snaps inward, and damps outward release with `MathUtil.damp`. It preserves camera rotation while changing distance.

`CameraBob` uses deterministic sine/cosine footstep motion, idle sway, strafe tilt, and mouse roll. `BodyLean`, `Landing`, `ShiftLock`, and `VelocityFX` remain separate features. Keep their order stable and reset transient state when the character, camera mode, or movement state changes.

## MAP1 camera and vehicle patterns

MAP1 provides `MAP1CameraKit.Spring`, `CameraCollision`, and `Util`; HUD/vehicle controllers include `VehicleCamera`, `LockOn`, `DriveWatcher`, `OwnerBoarding`, and `PassengerRide`. The wider architecture separates vehicle physics/authority from camera framing and HUD. A new vehicle camera should observe seat/vehicle state and not own vehicle simulation.

`MathKit.Tracker:Predict(ahead)` is a useful shape for camera follow or networked target prediction. Clamp prediction lead and reset it on stale/missing samples.

## Mini Militia camera patterns

Mini Militia includes `StarterPlayerScripts.CameraController`, `MobileAimController`, `MobileAimMath`, `LocalAimSnapshot`, and `MuzzleBlock`. Aim math is kept in pure modules with deadzone, soft axis snap, facing hysteresis, and firing hysteresis. Use that separation: input produces a target/intent; the camera composes presentation; server code validates gameplay.

## Verification matrix

| Test | What to inspect |
|---|---|
| 300 frames idle | no offset accumulation or roll drift |
| respawn/death | connections and exclusions rebuild, no stale subject |
| wall/door/transparent helper | collision does not enter the character or stop behind ignored helpers |
| vehicle enter/exit | mode releases ownership and restores default camera |
| portrait + landscape | touch controls and safe area remain usable |
| mouse/gamepad/touch | no jump on focus or input-source change |
| streamed geometry | collision and target references tolerate late instances |

