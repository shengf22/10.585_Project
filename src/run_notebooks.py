"""Execute the original notebooks without changing their files.

Notebook 2 expects a preloaded ``D``. This launcher supplies that missing
initialization; all notebook cells otherwise run exactly as written.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def prepare(namespace):
    """Supply Notebook 2's dataset in a fresh interactive kernel."""
    import pandas as pd

    namespace["D"] = pd.read_hdf(ROOT / "data.h5", "df")


def run_one(path):
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output
    import matplotlib.pyplot as plt

    before = hashlib.sha256(path.read_bytes()).hexdigest()
    shell = InteractiveShell.instance()
    if path.name.startswith("02_"):
        prepare(shell.user_ns)
    # Match the inline notebook backend's release of displayed figures.
    plt.show = lambda *args, **kwargs: plt.close("all")
    notebook = json.loads(path.read_text())
    try:
        for index, cell in enumerate(notebook["cells"]):
            if cell["cell_type"] != "code":
                continue
            print(f"{path.name}: cell {index}", flush=True)
            with capture_output() as captured:
                result = shell.run_cell("".join(cell["source"]), store_history=False)
            if captured.stdout:
                print(captured.stdout, end="", flush=True)
            if captured.stderr:
                print(captured.stderr, end="", file=sys.stderr, flush=True)
            result.raise_error()
            plt.close("all")
    finally:
        after = hashlib.sha256(path.read_bytes()).hexdigest()
        if before != after:
            raise RuntimeError(f"Notebook changed during execution: {path}")
    print(f"Completed {path.name}; notebook file unchanged.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", nargs="?", choices=("01", "02", "03", "04"))
    parser.add_argument(
        "--prepare", action="store_true",
        help="Load D into the current IPython kernel, for Notebook 2.",
    )
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.prepare:
        from IPython import get_ipython

        shell = get_ipython()
        if shell is None:
            parser.error("Use %run src/run_notebooks.py --prepare inside Notebook 2.")
        prepare(shell.user_ns)
        print("D is loaded. Run Notebook 2's original cells in order.")
        return
    os.environ.setdefault("MPLBACKEND", "Agg")
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "src/.cache/matplotlib"))
    if args.notebook:
        run_one(next(ROOT.glob(f"{args.notebook}_*.ipynb")))
    else:
        # Separate processes give every notebook a fresh kernel and plot style.
        for number in ("01", "02", "03", "04"):
            subprocess.run([sys.executable, str(Path(__file__).resolve()), number], check=True)


if __name__ == "__main__":
    main()
