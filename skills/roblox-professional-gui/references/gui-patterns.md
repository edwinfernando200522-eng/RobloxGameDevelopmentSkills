# Audited professional GUI patterns

## Mini Militia hierarchy audited

`StarterGui` contains `DamageIndicatorGui`, `DeathScoreboardGui`, `InventoryWindow`, `KillFeedGui`, `KillTokenCounter`, `LobbyHud`, `MapVoteGui`, `MiniMilitiaHUD`, `RewardsWindow`, `Spinner`, `StoreWindow`, `TradePlayerList`, `TradeWindow`, `WarzoneLoadingGui`, and `WeaponPickupPrompt`. `ReplicatedFirst` contains `GameLoadingGui`, `LoadingScreenFx`, and `LoadingScreen`.

The property crawl covered every descendant instance in those ScreenGuis. Representative findings:

- `MiniMilitiaHUD` is `DisplayOrder=80`, `IgnoreGuiInset=true`, uses a root `UIScale`, layered `UIStroke`/`UIGradient`/`UICorner` styling, `UIShadow`, `CanvasGroup` reload animation, and a `ViewportFrame`/`WorldModel` weapon preview.
- `WeaponPickupPrompt` is a high-display-order overlay with a constrained prompt panel, image buttons, a viewport preview, an eyebrow/title/ammo hierarchy, and a scale controller.
- `KillFeedGui` uses hidden template labels with text constraints, stroke, and a managed feed container.
- `KillTokenCounter` is a right-anchored chip with image icon, gradient/stroke/shadow treatment, and a dedicated `UIScale`.
- `LobbyHud` uses image buttons with rounded corners, shadow, and scale styling.
- `DamageIndicatorGui` uses a full-screen image overlay and an aspect constraint.

These are patterns to reproduce intentionally: a small number of visual primitives, explicit display order, owned controllers, and responsive scaling.

## Loading screen layout

`ReplicatedFirst.LoadingScreenFx` defines a stage authored at 1536x1024 and a HUD authored at 1280x720. The stage uses a cover calculation based on `max(viewport.X, viewport.Y * 1536 / 1024)`. The HUD uses `clamp(viewport.Y / 720, 0.4, 2)`, then sizes the authored HUD to `viewport / scale`. Its helper library includes tween, float, float-scene, Ken Burns, flicker, muzzle, tracer, embers, shine, draw-in, stripes, dots, progress bar, brush wipe, and player-count text effects.

`LoadingScreen` clones `GameLoadingGui` into `PlayerGui`, removes the default loading screen, preloads the GUI, binds layout to `ViewportSize`, hides side pieces at narrow design widths, and runs prepare/gear-up/get-ready phases. It uses a minimum visual duration, a timeout, a skip-after delay, and a monotonic progress bar.

## HUD scaling formula

The audited HUD controller combines:

```lua
local baseScale = math.min(viewport.X / BASE_WIDTH, viewport.Y / BASE_HEIGHT)
local topHudWidthAtFullScale = 92 + 260 + (222 * 0.75) + (366 * 0.7) + 110
local fitTopScale = (viewport.X - 18) / topHudWidthAtFullScale
local targetScale = math.clamp(math.min(baseScale, fitTopScale), 0.30, 1)
hudScale.Scale = targetScale
root.Size = UDim2.fromScale(1 / targetScale, 1 / targetScale)
```

It also derives compact alpha from viewport width, uses `PlatformState.IsMobile`, places status/timer/weapon/reload panels per mode, and preloads a weapon image before revealing it. This is a good example of measuring the authored row instead of trusting one aspect ratio.

## GUI audit code shape

When auditing a new place, safely read class-specific properties with `pcall`; properties are not uniform across `UIListLayout`, `UIGridLayout`, `GuiObject`, and media classes. Record the complete tree and then inspect Play-mode `AbsoluteSize`/safe area because Edit mode cannot prove `PlayerGui` runtime layout.

