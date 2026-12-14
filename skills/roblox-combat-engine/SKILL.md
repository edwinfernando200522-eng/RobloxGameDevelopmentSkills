---
name: roblox-combat-engine
description: Design and build exploit-resistant, responsive Roblox combat. Use for melee strings, heavies, dodges, cancels, ranged and elemental abilities (cast, flip, hit-react), hit detection and validation, damage and knockback, latency compensation, hit-stop and screen feel, move balance data, and "the hit landed on my screen but did no damage" or "exploiters hit through the whole swing".
---

# Roblox Combat Engine

Combat feels good when the client is instant and the server is the judge. The way to get both is to make **a move into data** that the animation, the client and the server all read.

## 1. A move is data

```lua
Jab = {
	Startup = 0.12,   -- anticipation: [0, 0.12) no hit can land
	Active  = 0.08,   -- [0.12, 0.20) the ONLY time a hit is accepted
	Recovery = 0.30,  -- [0.20, 0.50) committed
	Cancel = { From = 0.38, To = 0.5, Into = { "Cross", "Dodge" } },
	HitStop = 0.065, Damage = 6, Range = 6, Knockback = 0, Tier = "Medium",
}
```

`validate` must refuse: no active window, non-finite or negative times, a cancel that opens before recovery or ends after the move. Replicate the config so the client plays anticipation from the same numbers; the server ignores any number the client sends.

Pacing the spec should pin on every shipped attack:
- the hit lands **20-50%** through the move (about a third for a chained light, half for a heavy);
- a cancel into another attack opens at **>= 0.35 s** (chained lights ~0.4 s apart read; 0.35 blurs);
- hit-stop **60-120 ms**.

**The animation spans the data, never the other way round.** Play the clip at `clipHitTime / move.Startup` so its `Hit` marker lands at the end of Startup. Animation markers are *cosmetic* triggers on the client, never the gameplay clock.

## 2. The server's clock

The server timestamps a move when it **accepts** the `Attack` request, on its own clock. A later `HitClaim` is checked at `moveTime = now - startedAt - frozen`.

- Both packets travel client to server, so their latencies mostly cancel; what remains is **jitter**, not a round trip. Allowing a full ping per edge hands lag-switchers a wide free window.
- Slack: `allowance = min(Max, Base + PerPing * ping)` with `Base = 0.05`, `PerPing = 0.5`, `Max = 0.15` (cap <= 0.2). A NaN, negative or infinite ping falls back to Base.
- **Hit-stop shifts the clock.** A landed hit pauses the attacker's animation, so later packets arrive late by that freeze. Add each landed hit's freeze to `frozen` (overlapping freezes count once) and subtract it, or a heavy's second target is refused as "late".
- **`canStart` is the rate limit.** The next move is allowed when idle, when the current move is over (within slack), or inside its cancel window into a listed move. Spamming `Attack` does nothing until the move allows it.

## 3. Who detects the hit

| Option | When |
|---|---|
| **Client claims, server validates**: client queries during its active window and sends `HitClaim(target)`; server checks window, range (from the *server's* character position), alive, once per swing | Light melee and battlegrounds: responsive for the attacker |
| **Server detects**: server runs the shape query each Heartbeat while `phase == "active"` | Slow heavies, NPC attacks, anything an exploiter would love |

Either way the server applies damage and knockback. Deduplicate overlap results by model. Reuse `RaycastParams`/`OverlapParams` and rebuild the filter on respawn.

Server `HitClaim` checklist: attacker has a live swing; `phase(move, moveTime) == "active"` within slack; target is a valid, alive, not-already-hit model; distance from server positions <= `Range` + tolerance; line of sight if the move needs it; apply once; record the freeze; confirm to clients.

## 4. Game feel (client, cosmetic, fail inert)

- **Tiers:** one call per hit with a tier (Light/Medium/Heavy) picks hit-stop, shake, FOV punch and flash together.
- **Hit-stop that survives overlap:** never save "speed before freeze" on every hit (the second hit saves 0); hold one freeze state with a refcount or a single end-time and restore once.
- **Trauma shake, FOV punch, flash** decay on their own curves. **Juice never writes the camera directly:** one camera driver owns `Camera.CFrame` and `FieldOfView` (see `roblox-camera-framework`).
- **Honour player settings:** shake and flash must be switchable off (accessibility and photosensitivity).
- Knockback is applied by the server (or a server-owned assembly), cosmetics by clients.

## 5. Elemental ability contracts (cast, flip, hit-react)

Clips carry named markers; scripts react to markers, but the server's move data is the authority.

| Clip type | Markers | Gameplay hook |
|---|---|---|
| Cast (Left/Right/Both) | `Charge`, `Sweep`/`Gather`, **`Release`**, `EndCast`, `Recovered` | Server spawns the projectile/AoE at `Release` time from move data; client plays charge VFX at `Charge`, burst at `Release` |
| Flip (Jump + Land) | `Anticipation`, `Takeoff`, `Tuck`, `Apex`, `Open`, `PrepareLand`, **`Land`**, `Compress`, `Control`, `Recovered` | Invulnerability or mobility window from `Takeoff` to `Land`; landing dust/impact at `Land`; control returns at `Control` |
| Hit reactions (Left/Right/Body/Stagger) | `Hit`, `Recoil`, `Control`, `Recovered` (+ `Footstep` for stagger) | Stun until `Control`; priority above actions so it interrupts |

Marker timing numbers for the stored Elemental Fighters moveset are in `references/elemental-moveset.md`. Map each into `CombatConfig` (Startup = time to `Release`, etc.) so animation and server agree.

## 6. Balance knobs (all in Config)

Damage, range, startup/active/recovery, cancel windows, hit-stop, knockback, tier, resource cost, cooldown, status duration. Never hardcode in the service. Add a spec that the shipped config satisfies the pacing rules above, so a retune that breaks feel fails in a second.

## 7. Verification

1. **Pure specs** on the timing module (see `references/CombatWindows.luau` and its spec): boundary cases at exactly `Startup`, exactly `Startup + Active`, freeze overlap, NaN ping.
2. **Malicious-client test:** replay a `HitClaim` after the window, from out of range, twice per swing, for a dead target, with no `Attack`; each must be refused.
3. **Latency test:** simulate 150-300 ms ping and jitter; legit hits must still land, late ones must not.
4. **Playtest with two clients:** attacker sees the hit, victim sees the reaction, damage matches, hit-stop does not desync.
5. **Human feel check:** do chained lights read, do heavies feel committed, is every hit readable on the silhouette.

## 8. Anti-patterns

Client-authoritative damage; validating against a client-sent origin; animation events as the gameplay clock; a full-ping allowance; per-hit camera writes; hardcoded numbers; hit-stop that restores on its own timer per hit.

## 9. References

- `references/CombatWindows.luau` and `references/CombatWindows.spec.luau` - pure timing contract (original reference implementation).
- `references/elemental-moveset.md` - durations and event timings for the stored advanced moves.
