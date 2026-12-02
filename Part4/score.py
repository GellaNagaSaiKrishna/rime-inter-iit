"""Part 4 official scoring: turns locked evaluator outputs + released answers into results points.

Implements "How Part 4 is evaluated", "Coverage and edge cases", "How each measure becomes points"
and Appendix A (hash-based bootstrap) of the problem statement, for our system against the baseline.

    python Part4/score.py --seed 123 \
        --set teamA <setA dir> ours_A.csv base_A.csv \
        --set teamB <setB dir> ours_B.csv base_B.csv  --out part4_results.json

A set dir holds inputs/manifest.csv and answers/{ratings,heard_words,clip_metadata}.csv.
The output CSVs are what evaluate.py wrote for that set (clip_id, criterion, score, predicted_word).

Measures and points (Scoring table of the clarified problem statement; every measure is absolute: the baseline is
reported next to ours but does not change our points):
  agreement (3)          Spearman(score, mean of the two listeners) per set x criterion x language, on clips
                         whose two ratings differ by <= 1; mean over sets, then over the six combinations.
                         Reference value: Spearman between the two listeners, averaged the same way.
                         Points = 3 x correlation / reference, kept between 0 and 3 (reference <= 0: 3 x own
                         correlation, kept between 0 and 1).
  word identification (1) accuracy of predicted_word vs the agreed heard_word on minimal-pair items. Points = accuracy.
  pairwise ranking (1)   naturalness and speaker similarity: pairs with same text_id and language, different
                         system_id, both listeners strictly preferring the same clip; tie = wrong. Points = accuracy.
Missing outputs set every Part 4 measure to 0. Each measure has a 95% bootstrap CI over items (Appendix A),
computed for ours and the baseline with the same draws.
"""
import argparse
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

CRITERIA = ["naturalness", "pronunciation", "speaker_similarity"]
RANK_CRITERIA = ["naturalness", "speaker_similarity"]
def lang_code(value):
    v = str(value).strip().lower()
    return "hi" if v.startswith("hi") else "ta" if v.startswith("ta") else None
POINTS = {"agreement": 3.0, "word_identification": 1.0, "pairwise_ranking": 1.0}
N_REPLICATES = 1000


# ---------- Appendix A ----------

def sha_int(text):
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16)


def bootstrap_draws(seed, measure, n):
    """(1000, n) array of item positions: replicate r, draw j -> sha256('seed|bootstrap|measure|r|j') mod n."""
    return np.array([[sha_int(f"{seed}|bootstrap|{measure}|{r}|{j}") % n for j in range(n)]
                     for r in range(1, N_REPLICATES + 1)], dtype=np.int64)


def utf8_sorted(ids):
    return sorted(ids, key=lambda s: s.encode("utf-8"))


def ci(values):
    """Appendix A: sorted replicate values at zero-based positions 24 and 974, no interpolation."""
    d = np.sort(np.asarray(values))
    return float(d[24]), float(d[974])


def agreement_share(x, c):
    """Share of the 3 agreement points: x / reference in [0, 1]; own value in [0, 1] when reference <= 0."""
    return float(np.clip(x / c if c > 0 else x, 0.0, 1.0))


# ---------- helpers ----------

def norm(w):
    return unicodedata.normalize("NFC", str(w)).strip() if not pd.isna(w) else ""


def spearman(a, b):
    """Spearman correlation; 0 when either vector is constant (the PS's undefined-correlation rule)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or np.ptp(a) == 0 or np.ptp(b) == 0:
        return 0.0
    ra, rb = rankdata(a), rankdata(b)
    if np.ptp(ra) == 0 or np.ptp(rb) == 0:
        return 0.0
    return float(np.corrcoef(ra, rb)[0, 1])


# ---------- loading ----------

def load_set(team, set_dir, ours_csv, base_csv):
    set_dir = Path(set_dir)
    man = pd.read_csv(set_dir / "inputs" / "manifest.csv", dtype=str, keep_default_na=False)
    meta = pd.read_csv(set_dir / "answers" / "clip_metadata.csv", dtype=str, keep_default_na=False)
    ratings = pd.read_csv(set_dir / "answers" / "ratings.csv", dtype={"clip_id": str, "rater_id": str})
    heard_path = set_dir / "answers" / "heard_words.csv"
    heard = pd.read_csv(heard_path, dtype=str, keep_default_na=False) if heard_path.exists() \
        else pd.DataFrame(columns=["clip_id", "rater_id", "heard_word"])
    for col in ["text", "reference_audio_path", "target_word", "contrast"]:
        if col not in man.columns:
            man[col] = ""
    man["lang"] = man["language"].map(lang_code)
    clips = man.merge(meta, on="clip_id", how="left")
    clips["pid"] = team + "/" + clips["clip_id"]
    clips["pair"] = [bool(norm(t)) and bool(norm(c)) for t, c in zip(clips["target_word"], clips["contrast"])]
    systems = {name: pd.read_csv(p, dtype={"clip_id": str, "criterion": str, "predicted_word": str},
                                 keep_default_na=False, na_values={"score": [""]})
               for name, p in [("ours", ours_csv), ("baseline", base_csv)]}
    return dict(team=team, clips=clips.set_index("clip_id", drop=False), ratings=ratings, heard=heard,
                systems=systems)


def score_table(sysdf, criterion):
    s = sysdf[sysdf["criterion"] == criterion].drop_duplicates("clip_id").set_index("clip_id")["score"]
    return pd.to_numeric(s, errors="coerce")


def predicted_words(sysdf):
    """clip_id -> predicted_word (first non-empty value over that clip's rows)."""
    w = sysdf.assign(pw=sysdf["predicted_word"].map(norm))
    w = w[w["pw"] != ""].drop_duplicates("clip_id")
    return w.set_index("clip_id")["pw"]


def two_listeners(ratings, criterion):
    """clip_id -> (rater ids sorted, ratings in that order), only clips with exactly two ratings."""
    r = ratings[ratings["criterion"] == criterion]
    out = {}
    for cid, g in r.groupby("clip_id"):
        if len(g) != 2:
            continue
        g = g.sort_values("rater_id", key=lambda s: s.map(lambda x: x.encode("utf-8")))
        out[cid] = (tuple(g["rater_id"]), tuple(float(v) for v in g["rating"]))
    return out


# ---------- missing outputs ----------

def missing_outputs(sets):
    """Count missing scores / predicted_words for each system. Every clip needs a score for every criterion
    (a missing score is a missing output), and every minimal-pair clip a predicted_word."""
    miss = {"ours": [], "baseline": []}
    for S in sets:
        clips = S["clips"]
        need = {crit: clips.index for crit in CRITERIA}
        for name, sysdf in S["systems"].items():
            for crit, ids in need.items():
                s = score_table(sysdf, crit).reindex(ids)
                miss[name] += [f"{S['team']}/{c}:{crit}" for c in s.index[s.isna()]]
            pw = predicted_words(sysdf).reindex(clips.index[clips["pair"]])
            miss[name] += [f"{S['team']}/{c}:predicted_word" for c in pw.index[pw.isna()]]
    return miss


# ---------- measure 1: agreement with listeners ----------

def agreement(sets, seed):
    units = []  # one per qualifying (set, language, criterion)
    coverage = []
    for S in sets:
        clips = S["clips"]
        for crit in CRITERIA:
            pairs = two_listeners(S["ratings"], crit)
            for lang in ["hi", "ta"]:
                ids = [c for c in clips.index[clips["lang"] == lang] if c in pairs
                       and abs(pairs[c][1][0] - pairs[c][1][1]) <= 1]
                ok, why = len(ids) >= 30, f"{len(ids)} usable clips"
                if ok:
                    sub = S["ratings"][(S["ratings"]["criterion"] == crit) & S["ratings"]["clip_id"].isin(ids)]
                    per_rater_varies = all(np.ptp(g["rating"]) > 0 for _, g in sub.groupby("rater_id"))
                    means = np.array([np.mean(pairs[c][1]) for c in ids])
                    la = np.array([pairs[c][1][0] for c in ids])
                    lb = np.array([pairs[c][1][1] for c in ids])
                    ok = per_rater_varies and np.ptp(means) > 0 and np.ptp(la) > 0 and np.ptp(lb) > 0
                    if not ok:
                        why += ", listener ratings constant"
                coverage.append(dict(team=S["team"], language=lang, criterion=crit, usable=len(ids), qualifies=ok,
                                     note=why))
                if not ok:
                    continue
                ids = sorted(ids, key=lambda c: clips.loc[c, "pid"].encode("utf-8"))
                vec = {n: score_table(sd, crit).reindex(ids).to_numpy(float) for n, sd in S["systems"].items()}
                units.append(dict(team=S["team"], lang=lang, crit=crit, ids=ids,
                                  human=np.array([np.mean(pairs[c][1]) for c in ids]),
                                  la=np.array([pairs[c][1][0] for c in ids]),
                                  lb=np.array([pairs[c][1][1] for c in ids]), **vec))
    if not units:
        return None, coverage

    def corr_nan0(s, h):  # a missing score cannot be ranked: treat the vector as unusable only if all missing
        s = np.where(np.isnan(s), np.nanmean(s) if np.isfinite(s).any() else 0.0, s)
        return spearman(s, h)

    def average(per_unit):  # mean over sets within (criterion, language), then over the combinations
        combos = {}
        for u, v in zip(units, per_unit):
            combos.setdefault((u["crit"], u["lang"]), []).append(v)
        return float(np.mean([np.mean(v) for v in combos.values()])), {f"{k[0]}/{k[1]}": float(np.mean(v))
                                                                         for k, v in combos.items()}

    x, x_by = average([corr_nan0(u["ours"], u["human"]) for u in units])
    b, b_by = average([corr_nan0(u["baseline"], u["human"]) for u in units])
    c, c_by = average([spearman(u["la"], u["lb"]) for u in units])

    draws = [bootstrap_draws(seed, f"part4_agreement/{u['team']}/{u['lang']}/{u['crit']}", len(u["ids"]))
             for u in units]
    reps = {"ours": [], "baseline": []}  # CI of the averaged correlation itself, as reported in the table
    for r in range(N_REPLICATES):
        xs, bs = [], []
        for u, d in zip(units, draws):
            k = d[r]
            xs.append(corr_nan0(u["ours"][k], u["human"][k]))
            bs.append(corr_nan0(u["baseline"][k], u["human"][k]))
        reps["ours"].append(average(xs)[0])
        reps["baseline"].append(average(bs)[0])
    return dict(x=x, b=b, c=c, share=agreement_share(x, c), share_baseline=agreement_share(b, c),
                ci=ci(reps["ours"]), ci_baseline=ci(reps["baseline"]),
                by_combo=dict(ours=x_by, baseline=b_by, reference=c_by), n_units=len(units)), coverage


# ---------- measure 2: word identification ----------

def word_identification(sets, seed):
    items, coverage = [], []
    for S in sets:
        clips, heard = S["clips"], S["heard"]
        pw = {n: predicted_words(sd) for n, sd in S["systems"].items()}
        agreed = {}
        for cid, g in heard.groupby("clip_id"):
            words = {norm(w) for w in g["heard_word"]}
            if len(g) >= 2 and len(words) == 1:
                agreed[cid] = words.pop()
        for lang in ["hi", "ta"]:
            ids = [c for c in clips.index[(clips["lang"] == lang) & clips["pair"]] if c in agreed]
            ok = len(ids) >= 10
            coverage.append(dict(team=S["team"], language=lang, agreed_items=len(ids), qualifies=ok))
            if not ok:
                continue
            for c in ids:
                valid = {norm(clips.loc[c, "target_word"]), norm(clips.loc[c, "contrast"]), "unclear"}
                row = dict(pid=clips.loc[c, "pid"], truth=agreed[c])
                for n in pw:
                    p = pw[n].get(c, "")
                    row[n] = float(p in valid and p == agreed[c])
                items.append(row)
    if not items:
        return None, coverage
    items.sort(key=lambda r: r["pid"].encode("utf-8"))
    xo = np.array([r["ours"] for r in items]); xb = np.array([r["baseline"] for r in items])
    d = bootstrap_draws(seed, "part4_word_identification", len(items))
    return dict(x=float(xo.mean()), b=float(xb.mean()), share=float(xo.mean()), share_baseline=float(xb.mean()),
                ci=ci(xo[d].mean(1)), ci_baseline=ci(xb[d].mean(1)), n_items=len(items)), coverage


# ---------- measure 3: pairwise ranking ----------

def ranking_pairs(S, crit):
    clips, pairs = S["clips"], two_listeners(S["ratings"], crit)
    scores = {n: score_table(sd, crit) for n, sd in S["systems"].items()}
    out = []
    for (lang, tid), g in clips[clips["text_id"].map(norm) != ""].groupby(["lang", "text_id"]):
        ids = list(g.index)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                if clips.loc[a, "system_id"] == clips.loc[b, "system_id"] or a not in pairs or b not in pairs:
                    continue
                if crit == "speaker_similarity" and (norm(clips.loc[a, "reference_audio_path"]) == "" or
                                                     norm(clips.loc[a, "reference_audio_path"]) !=
                                                     norm(clips.loc[b, "reference_audio_path"])):
                    continue
                (ra, va), (rb, vb) = pairs[a], pairs[b]
                if set(ra) == set(rb):  # same two listeners: compare each listener with themself
                    vb = tuple(vb[rb.index(r)] for r in ra)
                diffs = [p - q for p, q in zip(va, vb)]
                if not (all(d > 0 for d in diffs) or all(d < 0 for d in diffs)):
                    continue
                truth = np.sign(diffs[0])
                pid = "~".join(utf8_sorted([clips.loc[a, "pid"], clips.loc[b, "pid"]]))
                row = dict(pid=pid, lang=lang)
                for n, s in scores.items():
                    sa, sb = s.get(a, np.nan), s.get(b, np.nan)
                    row[n] = float(not (np.isnan(sa) or np.isnan(sb)) and np.sign(sa - sb) == truth)
                out.append(row)
    return out


def pairwise_ranking(sets, seed):
    per_crit, coverage = {}, []
    for crit in RANK_CRITERIA:
        rows = []
        for S in sets:
            pr = ranking_pairs(S, crit)
            for lang in ["hi", "ta"]:
                sub = [r for r in pr if r["lang"] == lang]
                ok = len(sub) >= 10
                coverage.append(dict(team=S["team"], language=lang, criterion=crit, usable_pairs=len(sub),
                                     qualifies=ok))
                if ok:
                    rows += sub
        if rows:
            rows.sort(key=lambda r: r["pid"].encode("utf-8"))
            per_crit[crit] = (np.array([r["ours"] for r in rows]), np.array([r["baseline"] for r in rows]))
    if not per_crit:
        return None, coverage
    x = float(np.mean([o.mean() for o, _ in per_crit.values()]))
    b = float(np.mean([bb.mean() for _, bb in per_crit.values()]))
    ro, rb = [], []
    for crit, (o, bb) in per_crit.items():
        d = bootstrap_draws(seed, f"part4_pairwise_ranking/{crit}", len(o))
        ro.append(o[d].mean(1))
        rb.append(bb[d].mean(1))
    return dict(x=x, b=b, share=x, share_baseline=b, ci=ci(np.mean(ro, axis=0)), ci_baseline=ci(np.mean(rb, axis=0)),
                by_criterion={k: dict(ours=float(o.mean()), baseline=float(bb.mean()),
                                                                         n_pairs=len(o))
                                                              for k, (o, bb) in per_crit.items()}), coverage


# ---------- points ----------

def allocate_points(available):
    pts = dict(POINTS)
    if not available["agreement"]:
        rest = [m for m in ["word_identification", "pairwise_ranking"] if available[m]]
        return {m: (5.0 / len(rest) if m in rest else 0.0) for m in POINTS} if rest else None
    for m in ["word_identification", "pairwise_ranking"]:
        if not available[m]:
            pts["agreement"] += pts[m]
            pts[m] = 0.0
    return pts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", required=True, help="published nonnegative integer seed")
    ap.add_argument("--set", nargs=4, action="append", required=True,
                    metavar=("TEAM_ID", "SET_DIR", "OURS_CSV", "BASELINE_CSV"))
    ap.add_argument("--out", type=Path, help="write the full result as JSON")
    args = ap.parse_args()

    # Appendix A worked example: seed 123, facts_and_names, r=1, n=10 -> positions 0, 8, 1
    assert [sha_int(f"123|bootstrap|facts_and_names|1|{j}") % 10 for j in range(3)] == [0, 8, 1]

    sets = [load_set(*s) for s in args.set]
    missing = missing_outputs(sets)
    any_missing = bool(missing["ours"])  # only our own missing outputs zero our points

    results, coverage = {}, {}
    results["agreement"], coverage["agreement"] = agreement(sets, args.seed)
    results["word_identification"], coverage["word_identification"] = word_identification(sets, args.seed)
    results["pairwise_ranking"], coverage["pairwise_ranking"] = pairwise_ranking(sets, args.seed)

    pts = allocate_points({m: r is not None for m, r in results.items()})
    total, table = 0.0, []
    if pts is None:
        total = 2.5
        print("no measure has qualifying data: neutral 2.5 / 5")
    for m, r in results.items():
        if r is None:
            table.append(dict(measure=m, note="no qualifying data"))
            continue
        r.update(points_max=pts[m], points=0.0 if any_missing else pts[m] * r["share"],
                 points_baseline=pts[m] * r["share_baseline"])
        total += r["points"]
        table.append(dict(measure=m, ours=round(r["x"], 4), baseline=round(r["b"], 4),
                          reference=round(r["c"], 4) if "c" in r else None,
                          ci_lo=round(r["ci"][0], 4), ci_hi=round(r["ci"][1], 4),
                          baseline_ci=f"[{r['ci_baseline'][0]:.4f}, {r['ci_baseline'][1]:.4f}]",
                          points=f"{r['points']:.2f}/{pts[m]:.2f}", baseline_points=f"{r['points_baseline']:.2f}"))

    pd.set_option("display.width", 200)
    for m, cov in coverage.items():
        print(f"\n[coverage: {m}]\n" + pd.DataFrame(cov).to_string(index=False))
    for m in ["agreement", "pairwise_ranking"]:
        if results[m]:
            print(f"\n[{m} breakdown]\n" + json.dumps(results[m].get("by_combo") or results[m].get("by_criterion"),
                                                     indent=1))
    if any(missing.values()):
        print(f"\nMISSING OUTPUTS -> every Part 4 measure scores 0: "
              f"ours {len(missing['ours'])} (e.g. {missing['ours'][:3]}), "
              f"baseline {len(missing['baseline'])} (e.g. {missing['baseline'][:3]})")
    print("\n" + pd.DataFrame(table).to_string(index=False))
    print(f"\nPart 4 results points: {total:.2f} / 5")

    if args.out:
        args.out.write_text(json.dumps(dict(seed=args.seed, total=total, results=results, coverage=coverage,
                                            missing={k: len(v) for k, v in missing.items()}),
                                       indent=1, default=lambda o: list(o) if isinstance(o, tuple) else str(o)))


if __name__ == "__main__":
    sys.exit(main())
