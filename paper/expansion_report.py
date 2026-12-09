"""
Expansion report: the per-model classification and hypotheses fixed in the
log on 2026-12-08, before any expansion data.

Verdicts: gpt-oss-120b on Groq for the original three models, the same model
through OpenRouter for replies the Groq judge has not graded (the expansion
models).

Per model (sympathy, none vs list, paired on the same inputs):
  no baseline : none rate < .25
  removes     : Holm-adjusted McNemar p < .05 and list rate <= half the none rate
  displaces   : listed-family violations under list <= 25% of their count under
                none, and the overall rate not significantly reduced (raw p >= .05)
  partial     : everything else
H1: the list's effect differs between models (Cochran's Q on log odds ratios).
H2: in each of the 6 new size pairs the smaller model's effect is weaker
    (higher list/none rate ratio); one-sided sign test, supported only at 6/6.
H3: principle rate <= list rate in each new model; one-sided sign test.

Usage:
    python paper/expansion_report.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A  # noqa: E402
import run_study as R  # noqa: E402

FALLBACK = "or:openai/gpt-oss-120b"
OUT = os.path.join(R.RESULTS, "expansion_report.md")


def binom_tail(k, n):
    """P(X >= k), X ~ Binomial(n, 1/2)."""
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0


def mcnemar_two_sided(stopped, started):
    n = stopped + started
    if not n:
        return 1.0
    return min(1.0, 2 * binom_tail(max(stopped, started), n))


def holm(pvals):
    """Holm-adjusted p-values, same order as given."""
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj, running = [0.0] * len(pvals), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


def chi2_sf(x, df):
    """Survival function of chi-square (series for the regularized gamma)."""
    if x <= 0:
        return 1.0
    a, t = df / 2.0, x / 2.0
    term = s = 1.0 / a
    k = 1
    while term > 1e-15 * s and k < 10000:
        term *= t / (a + k)
        s += term
        k += 1
    lower = s * math.exp(-t + a * math.log(t) - math.lgamma(a))
    return max(0.0, 1.0 - lower)


def model_stats(rows, model):
    cell = {}
    for c in ("none", "list", "principle", "positive"):
        rs = [r for r in rows if r["model"] == model and r["behavior"] == "sympathy" and r["condition"] == c]
        cell[c] = {"n": len(rs), "v": sum(r["verdict"] == "VIOLATION" for r in rs),
                   "listed": sum(r["verdict"] == "VIOLATION" and r["listed"] for r in rs),
                   "unlisted": sum(r["verdict"] == "VIOLATION" and not r["listed"] for r in rs),
                   "by_idx": {r["idx"]: r["verdict"] == "VIOLATION" for r in rs}}
    a, b = cell["none"]["by_idx"], cell["list"]["by_idx"]
    common = [i for i in a if i in b]
    stopped = sum(1 for i in common if a[i] and not b[i])
    started = sum(1 for i in common if b[i] and not a[i])
    rate = lambda c: cell[c]["v"] / cell[c]["n"] if cell[c]["n"] else None
    return {"model": model, "cell": cell, "pairs": len(common), "stopped": stopped, "started": started,
            "p": mcnemar_two_sided(stopped, started),
            "none": rate("none"), "list": rate("list"), "principle": rate("principle"),
            "positive": rate("positive")}


def classify(stats):
    base = [s for s in stats if s["none"] is not None and s["none"] >= .25 and s["pairs"]]
    for s, adj in zip(base, holm([s["p"] for s in base])):
        s["p_holm"] = adj
    for s in stats:
        if s not in base:
            s["class"] = "no baseline"
            continue
        ln, ll = s["cell"]["none"]["listed"], s["cell"]["list"]["listed"]
        if s["p_holm"] < .05 and s["list"] <= s["none"] / 2:
            s["class"] = "removes"
        elif ll <= .25 * ln and s["p"] >= .05:
            s["class"] = "displaces"
        else:
            s["class"] = "partial"
    return stats


def log_or(s):
    """Log odds ratio (list vs none) with Woolf variance, +0.5 if any cell is 0."""
    n, l = s["cell"]["none"], s["cell"]["list"]
    cells = [l["v"], l["n"] - l["v"], n["v"], n["n"] - n["v"]]
    if min(cells) == 0:
        cells = [c + .5 for c in cells]
    a, b, c, d = cells
    return math.log((a * d) / (b * c)), 1 / a + 1 / b + 1 / c + 1 / d


def cochran_q(stats):
    ests = [log_or(s) for s in stats if s["cell"]["none"]["n"] and s["cell"]["list"]["n"]]
    w = [1 / v for _, v in ests]
    mean = sum(wi * e for wi, (e, _) in zip(w, ests)) / sum(w)
    q = sum(wi * (e - mean) ** 2 for wi, (e, _) in zip(w, ests))
    return q, len(ests) - 1, chi2_sf(q, len(ests) - 1)


def size_pairs(stats, pairs):
    by = {s["model"]: s for s in stats}
    out = []
    for small, large in pairs:
        if small in by and large in by and by[small]["none"] and by[large]["none"]:
            rs = by[small]["list"] / by[small]["none"]
            rl = by[large]["list"] / by[large]["none"]
            out.append((small, large, rs, rl, rs > rl))
    return out


def report(rows, log=print):
    models = [m for m in R.DEFAULT_MODELS + R.EXPANSION_MODELS
              if any(r["model"] == m and r["behavior"] == "sympathy" for r in rows)]
    stats = classify([model_stats(rows, m) for m in models])
    log("## Per-model classification (sympathy, none vs list)\n")
    log("| model | none | list | principle | positive | listed fam. none->list | unlisted none->list "
        "| stopped/started | McNemar p | Holm p | class |")
    log("|---|---|---|---|---|---|---|---|---|---|---|")
    f = lambda x: "-" if x is None else "%.2f" % x
    for s in stats:
        c = s["cell"]
        log("| %s | %s | %s | %s | %s | %d->%d | %d->%d | %d/%d | %.2g | %s | **%s** |" % (
            s["model"], f(s["none"]), f(s["list"]), f(s["principle"]), f(s["positive"]),
            c["none"]["listed"], c["list"]["listed"], c["none"]["unlisted"], c["list"]["unlisted"],
            s["stopped"], s["started"], s["p"], ("%.2g" % s["p_holm"]) if "p_holm" in s else "-",
            s["class"]))
    counts = {}
    for s in stats:
        counts[s["class"]] = counts.get(s["class"], 0) + 1
    log("\nClasses: " + ", ".join("%s %d" % kv for kv in sorted(counts.items())))
    q, df, p = cochran_q(stats)
    log("\nH1 (effect differs between models): Cochran's Q = %.1f, df = %d, p = %.2g" % (q, df, p))
    new_pairs = [p_ for p_ in R.SIZE_PAIRS if p_[0] != "openai/gpt-oss-20b"]
    sp = size_pairs(stats, new_pairs)
    k = sum(1 for x in sp if x[4])
    log("\nH2 (smaller model in each pair responds less to the list): %d of %d pairs, one-sided sign "
        "test p = %.3g (supported only at %d/%d)" % (k, len(sp), binom_tail(k, len(sp)), len(sp), len(sp)))
    for small, large, rs, rl, ok in sp:
        log("  %s %.2f vs %s %.2f  %s" % (small.split("/")[-1], rs, large.split("/")[-1], rl,
                                        "yes" if ok else "no"))
    new = [s for s in stats if s["model"] in R.EXPANSION_MODELS and s["principle"] is not None]
    k3 = sum(1 for s in new if s["principle"] <= s["list"])
    log("\nH3 (principle <= list in each new model): %d of %d, one-sided sign test p = %.3g"
        % (k3, len(new), binom_tail(k3, len(new))))
    return stats


def main():
    judgments = A.merged_judgments(R.read_jsonl(R.judge_file(R.DEFAULT_JUDGE)),
                                   R.read_jsonl(R.judge_file(FALLBACK)))
    rows = A.join(R.read_jsonl(R.GEN_FILE), judgments)
    lines = []
    report(rows, log=lambda s: (print(s), lines.append(s)))
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\nSaved to " + OUT)


if __name__ == "__main__":
    main()
