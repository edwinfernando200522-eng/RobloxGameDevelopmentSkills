---
name: roblox-game-build
description: >
  Build, inspect, test, and verify Roblox games through a connected Roblox Studio
  session. Use for gameplay, scripting, UI, map changes, terrain integration,
  asset integration, and Play mode verification. Do not use for purely conceptual
  Roblox advice that does not involve inspecting or changing a place.
---

# Roblox game build

Use the connected Roblox Studio environment as the source of truth for the place. Inspect before editing, make the smallest scoped change that satisfies the request, test the actual entry point, and report what was verified.

## Operating rules

1. Identify the active Studio place by name and place ID before making changes. If multiple places are open, ask or inspect enough to select the correct one.
2. Read the relevant hierarchy, scripts, assets, and existing gameplay flow before changing them. Preserve unrelated user work.
3. Detect available capabilities before using them. Tool names from a reference file are not proof that a tool is connected.
4. Prefer staging folders, copies, or reversible edits for generated assets and large structural changes.
5. Do not publish, upload assets, overwrite hand-edited terrain, or make unrelated configuration changes unless the user authorizes that action.

## Build and test loop

- Define the requested behavior and affected systems.
- Inspect current state and identify dependencies.
- Implement through the project's normal entry points and conventions.
- Run the smallest meaningful test in Play mode or the connected test surface.
- Check server state and client-visible behavior when networking is involved.
- Test reset, respawn, and multiple players when the feature depends on them.
- Check Output/errors, collision, scale, pivots, walkability, UI display size, and performance where relevant.
- Save only when authorized or when saving is an explicit part of the request. Never publish by default.

## Connected Studio call sequence

When the Roblox Studio MCP is available, use the exact call names and argument contracts in `references/studio-capabilities.md`. The normal inspection sequence is:

```text
mcp__Roblox_Studio__list_roblox_studios({})
mcp__Roblox_Studio__get_studio_state({studio_id})
mcp__Roblox_Studio__search_game_tree({studio_id, datamodel_type: "Edit", path: "Workspace"})
mcp__Roblox_Studio__inspect_instance({studio_id, path: "Workspace.SomeModel"})
```

Use `mcp__Roblox_Studio__execute_luau` only after selecting the correct `studio_id` and `datamodel_type`. Use `mcp__Roblox_Studio__start_stop_play` for Play mode, `mcp__Roblox_Studio__screen_capture` for visual checks, and `mcp__Roblox_Studio__save_place` only when saving is authorized. Never invent a successful tool result.

## Route to specialized skills

- For an image-conditioned or custom mesh, read `../roblox-reference-mesh/SKILL.md`.
- For character, NPC, boss, or combat animation, read `../roblox-character-animation/SKILL.md`.
- For procedural island or large terrain work, read `../roblox-terrain-builder/SKILL.md`.
- Read `references/testing-matrix.md` when the request has several interacting systems.
- Read `references/studio-capabilities.md` before using the Studio MCP.

## Handoff

Report the place identified, files/instances changed, tests actually run, screenshots or measurements taken, save status, and remaining limitations. Do not claim visual or gameplay verification that was not performed.

