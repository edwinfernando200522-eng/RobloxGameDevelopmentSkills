---
name: roblox-proof-pipeline
description: "Write Roblox Luau that can be proven before Studio ever runs it, and debug hard bugs with a repro loop instead of guesses. Use for any non-trivial Luau work, project scaffolding, Rojo layouts, pure Core modules with headless specs, static analysis gates, \"it works in Studio but not after a sync\", flaky or intermittent bugs, remote payload mismatches, and any time a verifier must be trusted."
---

# roblox-proof-pipeline (discovery wrapper)

This is a thin wrapper so the agent runtime can discover the skill. **The canonical skill is `skills/roblox-proof-pipeline/SKILL.md`.**

Before acting:
1. Read `skills/roblox-pro-operating-system/SKILL.md` (the operating contract) if you have not already this session.
2. Read `skills/roblox-proof-pipeline/SKILL.md` completely.
3. Read every reference file it names for the current task.

Do not work from this wrapper alone.
