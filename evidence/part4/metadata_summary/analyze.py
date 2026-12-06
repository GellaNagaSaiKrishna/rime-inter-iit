"""Part 4 end-term: label-free checks of the locked score CSVs with the released clip metadata.

Not an official measure: agreement, word identification and pairwise ranking need the listener ratings and heard
words, which are not released. Uses only outputs.zip (locked) + part4/clips.csv + answers clip_metadata.csv.

  A. Human vs TTS separation: per criterion and language, AUC that a human recording scores above a TTS clip
     (ties count half), over all clips.
  B. Same-text pairs: same source team, language and text_id, one human and one TTS clip; share where the human
     clip scores strictly higher (a tie counts as wrong, as in the official ranking measure).
  C. Minimal pairs read by humans: the speaker reads the intended text, so the spoken word is the target word;
     share of these clips whose predicted_word is the target, and share 'unclear'.

95% CIs: Appendix A procedure (draw j of replicate r = sha256("<seed>|bootstrap|<key>|r|j") mod n, 1,000
replicates, positions 24 and 974), seed 20261203, keys part4_endterm_check/<check>/<criterion>/<lang>; units are
clips (A), same-text pairs (B) and human-read minimal-pair clips (C); ours and the baseline use the same draws.

usage: python analyze.py <clips.csv> <clip_metadata.csv> <system_scores.csv> <baseline_scores.csv> <out_dir>
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

clips_p, meta_p, ours_p, base_p, out = sys.argv[1:6]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
clips, meta = rd(clips_p), rd(meta_p)
assert set(clips.pooled_id) == set(meta.pooled_id) and len(meta) == len(clips)
info = clips.merge(meta[["pooled_id", "system_id", "text_id"]], on="pooled_id")
info["human"] = info.system_id.isin(["human", "human_recording"])
CRIT = ["naturalness", "pronunciation", "speaker_similarity"]


def wide(p):
    d = rd(p)
    s = d.pivot(index="clip_id", columns="criterion", values="score").astype(float)
    w = d[d.criterion == "pronunciation"].set_index("clip_id").predicted_word
    return s.join(w)


def auc(pos, neg):
    pos, neg = np.asarray(pos)[:, None], np.asarray(neg)[None, :]
    return float(((pos > neg) + 0.5 * (pos == neg)).mean())


SEED = "20261203"


def draws(key, n):
    return np.array([[int(hashlib.sha256(f"{SEED}|bootstrap|{key}|{r}|{j}".encode()).hexdigest(), 16) % n
                      for j in range(n)] for r in range(1, 1001)])


def ci(vals):
    v = np.sort(np.asarray(vals))
    return float(v[24]), float(v[974])


res, rows = {}, []
D = {}
for name, path in (("ours", ours_p), ("baseline", base_p)):
    d = info.set_index("pooled_id").join(wide(path))
    D[name] = d
    r = res[name] = {}
    for lang in ("hi", "ta"):
        g = d[d.language == lang]
        for c in CRIT:
            h, t = g[g.human][c].dropna(), g[~g.human][c].dropna()
            r[f"A_auc/{c}/{lang}"] = auc(h, t)
            hit = n = 0
            for _, grp in g.groupby(["source_team", "text_id"]):
                hs, ts = grp[grp.human][c].dropna(), grp[~grp.human][c].dropna()
                for a in hs:
                    for b in ts:
                        n += 1
                        hit += a > b
            r[f"B_pairs/{c}/{lang}"] = hit / n if n else None
            r[f"B_n/{c}/{lang}"] = n
        mp = g[g.human & (g.target_word != "")]
        r[f"C_target/{lang}"] = float((mp.predicted_word == mp.target_word).mean())
        r[f"C_unclear/{lang}"] = float((mp.predicted_word == "unclear").mean())
        r[f"C_n/{lang}"] = int(len(mp))
        r[f"n_human/{lang}"] = int(g.human.sum())
        r[f"n_tts/{lang}"] = int((~g.human).sum())

# CI pass: identical draws for ours and the baseline
for lang in ("hi", "ta"):
    for c in CRIT:
        ga = {k: D[k][D[k].language == lang] for k in D}
        ids = sorted(ga["ours"].index, key=lambda x: x.encode())
        dr = draws(f"part4_endterm_check/auc/{c}/{lang}", len(ids))
        for k in D:
            g = ga[k].loc[ids]
            h, sc = g.human.to_numpy(), g[c].to_numpy()
            vals = []
            for row in dr:
                hh, ss = h[row], sc[row]
                vals.append(auc(ss[hh & ~np.isnan(ss)], ss[~hh & ~np.isnan(ss)]))
            res[k][f"A_auc_ci/{c}/{lang}"] = ci(vals)
        # pairs
        pairs = {k: [] for k in D}
        for k in D:
            g = ga[k]
            for (_, _), grp in g.groupby(["source_team", "text_id"]):
                hs, ts = grp[grp.human][c].dropna(), grp[~grp.human][c].dropna()
                for (ia, a) in hs.items():
                    for (ib, b) in ts.items():
                        pairs[k].append(((ia, ib), float(a > b)))
        keys = sorted({p for p, _ in pairs["ours"]}, key=lambda t: (t[0] + "~" + t[1]).encode())
        if keys:
            dr = draws(f"part4_endterm_check/pairs/{c}/{lang}", len(keys))
            for k in D:
                m = dict(pairs[k]); v = np.array([m[p] for p in keys])
                res[k][f"B_pairs_ci/{c}/{lang}"] = ci([v[row].mean() for row in dr])
    ids = sorted(D["ours"][(D["ours"].language == lang) & D["ours"].human & (D["ours"].target_word != "")].index, key=lambda x: x.encode())
    dr = draws(f"part4_endterm_check/minimal_pairs/{lang}", len(ids))
    for k in D:
        g = D[k].loc[ids]
        tgt = (g.predicted_word == g.target_word).to_numpy().astype(float)
        unc = (g.predicted_word == "unclear").to_numpy().astype(float)
        res[k][f"C_target_ci/{lang}"] = ci([tgt[row].mean() for row in dr])
        res[k][f"C_unclear_ci/{lang}"] = ci([unc[row].mean() for row in dr])

json.dump(res, open(out / "summary.json", "w"), indent=1)
keys = [k for k in res["ours"] if "_ci/" not in k]
pd.DataFrame({"measure": keys, "ours": [res["ours"][k] for k in keys],
              "baseline": [res["baseline"][k] for k in keys]}).to_csv(out / "summary.csv", index=False)
print(pd.read_csv(out / "summary.csv").to_string(index=False))
cis = [k for k in res["ours"] if "_ci/" in k]
pd.DataFrame({"measure": cis, "ours_lo": [res["ours"][k][0] for k in cis], "ours_hi": [res["ours"][k][1] for k in cis],
              "baseline_lo": [res["baseline"][k][0] for k in cis], "baseline_hi": [res["baseline"][k][1] for k in cis]}
             ).round(3).to_csv(out / "summary_ci.csv", index=False)
print(pd.read_csv(out / "summary_ci.csv").to_string(index=False))
