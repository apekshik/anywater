# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26", "scipy>=1.11", "Pillow>=10", "numba>=0.59"]
# ///
"""Build the shared beach simulation, check the fields and pack the offline player."""
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    src = Path(__file__).resolve().parent
    node = shutil.which("node")
    if not node or subprocess.run(
        [node, "-e", "require.resolve('three')"], cwd=src, stderr=subprocess.DEVNULL
    ).returncode:
        sys.exit("Install Node.js and run npm ci from the AnyWater root first.")

    # Use separate processes so each pass frees its full-resolution grids before
    # the next starts. shore.py also produces the drainage and worker inputs.
    for name in ("bake", "moisture", "detail", "sand", "sunset", "shore", "front", "foam", "check"):
        print(f"Running {name}.py", flush=True)
        subprocess.run([sys.executable, src / f"{name}.py"], cwd=src.parent, check=True)
    subprocess.run([node, src / "build.cjs"], cwd=src.parent, check=True)
    print("Open", src.parent / "out" / "shoreline" / "index.html")


if __name__ == "__main__":
    main()
