"""Draft figure: share of wrong invariants the bounded check accepts, by bound, per model,
on all 362 loops and on the 155 loops that can make more than 10 trips. Reads loopsets.json.
AI-drafted; pointer cases set aside."""
import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
d = json.load(open("loopsets.json"))["sets"]
K = ["1", "2", "5", "10", "20", "50"]
series = [("earlier four (11 Nov data)", "Four Qwen3 models, 11 Nov data", "#555555", "o"),
          ("Llama-3.2-1B", "Llama-3.2-1B", "#1b9e77", "s"), ("Qwen2.5-Coder-1.5B", "Qwen2.5-Coder-1.5B", "#d95f02", "^"),
          ("Qwen3-1.7B (lake)", "Qwen3-1.7B, new run", "#7570b3", "D")]
fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
for ax, s, title in ((axes[0], "all", "All 362 loops"), (axes[1], "more", "155 loops that can make more than 10 trips")):
    for g, lab, col, mk in series:
        w = d[g][s]["wrong"]; y = [max(100 * d[g][s]["accepted"][k] / w, 0.03) for k in K]
        ax.plot(range(len(K)), y, marker=mk, color=col, label=f"{lab} ({w} wrong)")
    ax.set_yscale("log"); ax.set_xticks(range(len(K))); ax.set_xticklabels(K)
    ax.set_xlabel("bound (loop trips the check looks at)"); ax.set_title(title, fontsize=10)
    ax.set_yticks([0.03, 0.1, 0.3, 1, 3, 10, 30]); ax.set_yticklabels(["0", "0.1", "0.3", "1", "3", "10", "30"])
    ax.grid(True, which="major", alpha=0.3); ax.legend(fontsize=7.5)
axes[0].set_ylabel("wrong invariants accepted (%), log scale")
fig.suptitle("Wrong invariants accepted by the bounded check (pointer comparisons set aside)", fontsize=11)
fig.tight_layout(); fig.savefig("fig_bound_curve_models.png", dpi=160); fig.savefig("fig_bound_curve_models.pdf")
