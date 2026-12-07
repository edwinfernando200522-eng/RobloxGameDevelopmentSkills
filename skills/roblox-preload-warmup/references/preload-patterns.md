# Audited preload and warm-up patterns

## Mini Militia GunAssetPreloader

`StarterPlayerScripts.GunAssetPreloader` groups work as `maps`, `ui`, `guns`, `shared`, `sounds`, `icons`, `sky`, `catalog`, `anims`, `world`, and `gpu`. It collects preloadable classes including `Decal`, `Texture`, `ImageLabel`, `ImageButton`, `MeshPart`, `SpecialMesh`, `FileMesh`, `Sound`, `Animation`, `ParticleEmitter`, `Beam`, `Trail`, `SurfaceAppearance`, clothing, and `UnionOperation`.

Important details audited:

1. Group fractions are averaged and written to the player’s `PreloadProgress` attribute.
2. Maps are fetched first from `ReplicatedStorage.MapAssetCache`.
3. Guns, shared assets, sounds, icons, sky, catalog IDs, UI, animations, and world assets follow in bounded/deferred work.
4. Raw icon and sky IDs are wrapped in `ImageLabel`s because raw IDs can lose asset type.
5. Catalog modules are recursively walked for `Icon`, `Image`, `Thumbnail`, and `Art` IDs.
6. Animation instances are decoded through a hidden `Model` + `AnimationController` + `Animator`, then tracks and the model are destroyed.
7. Failed groups retry the original instances up to two attempts and publish failure attributes.
8. GPU warm-up samples Beam/Trail/Particle, unique meshes/textures, and UI images in small batches while the opaque `GameLoadingGui` still covers the scene.
9. A current-gun safety net remains in HUD/pickup controllers for assets introduced after the initial scan.

## MAP1 ArrivalWarmup and CoastalArrival

`ReplicatedFirst.ArrivalWarmup` takes a manifest, uses at most two workers, checks fetch status, gives each item a three-second deadline, counts failures, and decodes animations with a temporary `AnimationController` for up to `.55` seconds. `CoastalArrival` maps world-loaded, asset fraction, spawn readiness, and decode completion into a smoothed progress bar. It supports skip, a two-to-thirty-second timeout range, partial result attributes, and a reveal transition.

## Survival terrain warm-up

`ReplicatedFirst.PreloadTerrainMaterials` documents why its manifest is hard-coded: client scripts cannot discover MaterialVariant texture properties. It creates unparented `ImageLabel`s for color/normal/roughness/metalness IDs, retries `PreloadAsync` once, destroys holders, then creates nearly transparent, non-collidable, non-query, non-touch, shadowless 0.25-stud parts for custom variants and selected built-in materials. It places them five studs in front of the current camera for five render frames, destroys the holder, and writes `TerrainMaterialsReady` and `TerrainMaterialsWarmed` attributes. It waits for the real camera/character but caps the character wait at ten seconds.

## Failure and ownership rules

- never make optional assets a permanent loading blocker;
- use deadlines around fetch and decode callbacks;
- keep progress monotonic;
- destroy temporary `ImageLabel`, `Model`, `Part`, and `Folder` holders;
- abort GPU batches if the loading cover is gone;
- expose failures for diagnostics without printing every asset every frame;
- re-preload late-bound critical assets with a small safety net;
- validate that the warm-up cannot collide, query, touch, or cast shadows.

