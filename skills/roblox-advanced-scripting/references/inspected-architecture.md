# Audited architecture reference

This reference records patterns found during a read-only source audit of the enabled, non-`ServerStorage` scripts in the Mini Militia, MAP1, and Survival Studio places. Disabled scripts and `ServerStorage` descendants were intentionally excluded as requested. The full path/class/line inventory is in `../../inspected-place-index.md`.

## Framework families observed

| Concern | MAP1 | Mini Militia | Survival |
|---|---|---|---|
| Signals | `ReplicatedStorage.MAP1Core.Signal` | `ReplicatedStorage.Packages.Signal` | `MovementFramework.Core.Signal` |
| Springs/math | `MAP1Core.MathKit`, `MAP1CameraKit.Spring` | `Packages.Spring`, mobile aim/move math | `MovementFramework.Core.MathUtil`, camera rig |
| Network | `MAP1Core.NetRouter`, vehicle packets | `Shared.Remotes`, service-specific remotes | `MovementFramework.Core.Net`, server movement/crafting remotes |
| State/registry | `PlayerStateRegistry` | `PlatformState`, retention/profile services | `MovementFramework.Core.Registry`, `StateMachine` |
| Cleanup | service/controller-local cleanup patterns | controller-local cleanup and connection ownership | `MovementFramework.Core.Janitor` |
| Profiling | `MAP1Perf.Trace`, `PerfClient`, `PerfServer` | preload attributes and service metrics | server/client manager metrics |

## MAP1 patterns

`ReplicatedStorage.MAP1Core.MathKit` exposes frame-rate independent alpha (`1 - exp(-rate * dt)`), lerp, damping, angle wrapping, a spring, a tracker with prediction, and a statistic accumulator. Use this as the reference for vehicle/camera smoothing and prediction rather than using a raw `value += velocity * dt` everywhere.

`MAP1Core.NetRouter` is a compact channel/router pattern with field encoding, hashing, receive/flush, and a `Signal`-backed channel API. `MAP1Driving.Net.VehiclePackets` validates throttle/steer/brake and sends a bounded packet. The important lesson is not the exact binary format: keep packet validation at the edge and keep channel ownership discoverable.

`PlayerStateRegistry` mirrors selected state into player attributes, supports `Get`, `Local`, `Watch`, `WatchAny`, `Snapshot`, `Set`, `Pulse`, `Combat`, and `Reset`, and tracks player lifecycle. This is a useful pattern for UI and camera consumers that need state without requiring every controller to know the server implementation.

MAP1’s simulation is split into focused modules: `VehicleDynamics`, `VehiclePhysics`, `VehicleAuthority`, `Driveable`, `TrafficVisuals`, `Pedestrians`, `ResidentCombat`, `Police`, and `PassengerService`. Keep simulation, authority, visuals, and UI separate in the same way.

## Mini Militia patterns

The shared package layer contains `Signal`, `Spring`, `RBX`, `FrameLoop`, `Remotes`, `UIFit`, `PlatformState`, `MobileAimMath`, `MobileMoveMath`, `LocalAimSnapshot`, and `MuzzleBlock`. These modules show a strong boundary between pure mobile math, platform choice, frame loops, ray/aim safety, and presentation.

The client/server weapon path is spread across `GunClient`, `GunFire`, `GunSkin`, `Grenades`, `LaserAim`, `WeaponPickup`, `Inventory`, and HUD controllers. The lesson for new systems is to keep weapon feel client-side while validating fire, ammo, range, hit result, and ownership server-side.

`PlatformState` decides mobile once at startup from touch/mouse capability, with a Studio touch override. Use one source of truth so GUI, camera, aim, movement, and input do not disagree about platform.

## Survival patterns

`ReplicatedStorage.MovementFramework.Controller` is the movement state owner. It tracks Idle/Walk/Sprint/Crouch/Air/Swim/Seated/Dead/Climb, horizontal/vertical velocity, acceleration, grounded state, ground normal, slope angle/multiplier, and modifiers. It is the only writer of `Humanoid.WalkSpeed` in that framework. This is the right shape for a single authoritative owner of a property.

`MovementFramework.Core.StateMachine`, `Registry`, `Signal`, `Janitor`, `MathUtil`, and `Net` are small composable infrastructure modules. Features such as `BodyLean`, `CameraBob`, `CameraCollision`, `Crouch`, `Landing`, `ShiftLock`, `Sprint`, `VelocityFX`, and `Water` are isolated layers. Follow this feature-folder approach instead of adding a monolithic movement script.

Survival’s server code separates `PlayerManager`, `ResourceManager`, `CraftingServer`, `BoatServer`, `NPCManager`, `ProfileService`, and NPC-specific behavior. NPCs use a shared core plus specialized AI modules (`StandardNPC`, `Bodyguard`, `FinalBoss`, `IslandBoss`, `Piranha`). Shared core plus specialized policy is easier to test than copy/paste.

## Edge validation example

Use this shape at every remote boundary:

```lua
local function validNumber(value, min, max)
    return type(value) == "number" and value == value and value >= min and value <= max
end

local function decodeRequest(player, payload)
    if type(payload) ~= "table" then return nil, "payload" end
    if payload.version ~= 1 then return nil, "version" end
    if not validNumber(payload.clientTime, -5, 10) then return nil, "time" end
    if type(payload.action) ~= "string" or #payload.action > 32 then return nil, "action" end
    return { player = player, action = payload.action, clientTime = payload.clientTime }
end
```

Reject first, then perform permission/ownership/cooldown/range checks, then mutate authoritative state, then replicate a result. Do not trust client-calculated damage, currency, inventory, or hit confirmation.

