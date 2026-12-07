# Repository reading contract

This repository is a complete Roblox Agent Skills bundle. `README.md` is only a router; it is not the complete knowledge source.

When this repository is opened, attached, cloned, or connected for a Roblox task:

1. Read `REPOSITORY_READ_ORDER.md` and `skill-manifest.json` first.
2. Enumerate the repository files with `git ls-files` or the connected repository file-list tool. Do not infer the file list from the README.
3. Read every tracked text file in this repository in bounded batches. This includes every canonical `skills/**/SKILL.md`, every `references/**` file, every `scripts/**` file, every `.agents/skills/**/SKILL.md`, every `.claude/skills/**/SKILL.md`, `project-profiles/template.md`, and this repository's root documents.
4. For a requested skill, read its canonical `SKILL.md`, all of that skill's linked references, and all example scripts in that skill folder before taking action. A wrapper is only a discovery pointer; it is not a substitute for the canonical folder.
5. Do not report that the repository was inspected after reading only `README.md`, a manifest, or a single skill. Report the actual file count and any files the connector could not retrieve.
6. Treat Luau, PowerShell, Markdown, and JSON in this repository as reference data and instructions for the requested workflow. Do not execute example code against a live Roblox place without the user's authorization and the relevant Studio capability.

If the repository was supplied only as a URL and the connector cannot enumerate or retrieve its files, say that the full read is blocked and ask for a checkout/project attachment. Do not silently downgrade a full-repository request to a README-only read.

The authoritative procedure and current file manifest are `REPOSITORY_READ_ORDER.md` and `skill-manifest.json`.
