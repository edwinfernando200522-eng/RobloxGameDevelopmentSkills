---
name: roblox-npc-ai-bots
description: Build performant, believable Roblox NPCs, enemies, pets and player-stand-in bots. Use for decision models (state machine vs utility), PathfindingService with stuck and blocked handling, perception and line of sight, aggro ranges without flicker, think-rate budgets by distance, network ownership of NPCs, crowds of dozens to hundreds without Humanoids, pooling, and bots that fill servers so a game never plays to nobody.
---

# Roblox NPC AI and Bots

NPC bugs are mostly **thrash** (flickering between states), **stalls** (stuck on geometry) and **cost** (every NPC thinking every frame). Design against all three from the start.

## 1. Architecture

- **Brain:** a pure decision module (plain numbers in, state and intent out) with a headless spec. **Driver:** the thin Instance layer that reads the world, feeds the brain and moves the rig. The brain never touches an Instance, so rules are testable without Studio (`roblox-proof-pipeline`).
- **All numbers in Config:** ranges, delays, timers, budgets.
- **The server owns every gameplay NPC** (`SetNetworkOwner(nil)` on its assembly). Clients only render and play cosmetic animation from a replicated attribute such as `State = "Run"`.

## 2. Pick the decision model

| Model | Use when |
|---|---|
| Finite state machine | Few clear modes (Idle, Patrol, Chase, Attack, Flee, Dead). Default choice |
| Utility scoring | Many competing wants (hunger, fear, objective, cover) where states would explode |
| Behavior tree | Reusable composite behaviors with many conditions |
| Objective-driven | Bots that play a mode (capture, escort): objective states plus the combat states |

**Death overrides everything. Every other transition waits for `MinStateTime`** (~0.4 s) so a decision cannot flip every frame.

## 3. Perception and hysteresis (the anti-flicker kit)

- **Cheap to expensive:** distance, then view cone (dot product against the cosine of the half-angle), then line of sight. Two rays, head then chest, excluding the NPC's own model; seen if either reaches the target.
- **Memory, not omniscience:** store the last known position; when sight is lost, go investigate it, then search, then give up.
- **Awareness meter = reaction delay:** it fills over `ReactionTime` at the edge of sight and faster up close, so NPCs do not snap-react.
- **A band, not a line:** start chasing inside `ChaseEnterRange` (~40 studs) and stop beyond `ChaseExitRange` (larger). Add a grace without sight (`LoseSightTime` ~1 s).
- **Thrash metric:** log transitions with timestamps. More than about 2 per second per NPC is a bug. Tag logs, e.g. `[Npc] npc3 Chase->Search 12.4s`.
- **Claim scarce objectives** (cover, items, the one ladder) so a group does not converge on one spot.

## 4. Pathfinding

- Use `PathfindingService` with agent parameters matching the rig. `MoveTo` times out (~8 s): treat the timeout as a result and repath.
- **Repath when:** the goal moved more than ~4 studs, the path was `Blocked`, or the NPC is stuck. Do not repath every frame.
- **Stuck detection:** it wanted to move but moved less than ~1.5 studs in ~2 s. Response ladder: jump, sidestep, repath, then give up and pick another goal.
- Offset waypoints for jumps; verify navigation with Studio's navmesh visualisation; test on stairs, doors, moving platforms.
- Never run pathfinding for NPCs no player is near.

## 5. The budget (starting points; profile at maximum NPC count before trusting them)

| Lever | Starting point |
|---|---|
| Think rate by distance to nearest player | 0.1 s within ~90 studs, 0.5 s within ~220, 1 s beyond |
| Sleep | nobody within ~400 studs: stop thinking, re-check every ~2 s |
| Time slice | at most ~15 thinks per 10 Hz scheduler step; the rest go first next step |
| Staggered phase | random start offset per NPC so raycasts do not land on one frame |
| Perception | 5-10 Hz; decisions read memory and never raycast themselves |
| Humanoid NPCs per server | ~30 to start, then measure |

**Cheaper Humanoids:** disable states the NPC never uses (Climbing, Swimming, FallingDown - only when sure), fewer parts per rig (MeshParts), no per-frame property writes from the server, clients play animations from an attribute.

**Crowds (dozens to hundreds): no Humanoid.** Keep position/state/decisions as server data with the same pure brain on the same budget, replicate at ~20 Hz, and let each client draw anchored rigs moved with `workspace:BulkMoveTo` plus an `AnimationController`. Server physics only for bodies that must collide. Damage stays server-authoritative; gore and corpses are client-only with a collision group so players walk through piles. Purely cosmetic crowds can be client-simulated from a server seed if nothing gameplay-relevant depends on their positions.

**Pooling:** reuse rigs for frequent spawns and reset *everything* on reuse (health, attributes, velocity, animations, network owner, brain state). Set `BreakJointsOnDeath = false` on pooled Humanoids.

## 6. Bots that stand in for players

A game that needs other people should fill with bots, but honestly and cheaply:

- **Never play to nobody.** With zero real players, all bots leave, even mid-round. Bots count against the NPC cap.
- **Join in the lobby, leave between rounds.** A bot appearing mid-round reads as fake.
- **Same body, same rules:** same rig shape and speed as real players; no wall-hacks or perfect aim.
- **Human reaction:** 0.15-0.5 s before reacting, aim error and misses, a reason to break off.
- **Play the objective**, not just the nearest player.
- Give them plausible `DisplayName`s and make your scoreboard treat them consistently with your policy; do not misrepresent bots as real people in ways that violate platform rules or player trust.

## 7. Verification

1. Specs for the brain: reaction delay, the hysteresis band, no flicker, minimum state time, lose-sight grace, death priority, bot fill/leave rules.
2. In Studio log transitions with a tag; look for thrash.
3. Visualise paths and the navmesh; test corners, doors, stairs.
4. MicroProfiler at maximum NPC count before and after any budget change (`roblox-performance-engineering`).
5. A human tries: hiding behind a pillar, standing on a roof, leading NPCs into a dead end, respawn and rejoin.

## 8. Symptoms -> causes

| Symptom | Likely cause |
|---|---|
| Flicker between Chase and Idle | No hysteresis band or no min state time |
| NPC walks into a wall forever | No stuck detection or `MoveTo` timeout not handled |
| Server lag with many enemies | Per-frame thinking and raycasts, no distance tiers, Humanoids where a crowd rig would do |
| Enemies freeze far from players | Sleep tier never wakes (check the re-check interval) |
| Pooled NPC behaves oddly | Incomplete reset on reuse |
| NPC lag spikes when chasing | Client owns the assembly; server-own it |
