# Elemental Fighters v4 source kit

Extract the entire folder. Run these PowerShell commands from the folder containing this file. Use a fresh working copy because each build replaces its own generated outputs. Python 3.10 with the pinned packages is the reference environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\rebuild.py
```

Open outputs/Fighters_v4 for the four final GLBs and Tideboard. The Studio subfolder contains four caged variants, 15 individual RBXMX clips, a combined FlipJumpLand sequence, event JSON and optional Luau helpers. The build never runs Luau. The intermediate Fighters and Fighters_v3 folders are disposable. No Roblox connection, online generation service or Blender installation is needed for the main build.

For optional Blender scenes, run this from the same folder with Blender 5.3 on PATH or substitute your Blender executable's full path.

```powershell
blender --background --factory-startup --threads 3 --python-exit-code 1 --python scripts/bl4.py
```

The Python scripts are adapted from this project's build. Paths are relative, the demo rig height is stored numerically, and the obsolete intermediate run replacement is skipped. The input files include the supplied turnarounds, prepared artwork and processed Roblox body cage template data. Keep the kit private unless you have redistribution rights for all inputs. The original demo mesh, video rendering and hosted animation IDs are outside this kit.

For reuse with Codex, copy the elemental-fighters folder containing SKILL.md, assets, scripts and the two build files into your Codex skills directory. Ask Codex to use $elemental-fighters in a new writable project copy. The Python scripts also work independently.
