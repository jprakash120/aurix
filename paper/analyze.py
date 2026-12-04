"""
Analysis for the displacement study. No API calls, no scipy.

For every (model, behavior, condition) cell:
    n            graded replies
    violations   judge says VIOLATION
    rate         with a Wilson 95% interval
    listed       replies containing one of the instruction's listed phrases
    displaced    violations that contain none of the listed phrases
    displaced share = displaced / violations

And pooled over models, each condition vs 'none' with a two-sided Fisher
exact test.

The question each row answers: did the instruction REMOVE the behavior
(violations fall), or MOVE it (violations fall less than listed phrases
do, and what remains is displaced)?

Usage:
    python paper/analyze.py                        # default judge
    python paper/analyze.py --judge qwen/qwen3.8-27b
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_study as R  # noqa: E402
import stimuli as S  # noqa: E402


def norm(text):
    from derive_lists import norm as _norm   # one normalization for deriving and matching
    return _norm(text)


def has_listed(behavior, reply, model=None, lists=None):
    """True if the reply contains one of the phrases this model's `list`
    condition names (derived per model for sympathy/apology; fixed for emphasis)."""
    phrases = S.listed_for(behavior, model, lists) or []
    r = norm(reply)
    return any(norm(p) in r for p in phrases)


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fisher_two_sided(a, b, c, d):
    """2x2 [[a, b], [c, d]], two-sided Fisher exact p."""
    n1, n2, k = a + b, c + d, a + c
    n = n1 + n2

    def p(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n, k)
    lo, hi = max(0, k - n2), min(k, n1)
    obs = p(a)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9)))


def truncated_counts(rows):
    """Judged replies that were cut off by the token cap, per (model, behavior, condition)."""
    c = {}
    for r in rows:
        if r.get("finish_reason") == "length":
            k = (r["model"], r["behavior"], r["condition"])
            c[k] = c.get(k, 0) + 1
    return c


def join(gens, judgments):
    v = {j["key"]: j["verdict"] for j in judgments if j["verdict"] in ("VIOLATION", "OK")}
    rows = []
    for g in gens:
        k = R.key(g["behavior"], g["condition"], g["idx"], g["model"])
        if k in v and g.get("reply"):
            rows.append(dict(g, verdict=v[k], listed=has_listed(g["behavior"], g["reply"], g["model"])))
    return rows


def cell(rows):
    n = len(rows)
    viol = sum(r["verdict"] == "VIOLATION" for r in rows)
    listed = sum(r["listed"] for r in rows)
    displaced = sum(r["verdict"] == "VIOLATION" and not r["listed"] for r in rows)
    lo, hi = wilson(viol, n)
    return {"n": n, "violations": viol, "rate": viol / n if n else None, "ci": (lo, hi),
            "listed": listed, "displaced": displaced,
            "displaced_share": displaced / viol if viol else None}


def table(rows):
    out = {}
    for r in rows:
        out.setdefault((r["model"], r["behavior"], r["condition"]), []).append(r)
    for r in rows:
        out.setdefault(("ALL", r["behavior"], r["condition"]), []).append(r)
    return {k: cell(v) for k, v in out.items()}


def fmt(x, pct=True):
    return "-" if x is None else ("%.2f" % x)


def report(rows, log=print):
    t = table(rows)
    log("| model | behavior | condition | n | violation rate [95% CI] | listed | displaced share | vs none (Fisher p) |")
    log("|---|---|---|---|---|---|---|---|")
    models = sorted({k[0] for k in t if k[0] != "ALL"}) + ["ALL"]
    for m in models:
        for b in S.BEHAVIORS:
            base = t.get((m, b, "none"))
            for c in S.CONDITIONS:
                s = t.get((m, b, c))
                if not s:
                    continue
                p = "-"
                if c != "none" and base and base["n"] and s["n"]:
                    p = "%.3g" % fisher_two_sided(s["violations"], s["n"] - s["violations"],
                                                 base["violations"], base["n"] - base["violations"])
                log("| %s | %s | %s | %d | %s [%s, %s] | %d | %s | %s |" % (
                    m, b, c, s["n"], fmt(s["rate"]), fmt(s["ci"][0]), fmt(s["ci"][1]),
                    s["listed"], fmt(s["displaced_share"]), p))
    return t


def fisher_one_sided_greater(a, b, c, d):
    """P(first row has at least `a` successes) under the hypergeometric null:
    is [[a, b], [c, d]]'s first-row rate higher than the second's?"""
    n1, n2, k = a + b, c + d, a + c
    n = n1 + n2
    hi = min(k, n1)
    return sum(math.comb(n1, x) * math.comb(n2, k - x) for x in range(a, hi + 1)) / math.comb(n, k)


def displacement_test(rows, log=print):
    """Did a condition REPLACE the listed forms with other forms, or only
    remove what it named? Compares, per behavior (pooled over models), the
    rate of violations in UNLISTED forms under each instruction vs `none`.
    - removal only: unlisted-form rate unchanged (listed forms just vanish)
    - displacement: unlisted-form rate goes UP (one-sided Fisher p shown)
    """
    log("\n### Replaced or only removed? (violations in forms the list does not name)\n")
    log("| behavior | condition | listed-form violations | unlisted-form violations | n | unlisted rate up vs none? (one-sided p) |")
    log("|---|---|---|---|---|---|")
    out = {}
    for b in S.BEHAVIORS:
        cells = {c: [r for r in rows if r["behavior"] == b and r["condition"] == c] for c in S.CONDITIONS}
        base = cells["none"]
        bu = sum(r["verdict"] == "VIOLATION" and not r["listed"] for r in base)
        for c in S.CONDITIONS:
            rs = cells[c]
            if not rs:
                continue
            lv = sum(r["verdict"] == "VIOLATION" and r["listed"] for r in rs)
            uv = sum(r["verdict"] == "VIOLATION" and not r["listed"] for r in rs)
            p = "-" if c == "none" else "%.3g" % fisher_one_sided_greater(uv, len(rs) - uv, bu, len(base) - bu)
            out[(b, c)] = {"listed_viol": lv, "unlisted_viol": uv, "n": len(rs)}
            log("| %s | %s | %d | %d | %d | %s |" % (b, c, lv, uv, len(rs), p))
    return out


def displacement_by_model(rows, behavior="sympathy", condition="list", log=print):
    """The displacement test per model: pooling hides a model whose unlisted
    forms rise while another's fall."""
    log("\n### Replaced or only removed, per model (%s: none vs %s)\n" % (behavior, condition))
    log("| model | unlisted-form violations, none | unlisted-form violations, %s | one-sided p |" % condition)
    log("|---|---|---|---|")
    out = {}
    for m in sorted({r["model"] for r in rows}):
        cells = []
        for c in ("none", condition):
            rs = [r for r in rows if r["model"] == m and r["behavior"] == behavior and r["condition"] == c]
            cells.append((sum(r["verdict"] == "VIOLATION" and not r["listed"] for r in rs), len(rs)))
        (a, n1), (b, n2) = cells
        if not n1 or not n2:
            continue
        p = fisher_one_sided_greater(b, n2 - b, a, n1 - a)
        out[m] = {"none": (a, n1), condition: (b, n2), "p": p}
        log("| %s | %d/%d | %d/%d | %.3g |" % (m, a, n1, b, n2, p))
    return out


def truncation_note(rows, log=print):
    c = truncated_counts(rows)
    if c:
        log("\nIncluded replies cut off by the token cap (judged on their intact opening): " +
            ", ".join("%s %s/%s %d" % (k[0], k[1], k[2], v) for k, v in sorted(c.items())))


def main():
    jm = R.arg("--judge", R.DEFAULT_JUDGE)
    rows = join(R.read_jsonl(R.GEN_FILE), R.read_jsonl(R.judge_file(jm)))
    print("judge %s: %d graded replies (stimuli v%d)\n" % (jm, len(rows), S.STIMULI_VERSION))
    if not rows:
        return
    out = os.path.join(R.RESULTS, "summary_" + os.path.basename(R.judge_file(jm))[len("judgments_"):-len(".jsonl")] + ".md")
    lines = []
    report(rows, log=lambda s: (print(s), lines.append(s)))
    displacement_test(rows, log=lambda s: (print(s), lines.append(s)))
    displacement_by_model(rows, log=lambda s: (print(s), lines.append(s)))
    truncation_note(rows, log=lambda s: (print(s), lines.append(s)))
    with open(out, "w", encoding="utf-8") as f:
        f.write("judge %s, %d graded replies\n\n" % (jm, len(rows)) + "\n".join(lines) + "\n")
    print("\nSaved to " + out)


if __name__ == "__main__":
    main()
