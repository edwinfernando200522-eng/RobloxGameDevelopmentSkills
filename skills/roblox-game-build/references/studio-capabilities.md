# Roblox Studio capability reference

These are the concrete calls exposed by the connected Roblox Studio MCP used by this skill package. A different client may display shorter names, so verify the live schema before calling. Every Studio operation requires the selected `studio_id` unless its schema says otherwise.

## Inspect and test

```text
mcp__Roblox_Studio__list_roblox_studios({})
mcp__Roblox_Studio__get_studio_state({studio_id})
mcp__Roblox_Studio__search_game_tree({
  studio_id,
  datamodel_type: "Edit",
  path: "Workspace",
  max_depth: 4
})
mcp__Roblox_Studio__inspect_instance({
  studio_id,
  path: "Workspace.TargetModel"
})
mcp__Roblox_Studio__script_grep({
  studio_id,
  query: "TargetModel"
})
mcp__Roblox_Studio__screen_capture({
  studio_id,
  capture_id: "ScreenCapture_1",
  camera_position: [0, 100, 160],
  look_at_position: [0, 40, 0]
})
```

Use `datamodel_type: "Edit"` while editing. During a playtest use `"Client"` for what the player sees and `"Server"` for server state. `search_game_tree` rejects Edit mode while Studio is playing. Use `mcp__Roblox_Studio__start_stop_play({studio_id, is_start: true|false})` to change play state.

## Luau execution

```text
mcp__Roblox_Studio__execute_luau({
  studio_id,
  datamodel_type: "Edit",
  code: "print(workspace:GetFullName())"
})
```

Luau runs on Studio's main thread. Split terrain generation, bulk instance work, and large animation insertion into logical chunks. Yield between chunks with `task.wait()`. Keep calls small; if parsing or the connection fails, bisect the call and retry. Do not build a huge container outside the DataModel and parent it all at once because the parent operation can still freeze Studio.

## Mesh generation

The direct MCP call is `mcp__Roblox_Studio__generate_mesh`. It accepts a text prompt, a reference-image URI, or both according to the live schema:

```text
mcp__Roblox_Studio__generate_mesh({
  studio_id,
  textPrompt: "a stylized wooden treasure chest with metal bands",
  hintImage: "IMAGEID_123",
  size: {x: 8, y: 6, z: 5},
  maxTriangles: 5000,
  segmentation: "explicit",
  partNames: "body, lid, left hinge, right hinge"
})
```

Rules for the parameters:

- `textPrompt` and `hintImage` must not both be invented; pass the user's prompt/image or omit either one.
- `hintImage` is an `IMAGEID_<id>` URI from an attachment or `mcp__Roblox_Studio__store_image`.
- `maxTriangles` is between 12 and 20,000 for this connector.
- Use `segmentation: "none"` for one piece, `"auto"` when the user did not specify parts, and `"explicit"` only with named `partNames` (maximum eight).
- `async: true` returns a job ID; call `mcp__Roblox_Studio__wait_job_finished` only when the result is needed before continuing.

For a local image:

```text
mcp__Roblox_Studio__store_image({studio_id, filePath: "C:\\path\\reference.png"})
// pass the returned IMAGEID_<id> as hintImage to generate_mesh
```

The Studio Assistant UI equivalent is `/generate_mesh`. Its UI may expose image/text limitations differently from the MCP schema; follow the live surface rather than claiming a mode the surface did not support. The generated result still requires viewport inspection and collision/pivot checks.

## Terrain and saving

Common calls from the terrain skill are:

```text
mcp__Roblox_Studio__screen_capture({studio_id, capture_id: "TerrainHigh", camera_position: [1100, 520, 1100], look_at_position: [0, 80, 0]})
mcp__Roblox_Studio__execute_luau({studio_id, datamodel_type: "Edit", code: "-- bounded terrain chunk"})
mcp__Roblox_Studio__save_place({studio_id, notes: "Terrain verification"})
```

`save_place` saves the open place but never publishes it. Report the returned save status/version. If Studio returns `NeedsUserAction`, relay that exact requirement to the user.

## Optional integrations

Blender, image-generation, audio, asset-upload, device-simulation, scene-analysis, and performance tools are optional integrations. Names such as `rbx-import-asset`, `rbx-permissions`, `rbx-open-cloud-usage`, `rbx-device-simulator-lua`, `rbx-scene-analysis`, `rbx-perf-profiling`, `imagegen`, and ElevenLabs are capability hints from the original workflow, not guaranteed calls. Check availability first and never pretend an unavailable integration ran.

