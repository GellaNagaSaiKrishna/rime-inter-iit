"""Released Part 2 items.csv -> one folder per team in the layout the frozen build_dev.py --test-sets reads.
Only splits and renames: <out>/<team>/inputs/{enrollment.csv, sentences.csv, <clip>}. build_dev.py names each item
<team>/<item_id>, which is the pooled ID, so IDs that repeat across teams stay distinct. Texts are unchanged.
usage: python convert_test_items.py <released>/part2 <out dir>   (prints the team folders for --test-sets)"""
import csv, shutil, sys
from pathlib import Path
src, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = list(csv.DictReader(open(src / "items.csv", encoding="utf-8-sig")))
assert len({r["pooled_id"] for r in rows}) == len(rows) == 75, "expected 75 unique pooled IDs"
teams = {}
for r in rows:
    team, spk = r["pooled_speaker_id"].split("/")
    assert r["pooled_id"] == f"{r['source_team']}/{r['item_id']}" and team == r["source_team"]
    t = teams.setdefault(team, {"enr": {}, "sent": []})
    t["enr"][spk] = (Path(r["enrollment_audio"]).name, r["enrollment_language"], r["enrollment_audio"])
    t["sent"].append([r["item_id"], spk, r["target_language"], r["text"]])
for team, t in sorted(teams.items()):
    inp = out / team / "inputs"
    inp.mkdir(parents=True, exist_ok=True)
    with open(inp / "enrollment.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["speaker_id", "enrollment_file", "enrollment_language"])
        for spk, (name, lang, rel) in sorted(t["enr"].items()):
            shutil.copyfile(src / rel, inp / name); w.writerow([spk, name, lang])
    with open(inp / "sentences.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["sentence_id", "speaker_id", "language", "text"]); w.writerows(t["sent"])
got = {f"{team}/{s[0]}": s[3] for team, t in teams.items() for s in t["sent"]}
assert got == {r["pooled_id"]: r["text"] for r in rows}, "items or texts changed"
print(" ".join(str(out / team) for team in sorted(teams)))
