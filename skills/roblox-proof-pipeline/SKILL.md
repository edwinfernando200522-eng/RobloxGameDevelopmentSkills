---
name: roblox-proof-pipeline
description: Write Roblox Luau that can be proven before Studio ever runs it, and debug hard bugs with a repro loop instead of guesses. Use for any non-trivial Luau work, project scaffolding, Rojo layouts, pure Core modules with headless specs, static analysis gates, "it works in Studio but not after a sync", flaky or intermittent bugs, remote payload mismatches, and any time a verifier must be trusted.
---

# Roblox Proof Pipeline

The hard constraint on Roblox is not the language, it is **feedback**. A running game is slow and partial to inspect, so as much as possible must be decidable while the code sits still on disk.

## 1. The verification ladder

```
write on disk
 -> rojo build          parses and assembles the whole tree          ~1 s
 -> pure specs (Lune)   the rules still hold, no engine, no Studio
 -> luau-lsp analyze    unknown global / bad require / deprecated API / syntax
 -> selene, stylua      lint and format
 -> rojo serve          Studio sees it  (first time Studio is involved)
 -> edit-mode probes    execute_luau, script_read, screenshots
 -> playtest            Play mode + Output + server state
 -> human               feel, readability, "is it fun"
```

Each rung answers a different question. Green at a lower rung never substitutes for a higher one. Every gate that runs in edit mode answers "is it there", never "does it work". Start a project only after the empty scaffold is green on every gate, so the first real failure is not hidden behind noise.

## 2. Standing rules

1. **Disk is the only source of truth.** Studio connects through `rojo serve`. Do not edit synced scripts in Studio. Exception: if Rojo cannot connect, push the disk file's text into the open place with `execute_luau`, only for scripts whose `Source` differs.
2. **Pure logic lives in `src/shared/Core/`; Instances live at the edges.** If a function can be written without touching an Instance, it must be. Core modules take plain numbers, not `Vector3`/`CFrame` (they are not Lune globals); build the datatype at the edge.
3. **One `Net` module declares every remote name** (plain RemoteEvents). Frameworks give lifecycle, not transport.
4. **Cosmetics never break gameplay** (async, pcall-isolated, fail inert).
5. **Every tunable lives in `src/shared/Config/`.** A balance pass is a data edit, never a code edit.

## 3. Specs that earn their place

A spec that restates the implementation is worthless. A spec that pins the *boundary a designer argued about* is the suite. Pin: exact-boundary cases, "refuses bad input" cases, "the shipped config still satisfies the pacing rules" cases. A passing spec must be able to fail: mutate the rule once and confirm a spec goes red.

```lua
return {
	["a unit exactly on the radius is not a stray"] = function()
		assert(#Flock.strays({ 10 }, { 0 }, 0, 0, 10) == 0)
	end,
}
```

## 4. The type gate

Fail the build on exactly four classes, each a real bug every time it appears: **unknown global**, **unknown require**, **deprecated API** (`wait`, `spawn`, `delay`, `LoadAnimation` on Humanoid, `SetPrimaryPartCFrame`, `Player:LoadCharacter` without need), **syntax error**. Treat all other type errors as advisory and read them when hunting a bug (a `Key 'Postion' not found` is a typo). Do not turn noisy advisories into failures.

## 5. Rojo and Studio traps (each is green on every gate until it bites)

- **Rojo owns its subtree.** A runtime child of a Rojo-synced container is deleted at the next reconnect. Anything that must survive must live in the *source* Rojo serves, not in code that creates it at runtime.
- **`MeshId` / `TextureID` cannot be set from a `.model.json` property table.** Use `.rbxmx` where they are ordinary `<Content>` properties, and set `InitialSize` (the mesh's natural size) or it is stretched. Edit rbxmx with an XML parser, never a regex (nested `<Item>`s), then re-run `rojo build`.
- **`Position` is silently dropped** from generated `.model.json`; the whole map stacks at the origin with every gate green. Use `CFrame`, and gate on it.
- **Two Rojo connections duplicate every new file** and kill framework startup on the duplicate name. One server, one connect.
- **An established TCP connection is not a synced session.** Put a build stamp in both boot scripts; if that exact line is not in Output, Studio is not running your code and no edit can matter.
- **`X.client.luau` becomes a LocalScript.** A controller meant to be `require`d by a framework must be copied without the `.client` suffix.
- **A remote payload has three ends** (sender, server relay, receiver). Change the arguments at one and the untouched middle silently drops every packet. Grep the arity across all three.
- **A bare `pcall` hides the throw.** Capture and `warn` the error.
- **One bad item must not stop a service tick.** Guard the loop per item, not around the loop.
- **`ScaleTo` is a Model method;** a MeshPart scales via `.Size`.
- **A grounded Humanoid brakes scripted velocity.** Disable the state with `SetStateEnabled(Running, false)` and guarantee the restore.
- **Weak tables keyed by Instances lose live entries.** Do not use them for gameplay state.
- **Create every remote at server start;** never wire input after a network wait.

## 6. Studio MCP execution limits

- `execute_luau` returns nothing if the script yields; split into two calls or schedule with `task.delay` and return.
- A call longer than ~30 s times out; keep calls small and bisect "Failed to parse command code" errors by halving.
- `require` inside `execute_luau` is cached: a changed module keeps its old code. Verify via `.Source`.
- Module state of the *running* game is out of reach; probe instances, attributes, HUD text and `LogService`. The cheapest complete channel is what the game prints.
- A human playtest finds defects no automated stage found. Read Output before the first playtest of a session.

## 7. Debugging discipline (hard or intermittent bugs)

1. **Build a repro loop first.** This is the skill. Options in order: exact Play-mode steps while watching Output; an `execute_luau` harness calling the suspect function with a fixture; a minimal scenario (one part, one remote, one state); replaying a captured payload. Make it fast, sharp and deterministic (pin randomness and timing). For flaky bugs raise the reproduction rate (loop the trigger, add stress, narrow timing windows) until you can iterate.
2. **Reproduce the user's symptom**, not a nearby lookalike. Capture the exact symptom for later comparison.
3. **Write 3-5 ranked, falsifiable hypotheses** ("if X is the cause, changing Y makes it vanish") before testing any. Show them to the user; they often re-rank instantly.
4. **Instrument one variable per probe.** Tag temporary logs with a unique prefix such as `[DEBUG-a4f2]` so cleanup is one search. Prefer inspecting real values over log spam.
5. **Smallest root-cause fix**, not defensive silence. Turn the repro into a durable check where a seam exists; if none exists, that absence is itself a finding.
6. **Remove all temporary instrumentation** and re-run the repro plus the console check.

Common bug classes to hypothesise first: client/server mismatch; remote payload trust; UI not updating after state change; duplicated or never-disconnected connections; DataStore load/save race; renamed path; character-spawn vs UI-creation vs server-init race.

## 8. References

- `references/gates-and-scaffold.md` - directory layout, command ladder, what each gate must fail on.
