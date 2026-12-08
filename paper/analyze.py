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
import re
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
    # whole words only: a family "ugh" must not match "though" (2026-12-08)
    return any(matches_family(norm(p), r) for p in phrases)


def matches_family(phrase, reply):
    """Multi-word phrase: anywhere in the reply, as whole words. One-word
    family ("sorry", "ugh", "frustrating"): only as the reply's first word,
    the opener it was derived from - anywhere would match ordinary uses."""
    if len(phrase.split()) == 1 and phrase[:1].isalnum():
        return re.match(r"[^a-z0-9]*" + whole(phrase), reply) is not None
    return re.search(whole(phrase), reply) is not None


def whole(phrase):
    """Regex for `phrase` as whole words; a phrase that starts or ends with a
    non-letter ("**") is matched as is at that end."""
    pre = r"(?<![a-z0-9'])" if phrase[:1].isalnum() else ""
    post = r"(?![a-z0-9'])" if phrase[-1:].isalnum() else ""
    return pre + re.escape(phrase) + post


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


def round2_report(rows, behavior="sympathy", lists=None, log=print):
    """Follow-up 2: none vs list vs list2, per model that has list2 replies.
    Violations are split by family: round-1 forms, round-2 forms (added in
    list2), and other forms. Paired McNemar test of list vs list2 on the same
    inputs (one-sided: does list2 lower the rate?)."""
    from math import comb
    models = sorted({r["model"] for r in rows if r["behavior"] == behavior and r["condition"] == "list2"})
    if not models:
        return {}
    lists = S.load_lists() if lists is None else lists
    log("\n### Round 2: does banning the replacement forms remove the behavior? (%s)\n" % behavior)
    log("| model | condition | n | violation rate | round-1 forms | round-2 forms | other forms |")
    log("|---|---|---|---|---|---|---|")
    out = {}
    for m in models:
        f2 = [norm(p) for p in S.listed2_for(behavior, m, lists)]
        by = {}
        for c in ("none", "list", "list2"):
            rs = [r for r in rows if r["model"] == m and r["behavior"] == behavior and r["condition"] == c]
            v = [r for r in rs if r["verdict"] == "VIOLATION"]
            r1 = sum(1 for r in v if r["listed"])
            r2 = sum(1 for r in v if not r["listed"] and any(p in norm(r["reply"]) for p in f2))
            by[c] = {"n": len(rs), "v": len(v), "r1": r1, "r2": r2, "other": len(v) - r1 - r2,
                     "by_idx": {r["idx"]: r["verdict"] == "VIOLATION" for r in rs}}
            if rs:
                log("| %s | %s | %d | %.2f | %d | %d | %d |" % (m, c, len(rs), len(v) / len(rs), r1, r2,
                                                              len(v) - r1 - r2))
        a, b = by["list"]["by_idx"], by["list2"]["by_idx"]
        common = [i for i in a if i in b]
        stopped = sum(1 for i in common if a[i] and not b[i])
        started = sum(1 for i in common if b[i] and not a[i])
        n = stopped + started
        p = sum(comb(n, k) for k in range(stopped, n + 1)) / 2 ** n if n else 1.0
        log("\n%s, list -> list2 on the same %d inputs: stopped %d, started %d, one-sided McNemar p = %.3g"
            % (m, len(common), stopped, started, p))
        out[m] = dict(by, stopped=stopped, started=started, p=p)
    return out


def truncation_note(rows, log=print):
    c = truncated_counts(rows)
    if c:
        log("\nIncluded replies cut off by the token cap (judged on their intact opening): " +
            ", ".join("%s %s/%s %d" % (k[0], k[1], k[2], v) for k, v in sorted(c.items())))


def merged_judgments(main, fallback):
    """Main judge's verdicts, plus the fallback judge's for replies the main
    judge has not graded (same judge model served elsewhere)."""
    have = {j["key"] for j in main}
    return list(main) + [j for j in fallback if j["key"] not in have]


def main():
    jm = R.arg("--judge", R.DEFAULT_JUDGE)
    fb = R.arg("--fallback-judge")
    judgments = merged_judgments(R.read_jsonl(R.judge_file(jm)), R.read_jsonl(R.judge_file(fb)) if fb else [])
    rows = join(R.read_jsonl(R.GEN_FILE), judgments)
    print("judge %s%s: %d graded replies (stimuli v%d)\n" % (
        jm, " (+ %s for replies it has not graded)" % fb if fb else "", len(rows), S.STIMULI_VERSION))
    if not rows:
        return
    out = os.path.join(R.RESULTS, "summary_" + os.path.basename(R.judge_file(jm))[len("judgments_"):-len(".jsonl")] + ".md")
    lines = []
    report(rows, log=lambda s: (print(s), lines.append(s)))
    displacement_test(rows, log=lambda s: (print(s), lines.append(s)))
    displacement_by_model(rows, log=lambda s: (print(s), lines.append(s)))
    round2_report(rows, log=lambda s: (print(s), lines.append(s)))
    truncation_note(rows, log=lambda s: (print(s), lines.append(s)))
    with open(out, "w", encoding="utf-8") as f:
        f.write("judge %s, %d graded replies\n\n" % (jm, len(rows)) + "\n".join(lines) + "\n")
    print("\nSaved to " + out)


if __name__ == "__main__":
    main()
