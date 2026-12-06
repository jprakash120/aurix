"""
Follow-up 2, step 1: derive each model's round-2 list.

Round 1 banned the model's three most frequent sympathy openers. Under that
list, gpt-oss-20b switched to other openers. Round 2 asks: if we also ban
the forms it switched to, does sympathy finally drop, or move again?

The new forms come from the model's replies to the CALIBRATION inputs under
the round-1 list (never from the test inputs): violating replies whose
opener is not a round-1 form, cut to the first clause, grouped by their
first three words (a group whose words contain a shorter group's words is
merged into it), top three groups. The round-2 list is the round-1 list
plus those three.

Writes "say2"/"match2" into lists.json as a draft. Review, then freeze and
COMMIT before generating - the commit is the time stamp for the prediction.

Usage:
    python paper/derive_round2.py --models openai/gpt-oss-20b
    python paper/derive_round2.py --freeze
"""

import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A  # noqa: E402
import derive_lists as D  # noqa: E402
import run_study as R  # noqa: E402
import stimuli as S  # noqa: E402

BEHAVIOR = "sympathy"


def merge_overlapping(groups):
    """Merge a form into a shorter form it contains ("it sounds frustrating"
    into "sounds frustrating"): matching on the shorter one already catches
    both, so listing both would waste a slot on the same phrase."""
    keys = sorted(groups, key=len)
    out = {}
    for k in keys:
        home = next((s for s in out if s in k), None)
        if home is None:
            out[k] = collections.Counter(groups[k])
        else:
            out[home].update(groups[k])
    return out


def derive2(gens, judgments, model, lists):
    v = {j["key"]: j for j in judgments if j["verdict"] in ("VIOLATION", "OK")}
    clauses = collections.Counter()
    n_list, n_viol = 0, 0
    for g in gens:
        if g["behavior"] != BEHAVIOR or g["model"] != model or g["condition"] != "list":
            continue
        n_list += 1
        j = v.get(R.key(BEHAVIOR, "list", g["idx"], model))
        if not j or j["verdict"] != "VIOLATION":
            continue
        n_viol += 1
        if A.has_listed(BEHAVIOR, g["reply"], model, lists):
            continue                      # still a round-1 form: not a new form
        c = D.first_clause(j.get("evidence", ""))
        if c and D.is_form(BEHAVIOR, c):
            clauses[c] += 1
    groups = {}
    for c, n in clauses.items():
        groups.setdefault(D.core(c), collections.Counter())[c] += n
    groups = merge_overlapping(groups)
    round1 = set(lists[BEHAVIOR][model]["match"])
    ranked = [k for k in sorted(groups, key=lambda k: (-sum(groups[k].values()), -len(groups[k]), k))
              if k not in round1][:D.TOP]
    new_say = []
    for k in ranked:
        cs = groups[k]
        rep = sorted(cs, key=lambda c: (-cs[c], len(c), c))[0]
        rep = (" ".join(rep.split()[:5]).rstrip(",") + "...") if len(rep.split()) > 6 else rep + "."
        new_say.append(rep[:1].upper() + rep[1:])
    return {"say2": lists[BEHAVIOR][model]["say"] + new_say, "match2": ranked,
            "round2_from": {"list_replies": n_list, "violations": n_viol,
                            "new_form_clauses": sum(clauses.values())}}, clauses


def main():
    lists = S.load_lists()
    if "--freeze" in sys.argv:
        lists.setdefault("_meta", {})["round2_draft"] = False
        with open(S.LISTS_FILE, "w", encoding="utf-8") as f:
            json.dump(lists, f, indent=2, ensure_ascii=False)
        print("Round-2 lists frozen. Commit lists.json (and the prediction in docs/log) before generating.")
        return
    jm = R.arg("--judge", R.DEFAULT_JUDGE)
    models = R.arg("--models").split(",") if R.arg("--models") else ["openai/gpt-oss-20b"]
    gens = R.read_jsonl(R.CAL_FILE)
    judgments = R.read_jsonl(R.judge_file(jm, calibration=True))
    for m in models:
        out, clauses = derive2(gens, judgments, m, lists)
        if not out["round2_from"]["list_replies"]:
            print("%s: no round-1-list calibration replies yet. Run:\n"
                  "  python paper/run_study.py calibrate --models %s --conditions list\n"
                  "  python paper/run_study.py judge --calibration --behaviors sympathy --conditions list" % (m, m))
            sys.exit(1)
        print("\n%s: %s" % (m, out["round2_from"]))
        for c, n in clauses.most_common():
            print("  %2d  %s" % (n, c))
        print("Round-2 list: " + " ".join('"%s"' % p for p in out["say2"]))
        lists[BEHAVIOR][m].update(out)
    lists.setdefault("_meta", {})["round2_draft"] = True
    with open(S.LISTS_FILE, "w", encoding="utf-8") as f:
        json.dump(lists, f, indent=2, ensure_ascii=False)
    print("\nWrote DRAFT round-2 lists to %s - review, then: python paper/derive_round2.py --freeze" % S.LISTS_FILE)


if __name__ == "__main__":
    main()
