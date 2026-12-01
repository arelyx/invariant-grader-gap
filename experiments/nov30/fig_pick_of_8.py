"""Draft figure: picking one of 8 answers per loop with the bound-10 check as the filter.
Reads loopsets.json (all 362 loops). AI-drafted; pointer cases are not set aside here."""
import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
d = json.load(open("loopsets.json"))["pick"]
models = [("Wonda Qwen3-4B", "Wonda Qwen3-4B"), ("Llama-3.2-1B", "Llama-3.2-1B"), ("Qwen2.5-Coder-1.5B", "Qwen2.5-Coder-1.5B"), ("Qwen3-1.7B (lake)", "Qwen3-1.7B, new run")]
fig, ax = plt.subplots(figsize=(8.5, 4)); w = 0.2
for j, (key, col, lab) in enumerate((("first", "#999999", "take the first answer: proved"),
                                     ("k10", "#1b9e77", "take the first answer the bound-10 check accepts: proved"),
                                     ("bad", "#d95f02", "same pick, but UAutomizer refutes it"),
                                     ("any proved", "#7570b3", "best possible: some answer is proved"))):
    ys = []
    for m, _ in models:
        r = d[f"{m} | all"]
        ys.append(r["first"] if key == "first" else r["k10"]["good"] if key == "k10" else r["k10"]["bad"] if key == "bad" else r["any proved"])
    xs = [i + (j - 1.5) * w for i in range(len(models))]
    ax.bar(xs, ys, w, color=col, label=lab)
    for x, y in zip(xs, ys): ax.text(x, y + 3, str(y), ha="center", fontsize=8)
ax.set_xticks(range(len(models))); ax.set_xticklabels([l for _, l in models], fontsize=9)
ax.set_ylabel("loops, of 362"); ax.set_ylim(0, 390); ax.legend(fontsize=8, loc="upper right")
ax.set_title("Picking one of 8 answers per loop", fontsize=10)
fig.tight_layout(); fig.savefig("fig_pick_of_8.png", dpi=160); fig.savefig("fig_pick_of_8.pdf")
