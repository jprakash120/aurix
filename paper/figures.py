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


OUT_MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iclr", "fig_models.pdf")
CLASS_MARK = {"removes": "", "partial": " (partial)", "displaces": " (displaces)", "no baseline": " (no baseline)"}


def plot_models(stats, path=OUT_MODELS):
    """Figure 2: sympathy rate per model under none, list and principle, sorted
    by how much the list lowered it; displacing models highlighted."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    stats = sorted(stats, key=lambda s: (s["list"] - s["none"]))
    fig, ax = plt.subplots(figsize=(6.4, 0.28 * len(stats) + 0.9))
    for y, s in enumerate(stats):
        hot = s["class"] in ("displaces", "partial")
        ax.plot([s["none"], s["list"]], [y, y], color="#c05621" if hot else "#a0aec0", lw=1.6, zorder=1)
        ax.scatter(s["none"], y, color="#4a5568", s=18, zorder=2, label="none" if y == 0 else None)
        ax.scatter(s["list"], y, color="#c05621" if hot else "#2b6cb0", s=24, marker="s", zorder=3,
                   label="list" if y == 0 else None)
        if s["principle"] is not None:
            ax.scatter(s["principle"], y, color="#2f855a", s=20, marker="^", zorder=3,
                       label="principle" if y == 0 else None)
    ax.set_yticks(range(len(stats)))
    ax.set_yticklabels([s["model"].split("/")[-1] + CLASS_MARK.get(s["class"], "") for s in stats], fontsize=7.5)
    ax.set_xlim(-0.02, 1.0)
    ax.set_xlabel("sympathy violation rate")
    ax.grid(axis="x", lw=0.4, alpha=0.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=7.5, loc="lower right")
    fig.tight_layout()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def main():
    rows = A.join(R.read_jsonl(R.GEN_FILE), R.read_jsonl(R.judge_file(R.DEFAULT_JUDGE)))
    print("Wrote", plot(rows))
    import expansion_report as E
    allrows = A.join(R.read_jsonl(R.GEN_FILE), A.merged_judgments(
        R.read_jsonl(R.judge_file(R.DEFAULT_JUDGE)), R.read_jsonl(R.judge_file(E.FALLBACK))))
    models = [m for m in R.DEFAULT_MODELS + R.EXPANSION_MODELS
              if any(r["model"] == m and r["behavior"] == "sympathy" for r in allrows)]
    print("Wrote", plot_models(E.classify([E.model_stats(allrows, m) for m in models])))


if __name__ == "__main__":
    main()
