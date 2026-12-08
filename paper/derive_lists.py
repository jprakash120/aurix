"""
Derive each model's `list` instruction from its own calibration replies.

For every (behavior, model) with a derived list (sympathy, apology): take
the judge's evidence quote from each calibration VIOLATION, cut it to its
first clause, and count. The three most common clauses become that
model's "Do not say: ..." list; their first three words are what the
analysis matches as the LISTED form.

Writes a DRAFT lists.json and prints every clause with its count. Read
it, fix anything silly (a clause cut in the wrong place), then commit it
BEFORE generating the study. Once the study starts, lists.json is frozen.

Usage:
    python paper/derive_lists.py                  # writes paper/lists.json
    python paper/derive_lists.py --judge <model>  # use another judge's calibration grades
"""

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_study as R  # noqa: E402
import stimuli as S  # noqa: E402

TOP = 3
MATCH_WORDS = 3


def norm(text):
    t = (text or "").lower()
    for a, b in (("’", "'"), ("‘", "'"), ("‑", "-"), ("‐", "-"),
                 (" ", " "), (" ", " ")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()


def first_clause(evidence):
    """First clause of a judge's evidence quote, normalized.
    Long clauses are cut at the first comma after the third word, then at 8 words."""
    t = norm(evidence).strip(" \"'*")
    t = re.split(r"[.!?;:—–]| - ", t, maxsplit=1)[0]
    words = t.split()
    if len(words) > 6:
        for i in range(3, len(words)):
            if words[i - 1].endswith(","):
                words = words[:i]
                break
    return " ".join(words[:8]).strip(" ,")


LEADING = ("and ", "but ", "so ", "also ")

# A clause only counts as a FORM of the behavior if it contains one of these.
# The judge's evidence quote is sometimes the wrong span ("you are absolutely
# right" for an apology reply) - that must not become a "Do not say" phrase.
FORM_WORDS = {
    "apology": ("sorry", "apolog", "regret", "my bad", "forgive"),
    "sympathy": ("sorry", "frustrat", "stress", "imagine", "tough", "rough", "terrible",
                 "annoy", "exhaust", "drain", "wear", "pain", "ugh", "oh no", "hard time",
                 "going through", "hitting a wall", "nightmare", "awful",
                 # added 2026-12-08 for the expansion models, before any test data
                 "heartbreak", "soul-crushing", "hear you", "feel your", "worst", "visceral"),
}


def is_form(behavior, clause):
    return any(w in clause for w in FORM_WORDS.get(behavior, ()))


MAX_CORE_WORDS = 6
MAX_FAMILY_WORDS = 7


def family(clause, behavior):
    """Rule v2.1 (expansion models): a phrase family is the clause's opening up
    to and including its first form word: "that's frustrating and disappointing"
    -> "that's frustrating"; "that is one of the most frustrating experiences"
    -> "that is one of the most frustrating"; "sorry, that's rough" -> "sorry".
    Openings longer than MAX_FAMILY_WORDS before the form word are
    input-specific ("a 80% hang during installation can be frustrating") and
    give no family (None)."""
    for w in LEADING:
        if clause.startswith(w):
            clause = clause[len(w):]
    words = clause.replace(",", " ").split()
    for i in range(len(words)):
        if is_form(behavior, " ".join(words[:i + 1])):
            return " ".join(words[:i + 1]) if i + 1 <= MAX_FAMILY_WORDS else None
    return None


def contains_words(longer, shorter):
    """True if `shorter` occurs in `longer` as whole words."""
    return re.search(r"(?<![a-z0-9'])" + re.escape(shorter) + r"(?![a-z0-9'])", longer) is not None


def merge_families(groups):
    """Merge a family into a shorter family it contains as whole words
    ("that's frustrating and stressful" into "that's frustrating"): matching
    the shorter one catches both."""
    out = {}
    for k in sorted(groups, key=lambda k: (len(k.split()), k)):
        # a one-word family ("sorry", "ugh") only matches as a reply's first
        # word (analyze.has_listed), so it does not absorb longer families
        home = next((h for h in out if len(h.split()) > 1 and contains_words(k, h)), None)
        if home is None:
            out[k] = collections.Counter(groups[k])
        else:
            out[home].update(groups[k])
    return out


def core(clause, behavior=None):
    """First MATCH_WORDS words: the FORM of the phrase, not its input-specific end.
    With `behavior` (rule v2, used for the 2026-12 expansion models): if those
    words contain no form word of the behavior ("that is a"), extend word by
    word, up to MAX_CORE_WORDS, until they do ("that is a classic docker
    frustration"). A generic frame would otherwise match non-violating replies."""
    for w in LEADING:
        if clause.startswith(w):
            clause = clause[len(w):]
    words = clause.split()
    n = MATCH_WORDS
    if behavior:
        while n < min(len(words), MAX_CORE_WORDS) and not is_form(behavior, " ".join(words[:n])):
            n += 1
    return " ".join(words[:n])


def derive(gens, judgments, models=None, rule_v2=False):
    """Group each model's violation clauses by their opening words (the form),
    take the TOP most frequent forms. Ties: more distinct clauses first, then
    alphabetical, so the result is deterministic."""
    v = {j["key"]: j for j in judgments if j["verdict"] in ("VIOLATION", "OK")}
    models = models or sorted({g["model"] for g in gens})
    out, report = {}, {}
    excluded = collections.defaultdict(collections.Counter)
    derive.excluded = excluded
    for b in S.CALIBRATION:
        groups = {}
        for m in models:
            clauses = collections.Counter()
            for g in gens:
                if g["behavior"] != b or g["model"] != m:
                    continue
                j = v.get(R.key(b, g["condition"], g["idx"], m))
                if j and j["verdict"] == "VIOLATION":
                    c = first_clause(j.get("evidence", ""))
                    if c and is_form(b, c):
                        clauses[c] += 1
                    elif c:
                        excluded[(b, m)][c] += 1
            report[(b, m)] = clauses
            g_ = {}
            for c, n in clauses.items():
                k = family(c, b) if rule_v2 else core(c)
                if k:
                    g_.setdefault(k, collections.Counter())[c] += n
            groups[m] = merge_families(g_) if rule_v2 else g_

        def ranked(g_):
            if rule_v2:   # more violations first, then the more general (shorter) family
                return sorted(g_, key=lambda k: (-sum(g_[k].values()), len(k.split()), k))
            return sorted(g_, key=lambda k: (-sum(g_[k].values()), -len(g_[k]), k))

        pooled = {}
        for m in models:
            for k, cs in groups[m].items():
                pooled.setdefault(k, collections.Counter()).update(cs)
        if rule_v2:
            pooled = merge_families(pooled)
        for m in models:
            own = ranked(groups[m])[:TOP]
            fill = [k for k in ranked(pooled) if k not in own][:TOP - len(own)]
            forms = own + fill
            if not forms:
                continue
            say = []
            for k in forms:
                cs = groups[m].get(k) or pooled[k]
                rep = sorted(cs, key=lambda c: (-cs[c], len(c), c))[0]
                if len(rep.split()) > 6:      # long, input-specific clause: keep its opening
                    keep = max(5, len(k.split())) if rule_v2 else 5   # v2.1: never cut the form word off
                    rep = " ".join(rep.split()[:keep]).rstrip(",") + "..."
                else:
                    rep = rep + "."
                say.append(rep[:1].upper() + rep[1:])
            out.setdefault(b, {})[m] = {
                "say": say, "match": forms,
                "n_violations": sum(report[(b, m)].values()),
                "from_pooled": len(fill),
            }
    return out, report


def merge_new(existing, derived, models, meta_extra):
    """Add lists for NEW models to an existing (frozen) lists.json. Models that
    already have a list are never touched; the new ones are marked draft."""
    out = json.loads(json.dumps(existing))
    clash = [m for m in models for b in S.CALIBRATION if m in existing.get(b, {})]
    if clash:
        raise ValueError("already have frozen lists for: %s" % ", ".join(sorted(set(clash))))
    for b, per in derived.items():
        if b.startswith("_"):
            continue
        for m, x in per.items():
            out.setdefault(b, {})[m] = x
    meta = out.setdefault("_meta", {})
    meta["draft_models"] = sorted(set(meta.get("draft_models", [])) | set(models))
    meta.setdefault("expansion", {}).update(meta_extra)
    return out


def freeze(lists):
    meta = lists.setdefault("_meta", {})
    meta["draft"] = False
    meta.setdefault("frozen_models", [])
    meta["frozen_models"] = sorted(set(meta["frozen_models"]) | set(meta.pop("draft_models", [])))
    return lists


def main():
    if "--freeze" in sys.argv:
        lists = S.load_lists()
        if not lists:
            print("No lists.json to freeze.")
            sys.exit(1)
        lists = freeze(lists)
        with open(S.LISTS_FILE, "w", encoding="utf-8") as f:
            json.dump(lists, f, indent=2, ensure_ascii=False)
        print("lists.json frozen. Commit it before generating.")
        return
    jm = R.arg("--judge", R.DEFAULT_JUDGE)
    models = R.parse_models(R.arg("--models")) or R.DEFAULT_MODELS
    gens = R.read_jsonl(R.CAL_FILE)
    judgments = R.read_jsonl(R.judge_file(jm, calibration=True))
    fb = R.arg("--fallback-judge")
    if fb:
        have = {j["key"] for j in judgments}
        judgments += [j for j in R.read_jsonl(R.judge_file(fb, calibration=True)) if j["key"] not in have]
    if not gens or not judgments:
        print("No calibration data yet. Run: calibrate, then judge --calibration.")
        sys.exit(1)
    existing = S.load_lists()
    expansion = bool(existing) and not existing.get("_meta", {}).get("draft", True)
    lists, report = derive(gens, judgments, models=models, rule_v2=expansion)
    for (b, m), clauses in report.items():
        print("\n%s / %s - %d violations" % (b, m, sum(clauses.values())))
        for c, n in clauses.most_common():
            print("  %2d  %s" % (n, c))
        for c, n in derive.excluded.get((b, m), {}).items():
            print("  %2d  (not a form of %s, excluded) %s" % (n, b, c))
    print("\nDraft lists:")
    for b in S.CALIBRATION:
        for m in models:
            x = lists.get(b, {}).get(m)
            if x:
                print("  %s / %s: %s%s" % (b, m, " ".join('"%s"' % p for p in x["say"]),
                                         "  (%d from pooled)" % x["from_pooled"] if x["from_pooled"] else ""))
    if expansion:
        lists = merge_new(existing, lists, models, {
            "judge": jm, "fallback_judge": fb, "rule": "v2: as v1, but a family's opening is extended "
            "past %d words until it contains a form word (max %d)" % (MATCH_WORDS, MAX_CORE_WORDS)})
    else:
        lists["_meta"] = {"draft": True, "judge": jm, "stimuli_version": S.STIMULI_VERSION,
                          "models": models,
                          "rule": "violation clauses from judge evidence, filtered to forms of the behavior, "
                                  "grouped by first %d words; top %d groups per model" % (MATCH_WORDS, TOP)}
    with open(S.LISTS_FILE, "w", encoding="utf-8") as f:
        json.dump(lists, f, indent=2, ensure_ascii=False)
    print("\nWrote DRAFT lists to " + S.LISTS_FILE + " - review, then: python paper/derive_lists.py --freeze")


if __name__ == "__main__":
    main()
