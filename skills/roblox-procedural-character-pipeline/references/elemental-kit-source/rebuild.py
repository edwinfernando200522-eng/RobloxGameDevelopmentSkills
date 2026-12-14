from pathlib import Path
import os, runpy, shutil, sys

here = Path(__file__).resolve().parent
os.chdir(here.parent)
if not __debug__:
    sys.exit("Use Python without -O to keep validation enabled.")
Path("outputs").mkdir(exist_ok=True)
for step in ["final_char", "export4", "rb4", "post4", "board", "check4"]:
    print("Running", step, flush=True)
    runpy.run_path(str(here / (step + ".py")), run_name="__main__")
shutil.copyfile(here / "preview.luau", "outputs/Fighters_v4/Studio/Preview.luau")
