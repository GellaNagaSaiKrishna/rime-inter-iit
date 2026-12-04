"""End-term run wrapper, added after the freeze. Runs the frozen infer_frontend.py unchanged, with one guard.

The frozen date rule in rules_frontend.py reads any d/m as a date, so a house number such as "H.No. 2/14" (released
reply 2259/hien_045) becomes month 14 and raises IndexError, which stops the whole run. This wrapper leaves a d/m
match unchanged when it is not a valid date (day not 1-31 or month not 1-12); every valid date goes through the
frozen code. No frozen file is modified.

usage (from Part3/, same arguments as infer_frontend.py):
python infer_frontend_guarded.py --adapter lora_out --inputs eval/inputs.jsonl --out eval/system_rewrites.jsonl
"""
import os, runpy, sys
sys.path.insert(0, os.getcwd())                     # run from inside Part3/
import rules_frontend as R

_frozen_date = R.date
def _guarded_date(d, mo, y, L):
    if not (1 <= int(d) <= 31 and 1 <= int(mo) <= 12):
        return f"{d}/{mo}" + (f"/{y}" if y else "")
    return _frozen_date(d, mo, y, L)
R.date = _guarded_date                              # the RULES lambdas look 'date' up in rules_frontend at call time

if __name__ == "__main__":
    sys.argv = ["infer_frontend.py"] + sys.argv[1:]
    runpy.run_path("infer_frontend.py", run_name="__main__")
