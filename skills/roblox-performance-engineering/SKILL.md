---
name: roblox-performance-engineering
description: Diagnose and fix Roblox lag, low FPS, hitches, memory growth, slow servers and network cost with a measure-first loop. Use for "optimise this", "why is it laggy", mobile frame rate, MicroProfiler or Script Profiler work, StreamingEnabled, instance and physics cost, particles, pooling, remotes bandwidth, or leak hunting.
---

# Roblox Performance Engineering

Never optimise a feeling. Turn the complaint into a number, find the biggest cost, fix that one thing, re-measure.

## 1. The loop

1. **Turn the complaint into a number.** 60 FPS = 16.67 ms/frame, 30 FPS = 33.3 ms. Read **milliseconds, not FPS** (FPS caps hide 4 ms vs 12 ms frames).
2. **Build a repeatable worst case:** the full server, the biggest fight, the densest area, the slowest device.
3. **Decide which machine is slow** (client render, client script, server heartbeat, physics, network). Fixing the client does nothing for a slow server.
4. **Profile, then fix the single biggest cost.** Prefer *doing less work* over doing the same work faster.
5. **Re-measure the same scene on the same device, three runs.** Keep the change or revert it.
6. **Report** scene, device, before/after (average and worst frame, ms) and the change.

Studio is not the device: it runs server and client on a desktop. For mobile claims use the device simulator and, when possible, a real phone.

## 2. Which side is slow

| Symptom | Likely side | First tool |
|---|---|---|
| Choppy camera, stutter while idle server | Client render or script | MicroProfiler (client), Script Profiler |
| Everything late, rubber-banding, laggy hits | Server heartbeat or physics | Server heartbeat count, Developer Console server tab, MicroProfiler server |
| Spikes on join / on a specific action | One-off work (instancing, DataStore, require) | MicroProfiler at the spike, `debug.profilebegin/profileend` labels |
| Memory rising and never flat | Leak | Developer Console memory, connection/table audit |
| High ping or choppy remote-driven things | Network | Network stats, remote counts and payload sizes |

## 3. Tools

- **MicroProfiler** (Ctrl+F6): per-frame timeline. Pause, inspect the widest bars. Label your own work with `debug.profilebegin`.
- **Script Profiler:** which functions cost time, aggregated.
- **Developer Console** (F9): client/server toggle, memory, network, script activity.
- **Stats service** and a direct **server heartbeat counter** (count `Heartbeat` steps over 10 s; ~60/s is healthy).
- **Physics step timing** and `MovingPrimitivesCount`/`ContactsCount` for debris piles.

## 4. Starting budgets (starting points, not Roblox limits; write them next to the system they budget)

| Thing | Budget |
|---|---|
| Client frame | 16.67 ms at 60 FPS; keep 20-30% headroom on mobile (phones throttle hot) |
| One server service's Heartbeat work | < 1 ms/frame at max players |
| Server heartbeat | ~60/s steady under a full server |
| Client memory | flat after the first ~2 minutes |
| Remote data to one client | small and steady; ~50 KB/s is a rule of thumb, not a documented limit |

## 5. Fixes, in the order they usually pay

1. **Do less on Heartbeat.** Run less often (AI, proximity checks and UI refresh rarely need 60 Hz); time-slice N items per frame; skip what no player can see; use `CollectionService` tags instead of `GetDescendants` per frame; cache `require` and `GetService`; reach for Parallel Luau (Actors, `task.desynchronize`) only after the profiler names one script.
2. **Physics.** Anchor everything that does not move. Turn off `CanCollide`/`CanTouch`/`CanQuery` on decoration. Use `Box`/`Hull` collision fidelity for decoration. Watch loose debris. Server ownership is not free.
3. **Parts and rendering.** Fewer, bigger pieces; reuse MeshIds and TextureIDs; `CastShadow = false` on small parts; lower particle `Rate` and `Lifetime` first; big overlapping transparent effects are expensive.
4. **StreamingEnabled.** Client code must fail inert when an instance is missing: `WaitForChild` with a timeout, no assumptions about far-away parts. Convert gradually and test.
5. **Pooling.** Pool projectiles, damage numbers, shells and hit markers: create N at load, hand them out, reset *everything* on reuse. Run cosmetics on the client; a server-spawned effect replicates to every player.
6. **Network.** Batch (one remote carrying twenty positions beats twenty remotes). Send changes, not state. Do not move many parts from the server every frame (each change replicates). Use an `UnreliableRemoteEvent` for high-frequency cosmetic updates.
7. **Leaks.** Every connection is destroyable (a cleanup object per owner). Clear tables keyed by Player on `PlayerRemoving`. `Destroy()`, not just `Parent = nil`. A rejoining player must not leave listeners behind.

## 6. Anti-patterns

- Optimising before measuring; reporting FPS instead of ms.
- Fixing the client when the server heartbeat is the problem.
- Per-frame `GetDescendants`, `FindFirstChild` chains, or `require` in loops.
- Server code that writes properties on many parts every frame.
- Cloning and destroying rigs for frequent spawns instead of pooling.
- "Optimisations" that remove gameplay-critical behavior: verify behavior after each change.

## 7. Output expected

A before/after table with scene, device, averages and worst frames, the biggest cost found, what changed, and what remains. Cite the budget the change now meets.
