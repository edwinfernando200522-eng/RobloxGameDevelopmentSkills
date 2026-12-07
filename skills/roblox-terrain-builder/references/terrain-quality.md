# Terrain quality and implementation reference

## Height-field ingredients

Use a deterministic seed and separate fields for broad island lobes, ridged peaks, smaller rolling knolls, paths, rivers, lagoons, caves, and sea stacks. Blend fields with smooth transitions. Keep valleys above the intended water/pond level unless a water feature is intentional.

## Player-facing targets

- Connect major high points with paths or climbable ramps.
- Make valley routes wide enough for the intended player count.
- Use steep cliffs selectively and provide readable approaches to important plateaus.
- Keep caves and arches as actual openings, not only dark surface decals.
- Use material changes to communicate shore, ground, rock, path, snow, mud, and water.

## Chunk safety

- Compute exact world bounds before writing.
- Write at a fixed, documented voxel resolution.
- Process bounded chunks and yield between heavy operations.
- Log written chunks, elapsed time, seed, generator version, and any skipped protected ranges.
- Make repeated execution idempotent or require an explicit overwrite mode.

## Verification measurements

Sample terrain height and normals with raycasts. For large regions, scan voxel materials and occupancy. Report walkable/steep/cliff shares, material shares, maximum height, path continuity, water level, cave entrances, and any untested areas. Use screenshots for visual comparison and state the camera conditions.

