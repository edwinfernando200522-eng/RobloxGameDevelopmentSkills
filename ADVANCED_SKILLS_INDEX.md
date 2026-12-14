# Advanced Skills Index

This repository is an **expert-level** Roblox skill pack. It deliberately holds fewer, deeper skills rather than everything.
An AI that reads this file and the skills it routes to should work like a senior Roblox engineer: capabilities detected,
work inspected first, proof before claims, security and data integrity before polish.

## Read order (mandatory)

1. `ADVANCED_SKILLS_INDEX.md` (this file)
2. `skill-manifest.json`
3. `skills/roblox-pro-operating-system/SKILL.md`  (the contract that governs every task)
4. The specialist `SKILL.md` for the task, then every reference file it names for that task
5. `project-profiles/<project>.md` if one exists

A README alone is not the skill source. Do not say the repository was inspected until steps 1-4 are done.

## The advanced skills (11 new + 8 existing)

| Skill | Gives the AI |
|---|---|
| `roblox-pro-operating-system` | Boot sequence, ten professional rules, routing, report template, definition of done |
| `roblox-proof-pipeline` | Prove code without Studio (build, pure tests, type gate), Rojo traps, repro-loop-first debugging |
| `roblox-combat-engine` | Moves as data, server-validated hit windows, latency and hit-stop compensation, game feel, cast/flip/hit contracts |
| `roblox-data-and-purchases` | Session-locked saves, exactly-once receipt ledger, safe economy grants (with reference Luau + specs) |
| `roblox-security-hardening` | Remote validation order, network ownership, text filtering, third-party asset quarantine and audit |
| `roblox-performance-engineering` | Measure-first loop in milliseconds, budgets, ordered fixes, leak hunting |
| `roblox-npc-ai-bots` | Decision models, pathfinding with stuck handling, perception with hysteresis, think budgets, crowds, player-fill bots |
| `roblox-animation-director` | Animation craft and verification: FK authoring, timing numbers, readability checks, smear frames, loop and contact quality |
| `roblox-procedural-character-pipeline` | Code-built rigged characters, shared R15 skeleton, curve-driven clips, GLB + KeyframeSequence export with event markers (reference source included) |
| `roblox-cinematic-cutscenes` | Film grammar with Roblox FOV numbers, anime impact timing, beats, camera hand-off |
| `roblox-live-game-health` | Instrumented funnels, pace simulation, honest health checks and tune loop |

Existing skills keep their roles: `roblox-game-build`, `roblox-reference-mesh`, `roblox-character-animation`,
`roblox-terrain-builder`, `roblox-advanced-scripting`, `roblox-camera-framework`, `roblox-professional-gui`, `roblox-preload-warmup`.

## Non-negotiables (summary)

Server owns state. One writer to the live place. Prove cheaply first. Measure, do not guess. A verifier that cannot find its target fails.
Never claim an action you did not perform. Never publish or overwrite unless asked. Report what was *not* verified.

## Provenance

These skills are original distillations. See `NOTICE-ADVANCED.md` for the source material they build on and its licences.
