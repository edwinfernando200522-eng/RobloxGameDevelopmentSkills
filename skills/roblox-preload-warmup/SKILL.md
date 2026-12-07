---
name: roblox-preload-warmup
description: >
  Build reliable Roblox startup preloading and GPU warm-up pipelines for maps,
  UI, meshes, sounds, animations, catalog images, terrain materials, and
  effects. Use when first-use asset pop-in, animation decode hitching, or
  terrain/material shader stalls must be reduced without blocking startup.
---

# Roblox preload and warm-up

Separate “downloaded” from “decoded” and from “drawn on the GPU.” `ContentProvider:PreloadAsync` can fetch an asset without eliminating the first-use render or animation decode hitch. A professional pipeline reports each stage, retries bounded failures, continues on partial success, and never holds the player behind an infinite wait.

## Pipeline stages

Use this order unless the project has a stronger dependency:

```text
loading UI -> critical map/world -> shared effects and sounds
           -> weapons/items/icons -> animations decode
           -> GPU draw warm-up while the loading cover is opaque
           -> profile/character ready -> reveal
```

Publish monotonic attributes or a shared state object such as `PreloadProgress`, `GameplayAssetsReady`, `PreloadedAssets`, `PreloadFailures`, `PreloadSeconds`, and `TerrainMaterialsWarmed`. Consumers should tolerate missing or failed optional assets.

## Safe downloader

Preload instances of the correct class. For raw image IDs, use temporary `ImageLabel`s; for animations, use `Animation` instances; for sounds, use `Sound` instances. Do not assume a raw string or a `MaterialVariant` instance will make `PreloadAsync` fetch the desired texture.

```lua
local ContentProvider = game:GetService("ContentProvider")

local function preloadWithRetry(name, items, attempts)
    attempts = attempts or 2
    local failures = {}
    for attempt = 1, attempts do
        table.clear(failures)
        local ok, err = pcall(function()
            ContentProvider:PreloadAsync(items, function(item, status)
                if status ~= Enum.AssetFetchStatus.Success then
                    failures[#failures + 1] = item
                end
            end)
        end)
        if ok and #failures == 0 then return true, 0 end
        if attempt < attempts then task.wait(0.3) end
        if not ok and err then warn(name, err) end
    end
    warn(string.format("%s: %d asset(s) failed", name, #failures))
    return false, #failures
end
```

Keep each group bounded. A retry must not duplicate holders or create a permanent object in `Workspace`. Destroy temporary holders after the fetch.

## Grouping and progress

Use named groups and a weighted or average fraction. The audited Mini Militia preloader groups `maps`, `ui`, `guns`, `shared`, `sounds`, `icons`, `sky`, `catalog`, `anims`, `world`, and `gpu`; it publishes the average fraction to a player attribute. Maps run first, while independent later groups can run in deferred workers. GPU warm-up starts only while the loading GUI still covers the scene.

```lua
local progress = {}
local function setGroup(name, fraction)
    progress[name] = math.clamp(fraction, 0, 1)
    local total, count = 0, 0
    for _, value in pairs(progress) do total += value; count += 1 end
    player:SetAttribute("PreloadProgress", count == 0 and 0 or total / count)
end
```

Do not make the progress bar jump backward. If the loading cover hides the scene, use a minimum fill duration so a fast local cache still shows an intentional transition.

## Animation and catalog decode

For animations, preload the `Animation` instances, then create a hidden temporary `Model` with an `AnimationController` and `Animator`, call `LoadAnimation`, allow a short bounded decode window, stop/destroy tracks, and destroy the model. MAP1’s `ArrivalWarmup` uses a small worker pool, a three-second fetch deadline, and a `.55` second animation decode window. This is safer than playing tracks on the real character during loading.

Catalog modules often contain nested `Icon`, `Image`, `Thumbnail`, or `Art` strings. Walk known catalog modules recursively, wrap discovered image IDs in `ImageLabel`s, and deduplicate IDs before preloading. Keep catalog parsing tolerant of malformed optional entries.

## GPU warm-up

After download, first-use rendering can still compile or upload. Warm representative instances in small batches: unique `MeshPart`/`SpecialMesh`/`SurfaceAppearance`, UI images, particle textures, beams, trails, and terrain materials. Parent samples to a controlled temporary container, set them non-collidable/non-query/non-touch, make them almost transparent and shadowless, position them in front of the real camera, render a few frames, then destroy the container. Check that the loading cover is still present before each batch; abort safely if the player has already entered gameplay.

```lua
local function drawSample(material, variant, camera)
    local part = Instance.new("Part")
    part.Anchored = true
    part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
    part.CastShadow = false
    part.Size = Vector3.one * 0.25
    part.Transparency = 0.97
    part.Material = material
    if variant then part.MaterialVariant = variant end
    part.CFrame = camera.CFrame * CFrame.new(0, 0, -5)
    return part
end
```

## Terrain materials

Client scripts may not be able to discover custom MaterialVariant texture properties at runtime. Keep an audited manifest of texture IDs, variant names, and base materials. Preload each texture through an `ImageLabel`, then draw a tiny sample for every custom variant and selected built-in terrain material for several `RenderStepped` frames. Set ready/warmed attributes and log failures without blocking the game.

## Loading controller and failure policy

Use a deadline and a state machine: `Preparing`, `Fetching`, `Decoding`, `Warming`, `Ready`, `Partial`, `Timeout`, `Skipped`. Required groups may delay reveal until a deadline; optional groups continue in the background. Never wait forever for `game.Loaded`, a character, a fetch callback, or a render frame. Disconnect listeners and destroy samples on skip, timeout, respawn, and success.

Read `references/preload-patterns.md` for the audited implementations across all three places.
