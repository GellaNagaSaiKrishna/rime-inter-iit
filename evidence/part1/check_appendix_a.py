"""Independent re-derivation of the Part 1 200+200 pair samples from Appendix A (not using the frozen sampler)."""
import csv, hashlib, sys
seed, pipe_m, base_m, submitted = sys.argv[1:5]
SEED = open(seed).read() if not seed.isdigit() else seed
assert SEED == str(int(SEED)), "seed must be decimal, no leading zeros / newline"

def appendix_a(ids, selection, m):
    assert len(ids) == len(set(ids)), "IDs not unique"
    key = lambda i: (int(hashlib.sha256(f"{SEED}|{selection}|{i}".encode("utf-8")).hexdigest(), 16), i.encode("utf-8"))
    return sorted(ids, key=key)[:m]

rd = lambda p: list(csv.DictReader(open(p, encoding="utf-8", newline="")))
sub = rd(submitted)
ok = True
for name, man, sel in (("pipeline", pipe_m, "part1_pipeline_pairs"), ("baseline", base_m, "part1_baseline_pairs")):
    rows = {r["pair_id"]: r for r in rd(man)}
    exp = appendix_a(list(rows), sel, 200)
    got = [r for r in sub if r["pipeline"] == name]
    gids = [r["pair_id"] for r in got]
    same_set, same_order = set(exp) == set(gids), exp == gids
    fields = all(r["transcript"] == rows[r["pair_id"]]["transcript"] and r["audio_sha256"] == rows[r["pair_id"]]["audio_sha256"]
                 for r in got if r["pair_id"] in rows)
    print(f"{name}: manifest {len(rows)} pairs | submitted {len(gids)} | expected 200 | "
          f"same set: {same_set} | same order: {same_order} | transcript+audio_sha match manifest: {fields}")
    if not same_set:
        print("  missing:", sorted(set(exp) - set(gids))[:5], " extra:", sorted(set(gids) - set(exp))[:5])
    ok &= same_set and fields
print("SEED", SEED, "| RESULT:", "PASS" if ok else "FAIL")
