"""Step 5 analysis: does OmniVoice's accent come from the enrollment prompt's language? (research_plan.md, Step 5)

Reads eval2.py's per_item.csv (results/step5) and triage.py's GOP scores (step5/triage_scores.csv), then runs the
pre-registered checks, each a paired bootstrap (2000 resamples, 95% CI) over items:
  0. validity: is p_target higher for native FLEURS recordings than for our speakers' real non-native recordings?
  1. own set:  target_lang - short_enroll  (same person, same prompt length, only the prompt language differs)
  2. FLEURS:   native - base, per enrollment -> target pair
  3. base:     p_target for English -> Hindi vs Tamil -> Hindi
Kill rule: if the CI of check 1 includes 0 for both p_target and GOP, the hypothesis is rejected for OmniVoice.

--vc: the voice-conversion comparison instead (results/vc, GOP from --gop). Per target language, each system vs
the base clone and vs the native-prompt output: does VC bring the voice back (similarity) while keeping the native
accent (p_target, GOP)? p_target is left out for Tamil, where it failed the validity check.

usage: .venv/bin/python Part-2/step5/analyze.py        ->  Part-2/step5/results.md
       .venv/bin/python Part-2/step5/analyze.py --vc   ->  Part-2/step5/vc_results.md"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--vc", action="store_true")
ap.add_argument("--gop", default="/mnt/HDD/rime/saikrishna/p2/vc_gop/triage_scores.csv", help="for --vc")
ap.add_argument("--results", help="eval2.py output dir (default: midterm phase-2/results/vc, or /step5)")
args = ap.parse_args()
RES = Path(args.results) if args.results else HERE.parent / "midterm phase-2" / "results" / ("vc" if args.vc else "step5")
PI = pd.read_csv(RES / "per_item.csv", keep_default_na=False)
G = pd.read_csv(args.gop if args.vc else HERE / "triage_scores.csv", keep_default_na=False)[["system", "item_id", "gop"]]
D = PI.merge(G, on=["system", "item_id"], how="left")
for c in ("speaker_similarity", "intelligibility", "p_target", "gop"):
    D[c] = pd.to_numeric(D[c], errors="coerce")
D["wrong_language"] = (D.detected_lang != D.target_lang).astype(float)
NAME = {"hi": "Hindi", "ta": "Tamil", "en": "English"}
rng = np.random.default_rng(0)
out = []


def boot(x):
    """mean and 95% bootstrap CI of a 1-D array"""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan, 0
    b = rng.choice(x, (2000, len(x))).mean(1)
    return x.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5), len(x)


def paired(a, b, sub=None, measures=("p_target", "gop", "speaker_similarity", "intelligibility")):
    """system a minus system b on the same items"""
    x = D[D.system == a].set_index("item_id")
    y = D[D.system == b].set_index("item_id")
    ids = x.index.intersection(y.index)
    if sub is not None:
        ids = ids.intersection(sub)
    rows = []
    for m in measures:
        mu, lo, hi, n = boot(x.loc[ids, m].values - y.loc[ids, m].values)
        rows.append({"measure": m, "diff": round(mu, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "n": n,
                     "ci_excludes_0": bool(lo > 0 or hi < 0)})
    return pd.DataFrame(rows)


def show(title, df):
    print(f"\n## {title}\n{df.to_string(index=False)}")
    out.append(f"## {title}\n\n{df.to_markdown(index=False)}\n")


if args.vc:
    SY = {"omnivoice_k0": "base clone", "omnivoice_native_k0": "native prompt (no VC)",
          "omnivoice_native+openvoice_k0": "native + OpenVoice v2", "omnivoice_native+knnvc_k0": "native + kNN-VC",
          "omnivoice+openvoice_k0": "base + OpenVoice v2 (control)",
          "omnivoice_native_closest_k0": "closest native voice (no VC)",
          "omnivoice_native_closest+openvoice_k0": "closest native + OpenVoice v2",
          "omnivoice_composed_sn_k0": "composed: speaker → native",
          "omnivoice_composed_ns_k0": "composed: native → speaker",
          "omnivoice_composed_ns_fixlen_k0": "composed: native → speaker, fixed length"}
    F = D[D.set == "fleurs"]
    rows = []
    for l in ("hi", "ta", "en"):
        for s, nm in SY.items():
            g = F[(F.system == s) & (F.target_lang == l)]
            if len(g) == 0:
                continue
            rows.append({"target": NAME[l], "system": nm, "similarity": round(g.speaker_similarity.mean(), 3),
                         "CER": round(g.intelligibility.mean(), 3),
                         "p_target": "—" if l == "ta" else round(g.p_target.mean(), 3),
                         "GOP": round(g.gop.mean(), 3), "wrong lang": int(g.wrong_language.sum()), "n": len(g)})
    show("Means per target language (FLEURS)", pd.DataFrame(rows))
    for ref in ("omnivoice_k0", "omnivoice_native_k0"):
        rr = []
        for s, nm in SY.items():
            if s == ref:
                continue
            for l in ("hi", "ta", "en"):
                ids = F[(F.target_lang == l)].item_id.unique()
                ms = ("speaker_similarity", "intelligibility", "gop") + (() if l == "ta" else ("p_target",))
                t = paired(s, ref, ids, ms).set_index("measure")
                if t.n.max() == 0:
                    continue
                rr.append({"system": nm, "target": NAME[l]} | {
                    f"Δ{m}": f"{t.loc[m, 'diff']:+.3f} [{t.loc[m, 'ci_lo']:+.3f}, {t.loc[m, 'ci_hi']:+.3f}]"
                    for m in ms})
        show(f"Paired differences vs {SY[ref]} (95% CI)", pd.DataFrame(rr).fillna("—"))
    (HERE / "vc_results.md").write_text("# VC comparison results\n\n" + "\n".join(out), encoding="utf-8")
    raise SystemExit(0)

# 0. validity of p_target: native humans vs our speakers' real non-native recordings, per target language
v = []
for l in ("hi", "ta", "en"):
    nat = D[(D.system == "fleurs_native_ref_k0") & (D.target_lang == l)]
    nat = nat[~nat.item_id.str.rsplit("_", n=1).str[1].duplicated()]  # one native recording per sentence
    own = D[(D.system == "real") & (D.target_lang == l)]
    a, b = boot(nat.p_target), boot(own.p_target)
    v.append({"target": NAME[l], "native FLEURS p_target": round(a[0], 3), "n": a[3],
              "our real non-native p_target": round(b[0], 3), "n ": b[3], "native higher": a[0] > b[0]})
show("0. Validity: is p_target higher for native speech?", pd.DataFrame(v))

# 1. the key test (own set)
own_ids = D[(D.set == "own")].item_id.unique()
t1 = paired("omnivoice_target_lang_k0", "omnivoice_short_enroll_k0")
show("1. target_lang − short_enroll (own set: same person, same length, prompt language differs)", t1)
for l in ("hi", "ta", "en"):
    ids = D[(D.set == "own") & (D.target_lang == l)].item_id.unique()
    show(f"1{l}. same, target {NAME[l]} only", paired("omnivoice_target_lang_k0", "omnivoice_short_enroll_k0", ids))
alive = t1.set_index("measure").loc[["p_target", "gop"]]
verdict = ("KEPT: the prompt language changes nativeness (CI excludes 0)"
           if ((alive.ci_lo > 0) | (alive.ci_hi < 0)).any() else "REJECTED: CI includes 0 for both p_target and GOP")
print(f"\nKill rule on check 1 -> {verdict}")
out.append(f"**Kill rule on check 1:** {verdict}\n")

# 2. native prompt vs base, per enrollment -> target pair (FLEURS)
r2 = []
for (e, l), g in D[(D.set == "fleurs") & (D.system == "omnivoice_k0")].groupby(["enroll_lang", "target_lang"]):
    t = paired("omnivoice_native_k0", "omnivoice_k0", g.item_id.unique()).set_index("measure")
    r2.append({"pair": f"{NAME[e]} → {NAME[l]}", "Δp_target": t.loc["p_target", "diff"],
               "CI": f"[{t.loc['p_target', 'ci_lo']}, {t.loc['p_target', 'ci_hi']}]", "ΔGOP": t.loc["gop", "diff"],
               "CI ": f"[{t.loc['gop', 'ci_lo']}, {t.loc['gop', 'ci_hi']}]",
               "Δsimilarity": t.loc["speaker_similarity", "diff"], "ΔCER": t.loc["intelligibility", "diff"]})
show("2. native − base (FLEURS), per enrollment → target pair", pd.DataFrame(r2))

# 3. in base, how native each pair sounds
r3 = []
for (e, l), g in D[(D.set == "fleurs") & (D.system == "omnivoice_k0")].groupby(["enroll_lang", "target_lang"]):
    m = boot(g.p_target)
    r3.append({"pair": f"{NAME[e]} → {NAME[l]}", "p_target": round(m[0], 3), "CI": f"[{m[1]:.3f}, {m[2]:.3f}]",
               "wrong language": int(g.wrong_language.sum()), "n": m[3]})
show("3. base: p_target per enrollment → target pair (FLEURS)", pd.DataFrame(r3))

# plain means per condition, for reference
summ = (D[D.system.str.startswith("omnivoice") | D.system.isin(["real", "fleurs_native_ref_k0"])]
        .groupby(["set", "system"])[["p_target", "gop", "speaker_similarity", "intelligibility", "wrong_language"]]
        .mean().round(3).reset_index())
show("Means per condition", summ)
(HERE / "results.md").write_text("# Step 5 results\n\n" + "\n".join(out), encoding="utf-8")
