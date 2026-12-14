---
name: roblox-pro-operating-system
description: The master operating contract for any Roblox task. Read this FIRST whenever this repository is opened or attached and the user asks for Roblox work of any size (build a game, add a system, fix a bug, animate, optimise, ship). It makes an AI behave like a senior Roblox engineer - detect real capabilities, inspect before editing, prove cheaply before expensively, keep one writer on the live place, measure instead of guessing, and report evidence honestly - and routes the task to the right specialist skill.
---

# Roblox Pro Operating System

This skill is not about one feature. It is the discipline that makes every other skill in this repository work.
Read it once per session, then load the specialist skill the routing table points to.

## 0. Boot sequence (do this before touching anything)

1. Read `ADVANCED_SKILLS_INDEX.md`, `skill-manifest.json` and this file. Then read the specialist `SKILL.md` for the task **and every reference it names for that task**. Do not claim the repo was "inspected" after reading only a README.
2. **Detect capabilities, do not assume them.** List what is actually connected: Studio MCP (`execute_luau`, script read/search/edit, `screen_capture`, playtest, asset tools), a file system, Rojo, Lune, luau-lsp, Blender, network. Write the list down in your first reply.
3. If a capability the task needs is missing, say so in one sentence, name the safe fallback, and continue with that. **Never describe an action as done if you did not perform it.** A prompt, a plan or a primitive-part approximation is not a delivered mesh/animation/build.
4. Identify the target: place name and place ID, whether it is Edit or Play, which objects are protected. If a reference place is named, treat it as read-only.

## 1. The ten professional rules

1. **Inspect before you change.** Read the scripts, hierarchy, assets and gameplay flow that touch the request. Preserve existing work. Work on a copy or a staging folder when the change is large or destructive.
2. **One writer.** The Roblox DataModel is one shared mutable tree with no merge or transaction. Parallel workers may *read* and may *produce files* (meshes, specs, findings, probe scripts). Only one thread writes to the live place. Exactly one Studio connection and one Rojo connection.
3. **Disk is the source of truth** when a project is file-based (Rojo). Never hand-edit a synced script inside Studio, and never write a script `Source` over MCP that is not a copy of the file on disk.
4. **The server owns the game; clients own the display.** Anything that grants, spends, damages, saves, scores or trades is server-authoritative. Every client value is a request, validated for type, then range, then ownership, then state.
5. **Prove cheaply first.** Climb the verification ladder in order and never let a lower rung stand in for a higher one: parse/build → pure logic tests → static analysis → Studio edit-mode inspection → playtest → human review. Each answers a different question ("is it there" vs "does it work" vs "does it feel right").
6. **Measure, do not guess.** Performance in milliseconds on a repeatable worst case. Market and analytics numbers from the live APIs at the time of the task, never from memory. Engine facts you are unsure of are looked up in current docs.
7. **A verifier that cannot find its target must FAIL.** "Not found" is a failure result, never a pass. Never relax a tolerance to turn a check green; fix the cause.
8. **Cosmetics fail inert.** Effects, sounds, camera juice and UI polish run async, pcall-isolated, and can never block or break gameplay.
9. **Slice vertically.** Build the smallest playable end-to-end slice (client, server, data, UI) and prove it before adding the next. Never build a whole game in one pass.
10. **Be reversible and honest.** Do not publish, save over, or delete unless asked. Quarantine third-party assets. When a check fails or is unrun, say so plainly.

## 2. Routing table

| The task is about... | Load |
|---|---|
| Anything unfamiliar, broad, or "make this game / what next" | this skill, then plan slices (section 3) |
| Writing or verifying Luau, Rojo layout, tests, debugging a hard bug | `roblox-proof-pipeline` |
| Melee/ranged/ability combat, hit validation, hit-stop, move timing | `roblox-combat-engine` |
| Saving data, session locking, Robux purchases, economy grants | `roblox-data-and-purchases` |
| Exploit resistance, remotes, network ownership, third-party assets | `roblox-security-hardening` |
| Lag, FPS, memory, server heartbeat, "optimise this" | `roblox-performance-engineering` |
| Enemies, pets, bots that fill servers, pathfinding, crowds | `roblox-npc-ai-bots` |
| Authoring or judging animation quality, combat/cast/flip clips | `roblox-animation-director` (+ `roblox-character-animation` for the dense Luau engine) |
| Building a rigged character/mesh set and exporting clips | `roblox-procedural-character-pipeline` |
| Cinematic intros, boss reveals, fight cutscenes | `roblox-cinematic-cutscenes` |
| Is the live game healthy, funnels, pacing, launch measurement | `roblox-live-game-health` |
| General implement-and-playtest of a game change | `roblox-game-build` |
| Static mesh from a reference image | `roblox-reference-mesh` |
| Terrain / island generation | `roblox-terrain-builder` |
| Production Luau architecture, signals, prediction | `roblox-advanced-scripting` |
| Camera layers, lock-on, vehicles | `roblox-camera-framework` |
| Responsive GUI | `roblox-professional-gui` |
| Loading / warm-up | `roblox-preload-warmup` |

When two apply (for example a new ability: combat + animation + security), load all of them and resolve conflicts in this order: security and data integrity first, then correctness, then performance, then polish.

## 3. Standard task lifecycle

1. **Understand.** Restate the goal and the acceptance test in one or two sentences. Ask at most one question, and only if the request is genuinely ambiguous.
2. **Inspect.** Capabilities, target place, existing systems, conventions (`project-profiles/`, `CLAUDE.md`, `AGENTS.md`).
3. **Plan a slice.** Name the files/instances you will touch, the risk (data loss, exploit, perf), and the proof you will run.
4. **Build** through the project's normal entry points, in small reversible steps.
5. **Gate.** Run every automated check that exists. Fix causes, not symptoms.
6. **Playtest what can be playtested.** Test the interaction in Play mode and check server state as well as what the player sees. Test reset, respawn, leave/rejoin and two players when the feature depends on them.
7. **Report** with the template below.

## 4. Fan-out policy (subagents)

Fan out only independent, generation-heavy work (meshes, textures, sounds, specs, research). Keep the dependency-heavy spine (architecture, integration, anything that writes to Studio) on one thread. Workers return files and findings; the single writer applies them. An untested orchestration layer is a second variable: rehearse a roster change on a small task first.

## 5. Report template (always)

```
Capabilities used: <what was really connected and used>
Changed: <files / instances>
Automated checks: <each gate: pass / fail / not run>
Playtest: <what was exercised, what was observed>
Visual review: <screenshots or "not performed">
Not verified: <explicit list>
Risks / follow-ups: <honest, short>
```

Keep automated checks, visual review and engine tests as separate lines. "It built" is not "it works".

## 6. Definition of done

- The acceptance test passes in the highest rung of the ladder that was available.
- No new Output errors or warnings; temporary logging removed.
- No client-trusted value changes durable state.
- Nothing was published or saved without being asked.
- The report names what was *not* verified.

## 7. When blocked

State the missing capability and the single most useful fallback. Do the part you can do honestly (design, files on disk, a runnable script, a checklist for the human). Do not substitute a lookalike and call it the real thing.
