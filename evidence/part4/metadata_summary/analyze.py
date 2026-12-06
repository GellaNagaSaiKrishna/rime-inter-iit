"""Part 4 end-term: label-free checks of the locked score CSVs with the released clip metadata.

Not an official measure: agreement, word identification and pairwise ranking need the listener ratings and heard
words, which are not released. Uses only outputs.zip (locked) + part4/clips.csv + answers clip_metadata.csv.

  A. Human vs TTS separation: per criterion and language, AUC that a human recording scores above a TTS clip
     (ties count half), over all clips.
  B. Same-text pairs: same source team, language and text_id, one human and one TTS clip; share where the human
     clip scores strictly higher (a tie counts as wrong, as in the official ranking measure).
  C. Minimal pairs read by humans: the speaker reads the intended text, so the spoken word is the target word;
     share of these clips whose predicted_word is the target, and share 'unclear'.

usage: python analyze.py <clips.csv> <clip_metadata.csv> <system_scores.csv> <baseline_scores.csv> <out_dir>
"""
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


res, rows = {}, []
for name, path in (("ours", ours_p), ("baseline", base_p)):
    d = info.set_index("pooled_id").join(wide(path))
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

json.dump(res, open(out / "summary.json", "w"), indent=1)
keys = list(res["ours"])
pd.DataFrame({"measure": keys, "ours": [res["ours"][k] for k in keys],
              "baseline": [res["baseline"][k] for k in keys]}).to_csv(out / "summary.csv", index=False)
print(pd.read_csv(out / "summary.csv").to_string(index=False))
