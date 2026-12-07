# Roblox Game Development Skills

Portable Agent Skills for building and verifying Roblox games through a connected Roblox Studio workflow.

## Included skills

- `roblox-game-build`: inspect, implement, playtest, and verify general Roblox game changes.
- `roblox-reference-mesh`: generate and integrate meshes from reference images.
- `roblox-character-animation`: author and verify R15 character, NPC, and boss animation sets.
- `roblox-terrain-builder`: build and verify procedural fantasy-island terrain without overwriting protected work.

The canonical skills live under `skills/`. The `.agents/skills/` and `.claude/skills/` folders contain discovery wrappers for Codex and Claude Code.

The long-form implementation examples are kept in `skills/roblox-character-animation/scripts/dense_animation_engine.luau` and `skills/roblox-terrain-builder/scripts/island_terrain_generator.luau`. They are reference implementations, not permission to mutate a live place without inspection and authorization.

## Use with Codex

Open or clone this repository as the project. Codex discovers repository skills from `.agents/skills/`. Ask naturally for a Roblox task, or invoke a skill explicitly when supported:

```text
Use the roblox-terrain-builder skill to inspect the current Studio place before adding the new island.
```

## Use with Claude Code

Run Claude Code from the repository. Claude Code discovers skills from `.claude/skills/`. Use `/roblox-game-build`, `/roblox-reference-mesh`, `/roblox-character-animation`, or `/roblox-terrain-builder` when you want explicit routing.

## Use with Claude Projects or ChatGPT

Upload the individual skill folders as skills where the product supports Agent Skills. A GitHub URL can provide source files through an authorized connector, but pasting the URL alone does not guarantee automatic skill installation or execution. If using project knowledge instead, upload the relevant `SKILL.md` and reference files together.

## Important capability rule

These skills describe workflows; they do not create Roblox Studio access. The agent must detect which Studio/MCP, scripting, screenshot, playtest, asset, or external-service capabilities are actually connected. If a capability is unavailable, it must say so and use a safe supported fallback rather than pretending the action happened.

## Project-specific settings

Copy `project-profiles/template.md` to a project-specific profile and fill it with place IDs, protected regions, module names, reference images, and approved conventions. Do not put private credentials or broad personal preferences into a reusable skill.

## Validation

Run the repository validator from PowerShell:

```powershell
.\scripts\validate-roblox-skills.ps1
```

