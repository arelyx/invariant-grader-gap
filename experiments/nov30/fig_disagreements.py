"""Draft figure: every answer on which the bound-10 check and UAutomizer disagree, by cause.
Counts are answers (not distinct invariants). Sources: nov23 report sections 3.1, 3.2, 3.5, 3.6, 3.8
and proved_rejected_base.jsonl in this folder. AI-drafted."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
groups = ["Four Qwen3 models\n(11 Nov data)\naccepted, but refuted", "Three base models\naccepted, but refuted",
          "Four Qwen3 models\n(11 Nov data)\nrejected, but proved", "Three base models\nrejected, but proved"]
cats = [("pointer compared with 0 using < (undefined in C)", "#999999", [23, 0, 0, 0]),
        ("on the program with a 20-trip inner loop", "#7570b3", [8, 12, 0, 0]),
        ("strict limit on the loop's own counter (counter < N)", "#d95f02", [0, 16, 0, 0]),
        ("other limit that first fails on trip 61", "#e6ab02", [0, 5, 0, 0]),
        ("integer overflow (the tools give an int different sizes)", "#1b9e77", [0, 0, 34, 16])]
fig, ax = plt.subplots(figsize=(9, 4.4)); left = [0] * 4
for lab, col, v in cats:
    ax.barh(range(4), v, left=left, color=col, label=lab)
    for i, x in enumerate(v):
        if x: ax.text(left[i] + x / 2, i, str(x), ha="center", va="center", fontsize=9, color="white")
    left = [a + b for a, b in zip(left, v)]
ax.set_yticks(range(4)); ax.set_yticklabels(groups, fontsize=8); ax.invert_yaxis()
ax.set_xlabel("answers on which the bound-10 check and UAutomizer disagree"); ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=2, frameon=False)
ax.set_title("Disagreements between the bound-10 check and UAutomizer, by cause", fontsize=10)
fig.tight_layout(); fig.savefig("fig_disagreements.png", dpi=160); fig.savefig("fig_disagreements.pdf")
