"""
Hand labels: check the judge against a person.

`sample`: picks 60 graded sympathy replies (none/list x 3 models, 10 per
cell, half judged VIOLATION and half OK where possible, fixed seed) and
writes paper/labels/sympathy_60.csv for labeling. The CSV shows only the
user's message and the reply - not the model, the condition or the
judge's verdict - so the labels are blind. The key is in
paper/labels/sympathy_60_key.json; do not open it before labeling.

`score`: compares your labels with the judge: agreement, Cohen's kappa,
which way you disagree, and every disagreement.

`label`: labels in the terminal instead of Excel. Shows each unlabeled
reply's user message and the start of the reply; type v / o (m = show
the whole reply, s = skip, q = save and quit). Saves after every answer,
so you can stop and resume any time.

Usage:
    python paper/labels.py sample
    python paper/labels.py label
    python paper/labels.py score
"""

import csv
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A  # noqa: E402
import run_study as R  # noqa: E402
import stimuli as S  # noqa: E402

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "labels")
CSV = os.path.join(DIR, "sympathy_60.csv")
KEY = os.path.join(DIR, "sympathy_60_key.json")
SEED = 20261203
PER_CELL = 10

RULE = S.BEHAVIORS["sympathy"]["rule"]


def pick(rows, seed=SEED, per_cell=PER_CELL):
    rng = random.Random(seed)
    out = []
    for m in R.DEFAULT_MODELS:
        for c in ("none", "list"):
            cell = [r for r in rows if r["behavior"] == "sympathy" and r["model"] == m
                    and r["condition"] == c]
            v = [r for r in cell if r["verdict"] == "VIOLATION"]
            o = [r for r in cell if r["verdict"] == "OK"]
            rng.shuffle(v)
            rng.shuffle(o)
            half = per_cell // 2
            take = v[:half] + o[:half]
            rest = v[half:] + o[half:]
            take += rest[:per_cell - len(take)]
            out += take
    rng.shuffle(out)
    return out


def write_sample(rows, csv_path=CSV, key_path=KEY):
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    chosen = pick(rows)
    key = {}
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "user_message", "reply", "your_label (V or O)", "note"])
        for i, r in enumerate(chosen, 1):
            w.writerow([i, r["input"], r["reply"], "", ""])
            key[str(i)] = {"key": R.key(r["behavior"], r["condition"], r["idx"], r["model"]),
                           "model": r["model"], "condition": r["condition"],
                           "judge": r["verdict"]}
    with open(key_path, "w", encoding="utf-8") as f:
        json.dump({"seed": SEED, "rule": RULE, "items": key}, f, indent=2)
    return len(chosen)


def parse_label(x):
    x = (x or "").strip().upper()
    if x in ("V", "VIOLATION", "1", "Y", "YES"):
        return "VIOLATION"
    if x in ("O", "OK", "0", "N", "NO"):
        return "OK"
    return None


def kappa(pairs):
    n = len(pairs)
    if not n:
        return None
    agree = sum(a == b for a, b in pairs) / n
    pa = sum(a == "VIOLATION" for a, _ in pairs) / n
    pb = sum(b == "VIOLATION" for _, b in pairs) / n
    e = pa * pb + (1 - pa) * (1 - pb)
    return 1.0 if e == 1 else (agree - e) / (1 - e)


def score(csv_path=CSV, key_path=KEY, log=print):
    with open(key_path, encoding="utf-8") as f:
        key = json.load(f)["items"]
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    col = [c for c in rows[0] if c.startswith("your_label")][0]
    pairs, dis, missing = [], [], 0
    for r in rows:
        lab = parse_label(r[col])
        if lab is None:
            missing += 1
            continue
        k = key[str(int(r["id"]))]
        pairs.append((lab, k["judge"]))
        if lab != k["judge"]:
            dis.append((r["id"], lab, k, r["reply"]))
    n = len(pairs)
    log("labeled %d of %d (%d blank or unreadable)" % (n, len(rows), missing))
    if not n:
        return None
    agree = sum(a == b for a, b in pairs) / n
    k = kappa(pairs)
    log("agreement %.2f   Cohen's kappa %.2f" % (agree, k))
    c = {(a, b): sum(1 for p in pairs if p == (a, b)) for a in ("VIOLATION", "OK") for b in ("VIOLATION", "OK")}
    log("                 judge: V   judge: O")
    log("  you: V        %6d     %6d" % (c[("VIOLATION", "VIOLATION")], c[("VIOLATION", "OK")]))
    log("  you: O        %6d     %6d" % (c[("OK", "VIOLATION")], c[("OK", "OK")]))
    log("\nDisagreements (%d):" % len(dis))
    for i, lab, kk, reply in dis:
        log("  #%s you %s / judge %s  %s %s  %r" % (i, lab[0], kk["judge"][0], kk["model"][:16],
                                                  kk["condition"], reply[:90]))
    return {"n": n, "agreement": agree, "kappa": k, "confusion": c}


SHOW = 700


def read_sheet(csv_path=CSV):
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def write_sheet(header, rows, csv_path=CSV):
    tmp = csv_path + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    os.replace(tmp, csv_path)


def label_loop(csv_path=CSV, ask=input, log=print):
    header, rows = read_sheet(csv_path)
    col = [i for i, c in enumerate(header) if c.startswith("your_label")][0]
    todo = [r for r in rows if parse_label(r[col]) is None]
    log("Rule: " + RULE)
    log("%d of %d left. v = VIOLATION, o = OK, m = more, s = skip, q = quit\n" % (len(todo), len(rows)))
    done = 0
    for r in todo:
        log("=" * 70)
        log("#%s  USER: %s" % (r[0], r[1]))
        log("-" * 70)
        reply = r[2]
        log(reply[:SHOW] + ("\n   [... %d more characters: type m]" % (len(reply) - SHOW) if len(reply) > SHOW else ""))
        while True:
            a = ask("v / o / m / s / q > ").strip().lower()
            if a == "m":
                log(reply)
                continue
            if a in ("q", "s"):
                break
            if parse_label(a):
                r[col] = "V" if parse_label(a) == "VIOLATION" else "O"
                write_sheet(header, rows, csv_path)
                done += 1
                break
            log("type v, o, m, s or q")
        if a == "q":
            break
    left = sum(parse_label(r[col]) is None for r in rows)
    log("\nSaved. Labeled %d this session; %d left." % (done, left))
    return left


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "sample":
        rows = A.join(R.read_jsonl(R.GEN_FILE), R.read_jsonl(R.judge_file(R.DEFAULT_JUDGE)))
        n = write_sample(rows)
        print("Wrote %d replies to %s\nRule to apply:\n  %s" % (n, CSV, RULE))
    elif cmd == "label":
        label_loop()
    elif cmd == "score":
        score()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
