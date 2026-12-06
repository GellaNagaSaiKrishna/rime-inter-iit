"""Report figure part2_endterm.pdf from the locked-output checks.
(a) Whisper p(target) per target language, stock OmniVoice vs ours (v1); (b) official CER on plain-text items and on
items with digits or symbols.

usage: python make_figure.py <checks.json> <font.otf> <out.pdf>
"""
import json
import sys

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

checks, font, out = sys.argv[1], sys.argv[2], sys.argv[3]
font_manager.fontManager.addfont(font)
plt.rcParams.update({"font.family": font_manager.FontProperties(fname=font).get_name(), "font.size": 8,
                     "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
C = json.load(open(checks, encoding="utf-8"))
R, D = C["results"], C["digit_split_official_cer"]
GREY, BLACK = "0.6", "0.0"

fig, (a, b) = plt.subplots(1, 2, figsize=(3.14, 1.69), gridspec_kw={"width_ratios": [1.45, 1]})
langs = [("hi", "Hindi"), ("ta", "Tamil"), ("en", "English")]
for i, (l, name) in enumerate(langs):
    y = len(langs) - 1 - i
    s, o = R[f"p_target/baseline/{l}"]["value"], R[f"p_target/system/{l}"]["value"]
    a.plot([s, o], [y, y], color="0.82", lw=3, zorder=1)
    a.scatter([s], [y], color=GREY, s=14, zorder=2, label="stock OmniVoice" if i == 0 else None)
    a.scatter([o], [y], color=BLACK, s=14, zorder=3, label="ours (v1)" if i == 0 else None)
    a.annotate(f"{s:.3f}", (s, y), xytext=(0, -9), textcoords="offset points", ha="center", fontsize=6.5, color="0.35")
    a.annotate(f"{o:.3f}", (o, y), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=6.5)
a.set_yticks(range(len(langs)))
a.set_yticklabels([n for _, n in langs][::-1])
a.set_ylim(-0.6, 3.25)
a.set_xlim(0.82, 0.98)
a.set_xticks([0.85, 0.90, 0.95])
a.grid(axis="x", color="0.9", lw=0.6)
a.set_xlabel("Whisper p(target)")
a.set_title("(a) language identity, higher better", fontsize=8, loc="left")
a.legend(loc="upper left", fontsize=6.5, frameon=False, handletextpad=0.1, borderaxespad=0.0, ncol=2, columnspacing=0.6, markerscale=0.7)

x = [0, 1]
w = 0.38
for j, (cond, col, lab) in enumerate([("baseline", GREY, "stock"), ("system", BLACK, "ours")]):
    vals = [D[cond]["cer_plain_items"], D[cond]["cer_digit_items"]]
    pos = [k + (j - 0.5) * w for k in x]
    b.bar(pos, vals, w, color=col, edgecolor="black", lw=0.5)
    for p, v in zip(pos, vals):
        b.annotate(f"{v:.2f}", (p, v), xytext=(0, 1.5), textcoords="offset points", ha="center", fontsize=5.8)
n_p, n_d = D["system"]["n_plain_items"], D["system"]["n_digit_items"]
b.set_xticks(x)
b.set_xticklabels([f"plain\n({n_p})", f"digits/\nsymbols ({n_d})"])
b.set_ylim(0, 0.55)
b.set_title("(b) CER by item type", fontsize=8, loc="left")
fig.tight_layout(pad=0.3, w_pad=0.8)
fig.savefig(out)
print("wrote", out)
