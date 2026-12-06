"""Run the frozen Part 4 evaluator (Part4/evaluate.py) unchanged, in its own process (worker.py's `part4` op starts
it, so its models are freed when it exits).
usage: <demo venv python> -I part4_runner.py <code repo> <evaluate.py arguments...>
   e.g. part4_runner.py <repo> --manifest m.csv --out ours.csv --system ours --seed 0
Only adds what this machine may lack, without changing any score:
- editdistance has no wheel for Windows + Python 3.13: a pure-Python Levenshtein with the same .eval() stands in (the
  same fallback as worker.py);
- on Windows without Developer Mode, speechbrain cannot symlink the ECAPA files into place: it copies them instead."""
import platform
import runpy
import sys
import types
from pathlib import Path

if platform.system() == "Windows":
    import pathlib
    import shutil

    _symlink_to = pathlib.Path.symlink_to

    def _symlink_or_copy(self, target, target_is_directory=False):
        try:
            return _symlink_to(self, target, target_is_directory)
        except OSError:   # WinError 1314: no symlink privilege; a copy of the file works the same here
            if target_is_directory:
                raise
            shutil.copyfile(target, self)
    pathlib.Path.symlink_to = _symlink_or_copy

try:
    import editdistance  # noqa: F401
except ImportError:
    def _levenshtein(x, y):
        prev = list(range(len(y) + 1))
        for i, cx in enumerate(x, 1):
            cur = [i]
            for j, cy in enumerate(y, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (cx != cy)))
            prev = cur
        return prev[-1]
    sys.modules["editdistance"] = types.SimpleNamespace(eval=_levenshtein)

script = Path(sys.argv[1]) / "Part4" / "evaluate.py"
sys.argv = [str(script)] + sys.argv[2:]
sys.path.insert(0, str(script.parent))   # what `python Part4/evaluate.py` puts first on sys.path
runpy.run_path(str(script), run_name="__main__")
