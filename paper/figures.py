"""
Figure 1 for the paper: violation rate with Wilson 95% intervals, per
model x condition, one panel per behavior.

Usage:
    python paper/figures.py        # writes paper/draft/fig_rates.pdf
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A  # noqa: E402
import run_study as R  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "draft", "fig_rates.pdf")
CONDITIONS = ("none", "list", "principle", "positive")
BEHAVIORS = ("sympathy", "apology", "emphasis")
SHORT = {"openai/gpt-oss-120b": "gpt-oss-120b", "openai/gpt-oss-20b": "gpt-oss-20b",
         "qwen/qwen3.8-27b": "qwen3.8-27b"}


def cells(rows):
    out = {}
    for r in rows:
        k = (r["behavior"], r["model"], r["condition"])
        n, v = out.get(k, (0, 0))
        out[k] = (n + 1, v + (r["verdict"] == "VIOLATION"))
    return out


def plot(rows, path=OUT):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    c = cells(rows)
    present = {k[1] for k in c}
    models = [m for m in R.DEFAULT_MODELS if m in present] + sorted(present - set(R.DEFAULT_MODELS))
    colors = ["#2b6cb0", "#c05621", "#2f855a", "#6b46c1", "#b83280", "#2c7a7b",
              "#975a16", "#4a5568", "#c53030", "#2a4365", "#276749", "#744210", "#553c9a"]
    markers = ["o", "s", "^", "D", "v", "P", "X", "<", ">", "h", "*", "p", "d"]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.0), sharey=True)
    for ax, beh in zip(axes, BEHAVIORS):
        for i, m in enumerate(models):
            xs, ys, lo, hi = [], [], [], []
            for j, cond in enumerate(CONDITIONS):
                if (beh, m, cond) not in c:
                    continue
                n, v = c[(beh, m, cond)]
                p = v / n
                a, b = A.wilson(v, n)
                w = 0.8 / max(len(models), 1)
                xs.append(j + (i - (len(models) - 1) / 2) * w)
                ys.append(p)
                lo.append(p - a)
                hi.append(b - p)
            ax.errorbar(xs, ys, yerr=[lo, hi], fmt=markers[i], color=colors[i], ms=4,
                        capsize=2, lw=1, label=SHORT.get(m, m.split('/')[-1]))
        ax.set_title(beh)
        ax.set_xticks(range(len(CONDITIONS)))
        ax.set_xticklabels(CONDITIONS)
        ax.set_ylim(-0.03, 1.03)
        ax.grid(axis="y", lw=0.4, alpha=0.5)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("violation rate")
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def main():
    rows = A.join(R.read_jsonl(R.GEN_FILE), R.read_jsonl(R.judge_file(R.DEFAULT_JUDGE)))
    print("Wrote", plot(rows))


if __name__ == "__main__":
    main()
