# Repository read order

This document exists because a GitHub URL can be attached as a source without automatically loading every file. Use this procedure whenever the repository is used by Codex, Claude, ChatGPT, or another coding agent.

## Required behavior

`README.md` is a summary, not a substitute for the repository. A full-read request means retrieving and reading the contents of every tracked text file, not merely opening the README, listing filenames, or reading one build skill.

Binary files may be skipped only if they exist; this repository currently contains text, Luau, PowerShell, and JSON/Markdown resources. If a connector cannot retrieve a file, record its path and stop short of claiming complete understanding.

## Advanced tier (read first)

Before the procedure below, read `ADVANCED_SKILLS_INDEX.md` and `skills/roblox-pro-operating-system/SKILL.md`; they govern every task. `NOTICE-ADVANCED.md` records provenance and licences. The advanced skills and their references are tracked files and are covered by the full-read steps below.

## Procedure

1. Enumerate with `git ls-files` (or the connector's equivalent).
2. Read this file, `AGENTS.md`/`CLAUDE.md`, `skill-manifest.json`, and `README.md`.
3. Read all files under `.agents/skills/` and `.claude/skills/` to discover every entrypoint.
4. Read every canonical `skills/**/SKILL.md`.
5. Read every canonical `skills/**/references/**` file and every canonical `skills/**/scripts/**` example/helper.
6. Read `project-profiles/template.md` and `scripts/validate-roblox-skills.ps1`.
7. For a requested skill, re-check the selected skill's full folder and follow only references relevant to the current task after the full audit.
8. Before acting, report: files enumerated, text files read, files unavailable, and the selected skill(s).

## Local retrieval examples

PowerShell:

```powershell
$files = git ls-files
foreach ($file in $files) {
    $path = Join-Path (Get-Location) $file
    if (Test-Path -LiteralPath $path -PathType Leaf) {
        Get-Content -LiteralPath $path -Raw
    }
}
```

PowerShell commands can be batched by folder to avoid truncating a tool response, but batching must not become selective reading. Keep a checklist from `git ls-files` and mark each path after its contents were retrieved.

Bash:

```bash
while IFS= read -r file; do
  printf '\n===== %s =====\n' "$file"
  sed -n '1,$p' "$file"
done < <(git ls-files)
```

## Skill loading contract

The `.agents/skills/` and `.claude/skills/` files are discovery wrappers. They intentionally point to canonical skills under `skills/`; agents must continue into the canonical folder. Do not stop after reading a wrapper or `SKILL.md` if that skill links to references or example scripts.

The two long implementation examples are part of the source of truth:

- `skills/roblox-character-animation/scripts/dense_animation_engine.luau`
- `skills/roblox-terrain-builder/scripts/island_terrain_generator.luau`

Read them when performing a full repository audit or when the corresponding skill is selected. They are reference code, not automatic permission to mutate a place.
