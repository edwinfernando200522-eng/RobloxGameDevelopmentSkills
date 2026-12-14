# Roblox Game Development Skills

Portable Agent Skills for building and verifying Roblox games through a connected Roblox Studio workflow.

## Important: read the complete bundle

This README is only a summary and routing page. It is not the complete skill source. When this repository is attached or opened for a Roblox task, read [`REPOSITORY_READ_ORDER.md`](REPOSITORY_READ_ORDER.md), [`skill-manifest.json`](skill-manifest.json), every canonical `skills/**/SKILL.md`, every linked reference, and every example script before claiming that the repository was inspected. Codex should follow [`AGENTS.md`](AGENTS.md); Claude should follow [`CLAUDE.md`](CLAUDE.md). A URL-only connector that exposes only the README has not provided enough access for a full audit.

## Included skills

- `roblox-game-build`: inspect, implement, playtest, and verify general Roblox game changes.
- `roblox-reference-mesh`: generate and integrate meshes from reference images.
- `roblox-character-animation`: author and verify R15 character, NPC, and boss animation sets.
- `roblox-terrain-builder`: build and verify procedural fantasy-island terrain without overwriting protected work.
- `roblox-advanced-scripting`: audit and build production Luau systems with framework, networking, prediction, math, signals, and cleanup patterns.
- `roblox-camera-framework`: compose reversible camera layers with collision, springs, lock-on, vehicle views, and mobile/desktop input.
- `roblox-professional-gui`: build responsive, authored interfaces with safe areas, constraints, asset previews, animation, and loading screens.
- `roblox-preload-warmup`: preload, decode, and GPU-warm maps, UI, animations, effects, and terrain materials with bounded retries and timeouts.

### Advanced skills (expert tier)

Start with `ADVANCED_SKILLS_INDEX.md` and `skills/roblox-pro-operating-system/SKILL.md`; they govern every task.

- `roblox-pro-operating-system`: boot sequence, ten professional rules, routing, report template, definition of done.
- `roblox-proof-pipeline`: prove Luau before Studio (build, pure specs, type gate), Rojo traps, repro-loop-first debugging.
- `roblox-combat-engine`: moves as data, server-validated hit windows, latency and hit-stop compensation, game feel, cast/flip/hit contracts.
- `roblox-data-and-purchases`: session-locked saves, exactly-once receipt ledger, safe economy grants.
- `roblox-security-hardening`: remote validation order, network ownership, text filtering, third-party asset quarantine.
- `roblox-performance-engineering`: measure-first loop in milliseconds, budgets, ordered fixes, leak hunting.
- `roblox-npc-ai-bots`: decision models, pathfinding with stuck handling, perception hysteresis, budgets, crowds, bots.
- `roblox-animation-director`: FK authoring, timing numbers, readability checks, smear frames, loop and contact quality.
- `roblox-procedural-character-pipeline`: code-built rigged characters and clips, GLB + KeyframeSequence export (Elemental Fighters source included).
- `roblox-cinematic-cutscenes`: film grammar with Roblox FOV numbers, anime impact timing, camera hand-off.
- `roblox-live-game-health`: instrumented funnels, pace simulation, honest health checks, tune loop.

Validate with: `python scripts/validate_advanced_skills.py`

The canonical skills live under `skills/`. The `.agents/skills/` and `.claude/skills/` folders contain discovery wrappers for Codex and Claude Code.

The long-form implementation examples are kept in `skills/roblox-character-animation/scripts/dense_animation_engine.luau` and `skills/roblox-terrain-builder/scripts/island_terrain_generator.luau`. They are reference implementations, not permission to mutate a live place without inspection and authorization.

## Use with Codex

Open or clone this repository as the project. Codex discovers repository skills from `.agents/skills/`. Ask naturally for a Roblox task, or invoke a skill explicitly when supported:

```text
Use the roblox-terrain-builder skill to inspect the current Studio place before adding the new island.
```

## Use with Claude Code

Run Claude Code from the repository. Claude Code discovers skills from `.claude/skills/`. Use `/roblox-game-build`, `/roblox-reference-mesh`, `/roblox-character-animation`, `/roblox-terrain-builder`, `/roblox-advanced-scripting`, `/roblox-camera-framework`, `/roblox-professional-gui`, or `/roblox-preload-warmup` when you want explicit routing.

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

