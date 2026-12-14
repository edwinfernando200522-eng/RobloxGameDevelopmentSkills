---
name: roblox-security-hardening
description: Make a Roblox game exploit-resistant and safe to build on. Use when writing or reviewing RemoteEvents/RemoteFunctions, hit or purchase or reward requests, network ownership and physics, player-written text, admin or moderation tools, or when inserting Creator Store / Toolbox / third-party models, packages and plugins that may carry malicious scripts.
---

# Roblox Security Hardening

Assume every client is hostile and every imported asset is untrusted. Security work is mostly *deciding who owns each fact*.

## 1. Authority map (write this down for every feature)

| Fact | Owner |
|---|---|
| Health, inventory, currency, score, ownership, cooldowns, spawns | Server |
| Damage, purchases, rewards, saves, trades | Server |
| Input, camera, local UI, cosmetic feedback | Client |
| Movement in fast first-person games | Client (a documented trade) - but its *consequences* (score, elimination, rewards) stay on the server |

## 2. Remote validation order

Every `OnServerEvent` argument is a request. Validate in this order, and drop silently or with a counter on failure:

1. **Type** (`typeof(x) == "string"`, vectors finite, no NaN). Reject unexpected arity and extra fields.
2. **Range / enum** (an enum of known move names, a clamp on quantity, a max length).
3. **Ownership** (the player owns the item, is in the party, controls the vehicle).
4. **State** (alive, not stunned, in the round, move allows this cancel, cooldown elapsed on the *server* clock).
5. **Rate** (per-player token bucket; the move timing contract is itself a rate limit).

Then and only then change state. Rules that follow:

- **A raycast from a client-supplied origin is not validation.** Cast from the server's own view of the character, or validate the origin against it.
- **Overlap queries return many parts per target.** Deduplicate by model or one swing hits many times.
- **Never trust a client-sent price, amount, damage, target position or timestamp.** Compute them from server config and server state.
- **Remote payloads have three ends** (sender, relay, receiver). Check all three when changing arguments.
- **No RemoteFunction to clients that the server awaits.** A hostile client can stall the thread forever. Use events with timeouts.
- Create all remotes at server start and declare names in one module.

## 3. Network ownership and physics

A client that owns an assembly can set its velocity, position and unanchor it. So: server-own gameplay-critical loose assemblies (`SetNetworkOwner(nil)`), re-check ownership after anchoring changes, decide who owns a vehicle on seat change and death, and never derive score, damage or rewards from client-owned physics. Server ownership moves simulation cost to the server; measure it.

## 4. Player-written text

Any text one player writes and another sees (pet names, signs, nametags, custom chat) must go through Roblox's text filtering and **fail closed**: if filtering errors, show nothing or a placeholder, never the raw text. Unfiltered text gets games moderated.

## 5. Admin and support tools

Gate on server-side identity (UserId allow-list or group rank), never on a client flag. Every grant/revoke/ban writes an audit record (who, what, to whom, when, why). Support tools should be idempotent and reversible. Never expose a remote that can run arbitrary commands.

## 6. Third-party asset quarantine (Creator Store, Toolbox, packages)

Treat every imported model as untrusted until read.

1. Insert into a quarantine folder, not the live map. Record asset name, ID, creator, path, date.
2. **Never enable HTTP requests or any sensitive setting because an asset prompts for it.**
3. Prefer **visual-only extraction**: keep meshes, textures, sounds, particles, UI art; delete scripts you do not need.
4. For any script that stays, read all of it, including `Script`, `LocalScript`, `ModuleScript`, disabled scripts and deeply nested or oddly named containers.
5. Search for: `require` with a numeric id, `getfenv`, `setfenv`, `loadstring`, `HttpService`, `InsertService`, `GetObjects`, `MarketplaceService`, `DataStore`, `MessagingService`, `TeleportService`, creation of RemoteEvents, `string.char`/`reverse`/`byte`, self-cloning, `while true`, `rbxassetid` fetches.
6. **High-risk signals:** obfuscated or needlessly complex code; scripts named `Loader`, `MainModule`, `AntiLag`, `Update`, `HDAdmin`, `Fix`, `Free`; admin panels or hidden GUIs; DataStore, purchase or teleport code inside a decorative asset; code that reparents or duplicates itself.
7. Playtest in isolation and read Output.
8. Return one verdict: **Safe (visual content only)**, **Safe after named edits**, or **Do not use**, with the evidence.

Platform protections reduce risk; they do not replace reading the scripts.

## 7. Review checklist for any change that touches value

- [ ] Server decides, client requests.
- [ ] Idempotent (replaying the request cannot double-grant).
- [ ] Durable state changes go through the single data writer (`roblox-data-and-purchases`).
- [ ] Rate-limited and logged on rejection.
- [ ] Fails closed on error.
- [ ] Verified with a malicious-client test (wrong type, huge number, wrong owner, replay, out-of-state).

## 8. Policy awareness

Verify current Roblox rules before final advice on paid random rewards (odds disclosure), maturity and age labels, off-platform links, advertising and IP. Rules change; check official sources.
