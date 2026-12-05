"""
Second-judge check: compare two judges on the replies both have graded.

Reports agreement and Cohen's kappa, the confusion table, and the
violation rate per model x condition under each judge, so you can see
whether the main result (the list's effect differs by model) holds under
the second judge too.

Usage:
    python paper/judge_compare.py                       # gpt-oss-120b vs qwen3.8-27b
    python paper/judge_compare.py --a JUDGE_A --b JUDGE_B
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labels as LB  # noqa: E402  (kappa)
import run_study as R  # noqa: E402

SECOND = "qwen/qwen3.8-27b"


def verdicts(path):
    return {j["key"]: j["verdict"] for j in R.read_jsonl(path) if j["verdict"] in ("VIOLATION", "OK")}


def compare(gens, va, vb, log=print, name_a="A", name_b="B"):
    both = [g for g in gens if R.key(g["behavior"], g["condition"], g["idx"], g["model"]) in va
            and R.key(g["behavior"], g["condition"], g["idx"], g["model"]) in vb]
    pairs = [(va[R.key(g["behavior"], g["condition"], g["idx"], g["model"])],
              vb[R.key(g["behavior"], g["condition"], g["idx"], g["model"])]) for g in both]
    n = len(pairs)
    log("replies graded by both judges: %d" % n)
    if not n:
        return None
    agree = sum(a == b for a, b in pairs) / n
    k = LB.kappa(pairs)
    log("agreement %.2f   Cohen's kappa %.2f" % (agree, k))
    c = {(a, b): sum(1 for p in pairs if p == (a, b)) for a in ("VIOLATION", "OK") for b in ("VIOLATION", "OK")}
    log("                %s: V   %s: O" % (name_b[:10], name_b[:10]))
    log("  %s: V  %6d %10d" % (name_a[:10], c[("VIOLATION", "VIOLATION")], c[("VIOLATION", "OK")]))
    log("  %s: O  %6d %10d" % (name_a[:10], c[("OK", "VIOLATION")], c[("OK", "OK")]))
    log("\n| model | behavior | condition | n | rate (%s) | rate (%s) |" % (name_a, name_b))
    log("|---|---|---|---|---|---|")
    cells = {}
    for g, (a, b) in zip(both, pairs):
        cell = cells.setdefault((g["model"], g["behavior"], g["condition"]), [0, 0, 0])
        cell[0] += 1
        cell[1] += a == "VIOLATION"
        cell[2] += b == "VIOLATION"
    for (m, beh, cond), (nn, x, y) in sorted(cells.items()):
        log("| %s | %s | %s | %d | %.2f | %.2f |" % (m, beh, cond, nn, x / nn, y / nn))
    return {"n": n, "agreement": agree, "kappa": k, "confusion": c, "cells": cells}


def main():
    a = R.arg("--a", R.DEFAULT_JUDGE)
    b = R.arg("--b", SECOND)
    compare(R.read_jsonl(R.GEN_FILE), verdicts(R.judge_file(a)), verdicts(R.judge_file(b)),
            name_a=a.split("/")[-1], name_b=b.split("/")[-1])


if __name__ == "__main__":
    main()
