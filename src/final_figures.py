"""Figures for the final report, drawn from results/final/summary.json (run final_tables.py first).

usage: uv run --no-project --with matplotlib python src/final_figures.py
(matplotlib is not in the repo's environment). Writes PDF and PNG into results/final/.
AI-drafted (4 December 2026). Only the five runs with 8 answers per loop are drawn; the three
runs with 1 answer per loop have about 220 wrong invariants each and stay in the tables.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "results" / "final"
S = json.load(open(OUT / "summary.json"))["runs"]
RUNS = [r for r in S if r["answers per loop"] == 8]
K = ["1", "2", "5", "10", "20", "50"]
# fixed categorical order (validated: dataviz validate_palette.js, light mode, all checks pass);
# markers and end labels carry identity too, so colour is never the only cue
COL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
MK = ["o", "s", "^", "D", "v"]
GREY, INK, INK2 = "#9a9a9a", "#222222", "#666666"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
FLOOR = 0.03   # zero drawn here on the log axis and labelled 0


def save(fig, name):
    # no CreationDate, so rerunning on unchanged data leaves the PDFs byte-identical
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{name}.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


# 1. wrong invariants accepted, by bound, all loops and the 155 long loops
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
for ax, s, title in ((axes[0], "all", "All 362 loops"), (axes[1], "more", "155 loops that can make more than 10 trips")):
    for j, r in enumerate(RUNS):
        b = r[s]
        if not b["wrong"]:
            continue
        y = [max(100 * b["wrong accepted"][k] / b["wrong"], FLOOR) for k in K]
        ax.plot(range(len(K)), y, marker=MK[j], ms=5, lw=1.6, color=COL[j], label=f"{r['model']} ({b['wrong']} wrong)")
    ax.set_yscale("log")
    ax.set_xticks(range(len(K)), K)
    ax.set_yticks([FLOOR, 0.1, 0.3, 1, 3, 10, 30], ["0", "0.1", "0.3", "1", "3", "10", "30"])
    ax.minorticks_off()
    ax.axvline(3, color=GREY, lw=0.8, ls="--")
    ax.text(3.08, 40, "k = 10\n(Loop-R1: k < 10)", color=INK2, fontsize=7.5, va="top")
    ax.set_xlabel("bound k (loop trips the bounded check explores)")
    ax.set_title(title, fontsize=9.5, color=INK)
    ax.grid(True, axis="y", alpha=0.25)
axes[0].set_ylabel("wrong invariants accepted (%), log scale")
h_, l_ = axes[1].get_legend_handles_labels()   # below both panels: inside, it covered the lowest line
fig.legend(h_, l_, fontsize=7.5, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0))
fig.suptitle("The bounded check accepts few wrong invariants once k reaches 5; long loops keep a small remainder",
             fontsize=10.5, color=INK)
save(fig, "fig_bound_curve")

# 2. the opposite direction: proved invariants the check rejects or does not answer (k = 10 and 50)
fig, ax = plt.subplots(figsize=(8, 3.4))
labels = [r["model"] for r in RUNS]
yy = range(len(RUNS))
h = 0.26
for off, (key, k, col, lab) in zip((-h, 0, h), (("proved rejected", "10", INK2, "rejected at k=10"),
                                                 ("proved no answer", "10", "#84b9f3", "no answer at k=10"),
                                                 ("proved no answer", "50", "#257de0", "no answer at k=50"))):
    vals = [100 * r["all"][key][k] / r["all"]["proved"] for r in RUNS]
    bars = ax.barh([y + off for y in yy], vals, height=h * 0.9, color=col, label=lab)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2, f"{v:.1f}", va="center", fontsize=7, color=INK)
ax.set_yticks(list(yy), [f"{r['model']} ({r['all']['proved']} proved)" for r in RUNS])
ax.invert_yaxis()
ax.set_xlabel("share of UAutomizer-proved invariants (%)")
ax.legend(fontsize=7.5, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.18))  # outside: inside, it covered the longest bar
ax.set_title("Correct invariants the bounded check rejects (overflow) or never answers (time-outs grow with k)",
             fontsize=10, color=INK)
save(fig, "fig_proved_side")

# 3. picking one of 8 answers per loop
fig, ax = plt.subplots(figsize=(8, 3.4))
w = 0.26
series = [("first answer", lambda p: p["first answer proved"], "#b6d5f8"),
          ("first answer accepted at k=10", lambda p: p["first accepted at 10"]["proved"], "#519ced"),
          ("some answer (best possible)", lambda p: p["some answer proved"], "#1757ac")]
for j, (lab, f, col) in enumerate(series):
    vals = [f(r["pick"]) for r in RUNS]
    bars = ax.bar([i + (j - 1) * w for i in range(len(RUNS))], vals, width=w * 0.92, color=col, label=lab)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 4, str(v), ha="center", fontsize=7, color=INK)
ax.set_xticks(range(len(RUNS)), [r["model"].replace(" (", "\n(").replace("Wonda ", "Wonda\n") for r in RUNS], fontsize=8)
ax.set_ylabel("loops (of 362) where the pick is proved")
ax.set_ylim(0, 362)
ax.axhline(362, color=GREY, lw=0.8)
ax.legend(fontsize=7.5, frameon=False, loc="upper right")
ax.set_title("Keeping the first answer the bounded check accepts closes most of the gap to the best pick",
             fontsize=10, color=INK)
save(fig, "fig_pick_of_8")
print("wrote", sorted(p.name for p in OUT.glob("fig_*")))
