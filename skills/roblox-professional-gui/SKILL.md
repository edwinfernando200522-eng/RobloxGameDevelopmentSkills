---
name: roblox-professional-gui
description: >
  Design, audit, and implement polished Roblox interfaces with responsive
  design-space scaling, safe-area handling, image and viewport assets,
  constraints, layered styling, animation, loading screens, and desktop/mobile
  verification. Use when a GUI must look authored and adapt across devices.
---

# Roblox professional GUI

Build the UI as a responsive composition, not a pile of fixed pixels. Inspect every `ScreenGui` and descendant in the target `StarterGui`/`ReplicatedFirst` tree, including `LocalScript`s, constraints, images, viewport models, gradients, strokes, shadows, visibility, z-order, and layout objects. Preserve the project's existing design language when extending it.

## Design-space rule

Choose an authored design resolution, then scale the root with `UIScale`. Use scale-based placement for major regions and offsets only for controlled internal padding, text, and icons. Keep a root container's size inverse to the scale when the children were authored in design pixels:

```lua
local BASE = Vector2.new(1920, 1080)
local function fit(viewport)
    return math.clamp(math.min(viewport.X / BASE.X, viewport.Y / BASE.Y), 0.30, 1.25)
end

local function apply(root, uiScale, viewport)
    local scale = fit(viewport)
    uiScale.Scale = scale
    root.Size = UDim2.fromScale(1 / scale, 1 / scale)
end
```

If the UI is authored at a fixed viewport width, use a width-fit calculation for the top HUD and clamp it. The inspected Mini Militia HUD combines a base scale with a calculated top-row width fit, then switches compact/mobile placements at narrow widths. Do not copy constants blindly; measure the actual authored children.

## Safe areas and layout

Use `ScreenInsets`/`IgnoreGuiInset` intentionally. Keep touch targets away from notches, home indicators, and Roblox top bars. Prefer `UIListLayout`, `UIGridLayout`, `UIPadding`, `UIAspectRatioConstraint`, `UISizeConstraint`, and `AutomaticSize` for repeated content. Use `AnchorPoint` and scale positions for major anchors. Avoid mixing a layout object with manual `Position` writes on the same children unless the ownership is documented.

```lua
local camera = workspace.CurrentCamera
local function layout()
    local viewport = camera.ViewportSize
    local narrow = viewport.X < viewport.Y or viewport.X < 900
    panel.Position = narrow and UDim2.fromScale(0, 0.44) or UDim2.fromScale(0, 0)
    panel.Size = narrow and UDim2.fromScale(1, 0.56) or UDim2.fromScale(0.37, 1)
    caption.Visible = not narrow
end
camera:GetPropertyChangedSignal("ViewportSize"):Connect(layout)
layout()
```

For `ScrollingFrame`, set `CanvasSize`/`AutomaticCanvasSize` deliberately, avoid unbounded child growth, and test keyboard/gamepad scrolling as well as touch.

## Visual hierarchy

Use a small palette and repeat it consistently. A polished Roblox HUD often uses:

- a `UIGradient` for depth or status color;
- `UIStroke` for a crisp edge at the current scale;
- `UICorner` for a deliberate shape language;
- a shadow object or low-alpha backing layer;
- an image or `ViewportFrame` focal object;
- a `CanvasGroup`/`UIScale` for reveal and pop animation.

Set `Image`/`Texture` IDs on the right instance type. For raw catalog image IDs, wrap them in temporary `ImageLabel`s when preloading so `ContentProvider` knows the asset class. For 3D item previews, use a `ViewportFrame` with an isolated `WorldModel`, a controlled camera, ambient/light direction, and a fallback image if the model is unavailable.

## Motion and state

Animate state transitions, not every property every frame. Centralize tweens and cancel/reuse them on repeated state changes. Make hidden templates `Visible=false` and clone them into a managed container. Do not let a UI animation own gameplay state; the controller should derive presentation from a model or attributes.

```lua
local TweenService = game:GetService("TweenService")
local function reveal(group, scale)
    group.Visible = true
    group.GroupTransparency = 1
    scale.Scale = 0.92
    local info = TweenInfo.new(0.22, Enum.EasingStyle.Quint, Enum.EasingDirection.Out)
    TweenService:Create(group, info, { GroupTransparency = 0 }):Play()
    TweenService:Create(scale, info, { Scale = 1 }):Play()
end
```

For timers and reload progress, derive progress from synchronized server timestamps and render locally. For health/ammo bars, tween the visual fill while keeping the authoritative value separate. Add warning blink/jitter only after the threshold is crossed and clean up the loop when the panel hides.

## Loading screens

Keep the loading GUI independent of gameplay controllers. Clone it from `ReplicatedFirst`, remove the default loading screen, preload the loading UI itself, bind its design-space layout to `ViewportSize`, and expose a monotonic progress value. Use phases such as prepare, asset preload, profile/character ready, and final reveal. Always include a timeout, a skip affordance where appropriate, partial-failure messaging, and cleanup.

Use art as a cover layer and HUD as a fixed design layer. The audited Mini Militia loader uses a 1536x1024 stage cover and a 1280x720 HUD scale clamped to the viewport height; it hides or rearranges side pieces on narrow screens.

## GUI audit checklist

- [ ] Every `ScreenGui` has intentional `Enabled`, `ResetOnSpawn`, `DisplayOrder`, `IgnoreGuiInset`, and safe-area settings.
- [ ] Every major `GuiObject` has a clear anchor/scale owner.
- [ ] Text remains readable at the smallest supported viewport; use `UITextSizeConstraint` or controlled scaling.
- [ ] Images have valid IDs, intended `ScaleType`, and a fallback where the asset can fail.
- [ ] Repeated content uses a layout object and bounded canvas.
- [ ] Touch targets are large enough and do not overlap critical controls.
- [ ] Animations are cancellable and do not leak connections or loops.
- [ ] GUI is inspected in Play mode at desktop, portrait, landscape, and safe-area variants.

Read `references/gui-patterns.md` for the inspected Mini Militia hierarchy and formulas.
