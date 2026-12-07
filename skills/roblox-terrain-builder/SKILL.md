---
name: roblox-terrain-builder
description: >
  Build, extend, or verify large procedural Roblox terrain such as fantasy
  islands, cliffs, mesas, paths, caves, rivers, and sea stacks through a
  connected Studio workflow. Use for terrain implementation or terrain
  inspection; do not use for unrelated map scripting or prop placement.
---

# Roblox procedural terrain builder

Terrain is high-impact and often hand-edited. Inspect first, calculate bounds, and protect existing work before writing voxels.

## Required workflow

1. Identify the target place by name and place ID. Read the project profile if one exists, then inspect existing terrain, generators, lighting constraints, and protected regions.
2. Establish the new island's world bounds and chunk range. Prove that the range does not overlap existing islands or protected hand edits before writing.
3. Design the walkable experience before the noise function: connected high points, valley paths, climbable transitions, readable coastlines, caves/arches with entrances, and a material/slope strategy.
4. Generate through a versioned ModuleScript or bounded `mcp__Roblox_Studio__execute_luau` calls with `datamodel_type: "Edit"`. Yield between chunks or other heavy operations. Keep a dry-run or inspection path available.
5. Write terrain only inside approved bounds. Do not rerun a generator over an area the user has marked finished or protected.
6. Verify with a high 3/4 view and a low view, plus raycast/voxel measurements for height bands, walkability, slopes, materials, water, cave openings, paths, and chunk seams.
7. Remove temporary markers only after verification, save only when authorized, and never publish by default.

## Safety invariants

- Never infer that a rough dimension is an exact specification; prioritize the reference and player exploration.
- Never overwrite a user's hand edits merely to make the procedural output uniform.
- Never add props when the request is terrain-only.
- Never claim the terrain matches a reference without comparable screenshots or measurements.
- Keep generator code separate from this instruction file and version it.

Read `references/terrain-quality.md` for chunking, height-field, material, and verification guidance. Read `../roblox-game-build/references/studio-capabilities.md` for `list_roblox_studios`, `execute_luau`, `screen_capture`, and `save_place` call details. Read a project profile only when the user has supplied one for the active place.
Use `scripts/island_terrain_generator.luau` as the full implementation example. It preserves the original voxel, island-field, river, cave, arch, spire, and chunk-building functions; adapt its config and bounds instead of running its example coordinates blindly.

