---
name: roblox-camera-framework
description: >
  Build or audit Roblox camera systems with ordered render-step layers,
  reversible offsets, collision resolution, springs, lock-on, vehicle views,
  shift lock, bob, lean, recoil, and desktop/mobile input. Use when a camera
  must compose safely with Roblox's default camera and multiple features.
---

# Roblox camera framework

Treat the camera as a composition pipeline. The most important invariant is that a feature must not accumulate its own offset on top of the previous frame. Before adding an effect, inspect which script owns `CurrentCamera`, which render priorities are bound, whether a project camera rig already exists, and how input/platform state is represented.

## Composition model

Use one camera rig with ordered layers. A layer receives `dt` and returns an offset `CFrame`; a postprocessor receives the composed camera `CFrame`. Keep the default Roblox camera in control of position/orientation whenever possible, and apply reversible presentation offsets around it.

```lua
local RunService = game:GetService("RunService")
local camera = workspace.CurrentCamera
local layers = {}
local lastOffset = CFrame.identity

local function addLayer(name, order, fn)
    layers[#layers + 1] = { name = name, order = order, fn = fn }
    table.sort(layers, function(a, b) return a.order < b.order end)
end

local function stripPrevious()
    camera.CFrame = camera.CFrame * lastOffset:Inverse()
end

local function apply(dt)
    local before = camera.CFrame
    local result = before
    for _, layer in ipairs(layers) do
        local offset = layer.fn(dt)
        if typeof(offset) == "CFrame" then result *= offset end
    end
    camera.CFrame = result
    lastOffset = before:Inverse() * result
end

RunService:BindToRenderStep("CameraRigPre", Enum.RenderPriority.Camera.Value - 1, stripPrevious)
RunService:BindToRenderStep("CameraRig", Enum.RenderPriority.Camera.Value + 2, apply)
```

The Survival place uses this exact idea: strip the previous offset before Roblox's camera update, then apply ordered layers after it. Its `CameraRig` also supports postprocessors, which are useful for collision after bob/lean or for a final roll clamp. On `Destroy`, strip the last offset once, unbind both steps, and destroy all feature connections.

## Collision resolution

Resolve collision from the camera focus toward the desired camera position. Prefer a spherecast for radius; fall back to a raycast if the API or project compatibility requires it. Exclude the character and ignore humanoid models only with a bounded loop. Snap inward immediately and damp release outward to avoid camera tunneling and jitter.

```lua
local function resolve(origin, desired, radius, params, distance, releaseRate, dt)
    local direction = desired - origin
    local length = direction.Magnitude
    if length < 1e-4 then return desired, distance end
    local hit = workspace.Spherecast(origin, radius, direction, params)
    local target = hit and math.max(0, hit.Distance - 0.08) or length
    local nextDistance = target < distance and target
        or distance + (target - distance) * (1 - math.exp(-releaseRate * dt))
    return origin + direction.Unit * nextDistance, nextDistance
end
```

Do not use a camera collision ray that can hit the player's own accessories, transparent helper parts, or an NPC that should be ignored. Refresh the exclude list on character replacement.

## Layer responsibilities

Keep layers small and independent. A typical order is:

```text
base/default camera
  -> target/lock-on aim
  -> vehicle or seat framing
  -> recoil/weapon kick
  -> bob/landing/velocity sway
  -> body lean/strafe roll
  -> collision postprocess
  -> clamp/final camera presentation
```

Use spring state for transient effects and never allocate a new spring each frame. Drive bob from a stable gait phase or distance travelled, not from `tick()` noise. Apply mobile aim assist as an input/targeting layer, not as a hidden mutation of the camera's own state.

## Spring and angle helpers

```lua
local function wrapAngle(radians)
    return (radians + math.pi) % (2 * math.pi) - math.pi
end

local function dampAngle(current, target, rate, dt)
    local delta = wrapAngle(target - current)
    return current + delta * (1 - math.exp(-rate * dt))
end

local function springStep(position, velocity, target, frequency, damping, dt)
    local omega = 2 * math.pi * frequency
    local acceleration = (target - position) * omega * omega - velocity * (2 * damping * omega)
    velocity += acceleration * dt
    position += velocity * dt
    return position, velocity
end
```

Use a proven project spring when it already exists. MAP1's `MAP1CameraKit.Spring` exposes target, position, velocity, frequency, damping, impulse, reset, and update operations; do not silently substitute a different spring response in a live feature.

## Input, platform, and camera mode changes

Inspect existing input ownership before binding `UserInputService` directly. If the place has an input action system, register camera actions there. For mobile, respect the project's one-time platform decision and use touch-safe regions, larger controls, and a camera sensitivity curve that does not depend on raw pixel distance. For desktop, support mouse delta and gamepad without making the camera jump when focus changes.

On mode transitions:

1. stop or reset mode-specific springs;
2. clear stale target/player references;
3. rebuild collision exclusions if the character changed;
4. preserve the default camera subject/type unless the mode owns them;
5. release ownership on death, seat exit, respawn, and `Destroy`.

## Verification

Test in Play mode, not only Edit mode. Verify first frame, respawn, zoom, narrow portrait, landscape, touch drag, gamepad, vehicle entry/exit, shift lock, walls, transparent parts, moving platforms, and streamed-in geometry. Capture screenshots at representative aspect ratios and inspect console warnings. A camera change is not complete until it has no accumulating offset after several hundred frames.

Read `references/camera-patterns.md` for the audited Survival, MAP1, and Mini Militia patterns.
