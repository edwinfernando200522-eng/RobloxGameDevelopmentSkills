---
name: roblox-reference-mesh
description: >
  Generate, refine, and integrate a Roblox mesh or segmented model from a
  user-provided reference image, then inspect its silhouette, scale, materials,
  collision, pivot, and placement in Studio. Do not use for ordinary primitive
  modeling or concept-only image generation.
---

# Roblox reference-image mesh

The deliverable is an inspected Roblox mesh/model in the intended Studio place, not only a prompt or an unverified primitive approximation.

## Workflow

1. Confirm the target place, selected object/bounding Part, reference image, intended use, approximate size, and whether the object is static or articulated.
2. Inspect the reference for silhouette, proportions, visible materials, color blocks, recognizable details, and ambiguity caused by the viewing angle.
3. Use `mcp__Roblox_Studio__generate_mesh` when the Roblox Studio MCP is available; read `../roblox-game-build/references/studio-capabilities.md` for the current argument names and examples. The Studio Assistant equivalent is `/generate_mesh`. Respect the live surface's image/text contract and do not claim a mode that was not used.
4. Use a separate staging location and a clear generated-asset name. If segmentation is available, choose part boundaries that support materials, scripting, or movement.
5. Inspect the actual result from front, side, rear, and top/3-quarter views. Check holes, melted geometry, seams, unwanted background geometry, orientation, scale, pivot, materials, triangle cost, texture cost, and collision.
6. Iterate only on observed defects. For articulated objects, use multiple parts with verified pivots; a single static mesh cannot supply independent limb animation.
7. Integrate only after inspection. Remove failed duplicates, check the scene in context, check Output, and save only when authorized. Never publish by default.

## Fallback behavior

If native generation or the required asset permission is unavailable, report the exact limitation. Do not silently describe a primitive assembly as a generated mesh. A user-approved substitute may be built, but it must be labeled as a substitute.

Read `references/mesh-quality.md` for the inspection checklist and Roblox-specific generation notes.

