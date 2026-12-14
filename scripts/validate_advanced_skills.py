#!/usr/bin/env python3
"""Validate the advanced Roblox skills. Cross-platform (Python 3.8+; needs PyYAML).
Run from the repository root:  python scripts/validate_advanced_skills.py
Exit code 0 = all checks pass. Any failure exits 1 and says exactly what is wrong.
A check that cannot find its target FAILS (it never passes silently)."""
import json, os, re, sys
try:
    import yaml
except ImportError:
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ADV = ["roblox-pro-operating-system", "roblox-proof-pipeline", "roblox-combat-engine", "roblox-data-and-purchases",
       "roblox-security-hardening", "roblox-performance-engineering", "roblox-npc-ai-bots", "roblox-animation-director",
       "roblox-procedural-character-pipeline", "roblox-cinematic-cutscenes", "roblox-live-game-health"]
errors, counts = [], {"skills": 0, "wrappers": 0, "refs": 0, "luau": 0}

def fail(msg): errors.append(msg)

def frontmatter(path):
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---"):
        fail(f"{path}: missing frontmatter"); return None, text
    parts = text.split("---", 2)
    try:
        return yaml.safe_load(parts[1]), text
    except Exception as e:
        fail(f"{path}: bad YAML frontmatter: {e}"); return None, text

for name in ADV:
    d = os.path.join(ROOT, "skills", name)
    p = os.path.join(d, "SKILL.md")
    if not os.path.isfile(p):
        fail(f"missing skill file: skills/{name}/SKILL.md"); continue
    counts["skills"] += 1
    fm, text = frontmatter(p)
    if fm:
        if fm.get("name") != name: fail(f"{name}: frontmatter name {fm.get('name')!r} != folder")
        desc = fm.get("description", "")
        if not isinstance(desc, str) or len(desc) < 120: fail(f"{name}: description missing or too short to trigger reliably")
    if "\r" in text: fail(f"{name}: CRLF line endings in SKILL.md")
    if len(text.splitlines()) < 40: fail(f"{name}: SKILL.md suspiciously short")
    # every references/... path mentioned in the SKILL.md must exist
    for ref in set(re.findall(r"`(references/[A-Za-z0-9_./\-]+)`", text)):
        if not os.path.exists(os.path.join(d, ref.rstrip("/"))): fail(f"{name}: referenced file missing: {ref}")
        else: counts["refs"] += 1
    for base in (".claude/skills", ".agents/skills"):
        w = os.path.join(ROOT, base, name, "SKILL.md")
        if not os.path.isfile(w): fail(f"missing wrapper: {base}/{name}/SKILL.md"); continue
        counts["wrappers"] += 1
        wfm, wtext = frontmatter(w)
        if wfm and wfm.get("name") != name: fail(f"wrapper {base}/{name}: name mismatch")
        if f"skills/{name}/SKILL.md" not in wtext: fail(f"wrapper {base}/{name}: does not point to the canonical skill")

# Luau reference modules: strict header and a spec beside each module
for dp, _, fs in os.walk(os.path.join(ROOT, "skills")):
    for f in fs:
        if f.endswith(".luau") and not f.endswith(".spec.luau") and "elemental-kit-source" not in dp and any(os.sep + a + os.sep in dp + os.sep for a in ADV):
            counts["luau"] += 1
            src = open(os.path.join(dp, f), encoding="utf-8").read()
            if not src.startswith("--!strict"): fail(f"{os.path.relpath(os.path.join(dp, f), ROOT)}: missing --!strict")
            spec = os.path.join(dp, f.replace(".luau", ".spec.luau"))
            if not os.path.isfile(spec): fail(f"{f}: no spec file next to it")
            elif "return {" not in open(spec, encoding="utf-8").read(): fail(f"{f}: spec returns no tests")

# manifest additions
mp = os.path.join(ROOT, "skill-manifest.json")
if not os.path.isfile(mp): fail("skill-manifest.additions.json missing")
else:
    m = json.load(open(mp, encoding="utf-8"))
    missing = [a for a in ADV if a not in m.get("canonicalSkills", [])]
    if missing: fail(f"skill-manifest.json canonicalSkills lacks: {missing}")
    tracked = set(m.get("trackedTextFiles", []))
    for dp, _, fs in os.walk(os.path.join(ROOT, "skills")):
        for f in fs:
            rel = os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/")
            if any(rel.startswith(f"skills/{a}/") for a in ADV) and rel not in tracked:
                fail(f"file not listed in trackedTextFiles: {rel}")
    for t in tracked:
        if not os.path.isfile(os.path.join(ROOT, t)): fail(f"manifest lists a missing file: {t}")

for need in ("ADVANCED_SKILLS_INDEX.md", "NOTICE-ADVANCED.md"):
    if not os.path.isfile(os.path.join(ROOT, need)): fail(f"missing {need}")
if "<SyphoDev-channel>" in open(os.path.join(ROOT, "NOTICE-ADVANCED.md"), encoding="utf-8").read():
    print("WARNING: NOTICE-ADVANCED.md still has the SyphoDev channel placeholder. Add the real link before publishing.")

if errors:
    print("FAILED:"); [print(" -", e) for e in errors]; sys.exit(1)
print(f"OK: {counts['skills']} skills, {counts['wrappers']} wrappers, {counts['refs']} reference links, {counts['luau']} Luau modules with specs.")
