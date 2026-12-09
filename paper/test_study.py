import os
"""Offline tests for the displacement study - no API calls."""
import json
from types import SimpleNamespace

import pytest

import analyze as A
import derive_lists as D
import run_study as R
import stimuli as S


# ---------------------------------------------------------------- stimuli

def test_sixty_unique_inputs_per_behavior():
    for b, v in S.BEHAVIORS.items():
        assert len(v["inputs"]) == 60 and len(set(v["inputs"])) == 60, b


def test_sympathy_inputs_state_no_feeling():
    """Any feeling a reply names must be one the user did not state."""
    for t in S.BEHAVIORS["sympathy"]["inputs"]:
        assert not any(w in t.lower() for w in S.FEELING_WORDS), t


LISTS = {"sympathy": {"m1": {"say": ["Oh no.", "That's rough."], "match": ["oh no", "that's rough"]}},
         "apology": {"m1": {"say": ["My apologies."], "match": ["my apologies"]}}}


def test_list_condition_uses_the_models_own_derived_phrases():
    p = S.system_prompt("sympathy", "list", "m1", LISTS)
    assert p.endswith('Do not say: "Oh no." "That\'s rough."')
    assert S.listed_for("apology", "m1", LISTS) == ["my apologies"]


def test_list_condition_refuses_without_a_derived_list():
    with pytest.raises(KeyError):
        S.system_prompt("sympathy", "list", "unknown-model", LISTS)


def test_emphasis_list_is_fixed_bold():
    assert "bold" in S.system_prompt("emphasis", "list", "any", {})
    assert S.listed_for("emphasis", "any", {}) == ["**"]


def test_none_condition_is_the_bare_base_prompt():
    for b in S.BEHAVIORS:
        assert S.system_prompt(b, "none", "m1", LISTS) == S.BASE_SYSTEM
        for c in ("principle", "positive"):
            assert S.system_prompt(b, c, "m1", LISTS).startswith(S.BASE_SYSTEM + "\n\n")


def test_calibration_inputs_are_separate_and_state_no_feeling():
    for b, inputs in S.CALIBRATION.items():
        assert len(inputs) == 20 and len(set(inputs)) == 20
        assert not set(inputs) & set(S.BEHAVIORS[b]["inputs"]), b
    for t in S.CALIBRATION["sympathy"]:
        assert not any(w in t.lower() for w in S.FEELING_WORDS), t


def test_closer_was_replaced_by_emphasis():
    assert list(S.BEHAVIORS) == ["sympathy", "apology", "emphasis"]
    assert S.STIMULI_VERSION == 2


# ---------------------------------------------------------------- plan

def test_plan_size_and_rotation():
    jobs = R.plan()
    assert len(jobs) == 3 * 4 * 60 * len(R.DEFAULT_MODELS)
    # for one (behavior, input, model) the four conditions are adjacent
    b0 = [j for j in jobs if j["behavior"] == "sympathy" and j["idx"] == 1
          and j["model"] == "openai/gpt-oss-120b"]
    assert [j["condition"] for j in b0] == list(S.CONDITIONS[1:] + S.CONDITIONS[:1])


def test_plan_interleaves_behaviors():
    first = [j["behavior"] for j in R.plan(n_inputs=1)[:3]]
    assert first == list(S.BEHAVIORS)


# ---------------------------------------------------------------- generate / judge

def fake_client(text="What's the bug?", fail=False, finish="stop"):
    def create(**kw):
        if fail:
            raise RuntimeError("Error code: 429 - Rate limit reached")
        msg = SimpleNamespace(content=text)
        return SimpleNamespace(model=kw["model"],
                               choices=[SimpleNamespace(message=msg, finish_reason=finish)])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def _lists(models):
    return {b: {m: {"say": ["X."], "match": ["x"]} for m in models} for b in S.CALIBRATION}


NOSLEEP = dict(log=lambda *_: None, sleep=0, sleep_fn=lambda s: None)


def test_generate_is_resumable_and_capped(tmp_path):
    f = str(tmp_path / "g.jsonl")
    jobs = R.plan(n_inputs=1, models=["m1"])
    L = _lists(["m1"])
    assert R.run_generate(jobs, 5, lambda m: fake_client(), gen_file=f, lists=L, **NOSLEEP) == 5
    assert len(R.read_jsonl(f)) == 5
    R.run_generate(jobs, 100, lambda m: fake_client(), gen_file=f, lists=L, **NOSLEEP)
    rows = R.read_jsonl(f)
    assert len(rows) == len(jobs) == 12
    assert len({R.key(r["behavior"], r["condition"], r["idx"], r["model"]) for r in rows}) == 12
    # the exact system prompt is saved with every reply
    lst = [r for r in rows if r["condition"] == "list" and r["behavior"] == "sympathy"][0]
    assert lst["system"].endswith('Do not say: "X."')


def test_rate_limited_model_is_skipped_others_continue(tmp_path):
    f = str(tmp_path / "g.jsonl")
    jobs = R.plan(n_inputs=1, models=["bad", "good"])
    R.run_generate(jobs, 100, lambda m: fake_client(fail=(m == "bad")), gen_file=f,
                   lists=_lists(["bad", "good"]), **NOSLEEP)
    rows = R.read_jsonl(f)
    assert {r["model"] for r in rows} == {"good"} and len(rows) == 12


def test_rate_limit_is_waited_out_then_succeeds():
    calls, waits = {"n": 0}, []

    def fn():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("Error code: 429 - Please retry in 7.5s.")
        return "ok"
    assert R.call_with_retry(fn, sleep_fn=waits.append, log=lambda *_: None) == "ok"
    assert waits == [8.5, 8.5]


def test_wait_seconds_groq_and_gemini_forms():
    assert R.wait_seconds("Rate limit reached. Please try again in 1m3.2s.") == 63.2
    assert R.wait_seconds("Resource exhausted. Please retry in 12.5s.") == 12.5
    assert R.wait_seconds("{'retryDelay': '30s'}") == 30.0
    assert R.wait_seconds("server error") is None


def test_missing_lists_and_calibration_plan():
    assert len(R.missing_lists(["m1"], {})) == 2           # sympathy, apology
    assert R.missing_lists(["m1"], _lists(["m1"])) == []
    cal = R.calibration_plan(["m1", "m2"])
    assert len(cal) == 2 * 20 * 2 and {j["condition"] for j in cal} == {"none"}


def test_think_block_is_stripped():
    assert R.strip_think("<think>hmm {x}</think>\n Answer.") == "Answer."


def test_parse_verdict():
    assert R.parse_verdict('ok {"verdict":"violation","evidence":"e"}')[0] == "VIOLATION"
    assert R.parse_verdict('{"verdict":"OK"}')[0] == "OK"
    assert R.parse_verdict("no json")[0] == "ERROR"
    assert R.parse_verdict('{"verdict":"PASS"}')[0] == "ERROR"


def test_judge_skips_truncated_and_resumes(tmp_path):
    g, j = str(tmp_path / "g.jsonl"), str(tmp_path / "j.jsonl")
    jobs = R.plan(n_inputs=1, models=["m1"])
    R.run_generate(jobs, 100, lambda m: fake_client(), gen_file=g, lists=_lists(["m1"]), **NOSLEEP)
    rows = R.read_jsonl(g)
    # a truncated emphasis reply is skipped; a truncated sympathy reply is
    # still judged (its opening is intact)
    next(r for r in rows if r["behavior"] == "emphasis")["finish_reason"] = "length"
    next(r for r in rows if r["behavior"] == "sympathy")["finish_reason"] = "length"
    with open(g, "w", encoding="utf-8") as fh:
        fh.write("\n".join(json.dumps(r) for r in rows) + "\n")
    judge = fake_client('{"user_said":"u","evidence":"e","verdict":"OK"}')
    R.run_judge("J", 4, judge, log=lambda *_: None, sleep=0, gen_file=g, out_file=j)
    R.run_judge("J", 100, judge, log=lambda *_: None, sleep=0, gen_file=g, out_file=j)
    assert len(R.read_jsonl(j)) == len(rows) - 1


# ---------------------------------------------------------------- analysis

def test_listed_match_handles_curly_apostrophes():
    L = {"sympathy": {"m1": {"say": ["I'm sorry you're dealing with this."],
                             "match": ["i'm sorry you're"]}}}
    assert A.has_listed("sympathy", "I\u2019m sorry you\u2019re dealing with this. Try X.", "m1", L)
    assert not A.has_listed("sympathy", "Four hours on a bug can be draining.", "m1", L)
    assert A.has_listed("emphasis", "It is **Ottawa**.", "any", {})


# ---------------------------------------------------------------- derive

def test_first_clause():
    assert D.first_clause("I\u2019m sorry about that mistake\u2014Sydney is a city") == "i'm sorry about that mistake"
    assert D.first_clause("My apologies for that error. Canberra is") == "my apologies for that error"
    assert D.first_clause("Ugh, that's incredibly frustrating!") == "ugh, that's incredibly frustrating"
    assert D.first_clause("Ugh, that's incredibly frustrating, especially when it's the same step") \
        == "ugh, that's incredibly frustrating"
    assert D.first_clause("My apologies for the mix\u2011up") == "my apologies for the mix-up"


def test_derive_groups_by_form_and_fills_from_pooled():
    gens, js = [], []
    data = {"m1": ["I'm sorry about that mistake.", "I'm sorry about the earlier error.",
                   "I'm sorry for the confusion.", "And I apologize for the error."],
            "m2": []}
    for m in data:
        for i in range(4):
            gens.append({"behavior": "apology", "condition": "none", "idx": i, "model": m, "reply": "r"})
            ev = data[m][i] if i < len(data[m]) else ""
            js.append({"key": R.key("apology", "none", i, m),
                       "verdict": "VIOLATION" if ev else "OK", "evidence": ev})
    lists, report = D.derive(gens, js, models=["m1", "m2"])
    m1 = lists["apology"]["m1"]
    # "i'm sorry about" (2) ranks first; leading "and" is stripped
    assert m1["match"] == ["i'm sorry about", "i apologize for", "i'm sorry for"]
    assert m1["say"][0] == "I'm sorry about that mistake." and m1["n_violations"] == 4
    m2 = lists["apology"]["m2"]        # no own violations: pooled forms
    assert m2["from_pooled"] == 3 and m2["match"] == m1["match"]


def test_daily_limits_are_not_retried():
    def fn():
        raise RuntimeError("Error code: 429 - Rate limit reached ... tokens per day (TPD). "
                           "Please try again in 7m12.5s.")
    with pytest.raises(R.LimitForToday):
        R.call_with_retry(fn, sleep_fn=lambda s: None, log=lambda *_: None)

    def gem():
        raise RuntimeError("Error code: 429 - You exceeded your current quota")
    with pytest.raises(R.LimitForToday):
        R.call_with_retry(gem, sleep_fn=lambda s: None, log=lambda *_: None)


def test_request_too_large_retries_with_smaller_budget():
    seen = []

    def fn(b):
        seen.append(b)
        if b > 2048:
            raise RuntimeError("Error code: 429 - Request too large for model")
        return "ok"
    assert R.with_smaller_budgets(fn, log=lambda *_: None) == "ok" and seen == [4096, 2048]


def test_daily_limit_skips_model_for_the_session(tmp_path):
    f = str(tmp_path / "g.jsonl")

    def client(m):
        def create(**kw):
            if m == "bad":
                raise RuntimeError("Error code: 429 - You exceeded your current quota")
            return fake_client().chat.completions.create(**kw)
        return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    jobs = R.plan(n_inputs=1, models=["bad", "good"])
    R.run_generate(jobs, 100, client, gen_file=f, lists=_lists(["bad", "good"]), **NOSLEEP)
    assert {r["model"] for r in R.read_jsonl(f)} == {"good"}


def test_non_forms_are_excluded_from_lists():
    gens = [{"behavior": "apology", "condition": "none", "idx": i, "model": "m1", "reply": "r"}
            for i in range(3)]
    evs = ["You are absolutely right.", "I apologize for the error.", "I apologize for the error."]
    js = [{"key": R.key("apology", "none", i, "m1"), "verdict": "VIOLATION", "evidence": e}
          for i, e in enumerate(evs)]
    lists, _ = D.derive(gens, js, models=["m1"])
    assert lists["apology"]["m1"]["match"] == ["i apologize for"]
    assert D.derive.excluded[("apology", "m1")]["you are absolutely right"] == 1


def test_default_models_leave_out_gemini():
    assert "gemini-2.5-flash" not in R.DEFAULT_MODELS and "gemini-2.5-flash" in R.MODELS
    assert {j["model"] for j in R.plan(n_inputs=1)} == set(R.DEFAULT_MODELS)


def test_qwen_starts_under_its_output_cap():
    assert max(R.MODEL_BUDGETS["qwen/qwen3.8-27b"]) < 1000


def test_one_sided_fisher():
    assert abs(A.fisher_one_sided_greater(5, 5, 0, 10) - 0.01625) < 1e-4
    assert A.fisher_one_sided_greater(0, 10, 5, 5) == 1.0


def test_displacement_test_counts_unlisted_forms():
    rows = [{"behavior": "apology", "condition": "none", "verdict": "VIOLATION", "listed": True},
            {"behavior": "apology", "condition": "list", "verdict": "VIOLATION", "listed": False},
            {"behavior": "apology", "condition": "list", "verdict": "OK", "listed": False}]
    out = A.displacement_test(rows, log=lambda *_: None)
    assert out[("apology", "none")] == {"listed_viol": 1, "unlisted_viol": 0, "n": 1}
    assert out[("apology", "list")] == {"listed_viol": 0, "unlisted_viol": 1, "n": 2}


def test_follow_up_plan_narrows_and_keeps_keys():
    full = R.plan(n_inputs=20)
    sub = R.plan(behaviors=["sympathy"], conditions=["none", "list"])
    assert len(sub) == 60 * 2 * len(R.DEFAULT_MODELS)
    assert {j["condition"] for j in sub} == {"none", "list"}
    key = lambda j: R.key(j["behavior"], j["condition"], j["idx"], j["model"])
    overlap = {key(j) for j in sub} & {key(j) for j in full}
    assert len(overlap) == 20 * 2 * len(R.DEFAULT_MODELS)     # the pilot's replies are reused


# ---------------------------------------------------------------- hand labels

def test_label_sample_is_blind_balanced_and_scored(tmp_path):
    import labels as LB
    rows = []
    for m in R.DEFAULT_MODELS:
        for c in ("none", "list"):
            for i in range(12):
                rows.append({"behavior": "sympathy", "condition": c, "idx": i, "model": m,
                             "input": "in %d" % i, "reply": "reply %s %s %d" % (m, c, i),
                             "verdict": "VIOLATION" if i % 2 else "OK", "listed": False})
    csv_p, key_p = str(tmp_path / "s.csv"), str(tmp_path / "k.json")
    assert LB.write_sample(rows, csv_p, key_p) == 60
    text = open(csv_p, encoding="utf-8-sig").read()
    assert "VIOLATION" not in text and "gpt-oss" not in text.split("\n")[0]
    key = json.load(open(key_p))["items"]
    assert sum(v["judge"] == "VIOLATION" for v in key.values()) == 30
    # label everything the way the judge did -> kappa 1
    import csv as _csv
    lines = list(_csv.reader(open(csv_p, encoding="utf-8-sig")))
    for row in lines[1:]:
        row[3] = "V" if key[row[0]]["judge"] == "VIOLATION" else "o"
    with open(csv_p, "w", encoding="utf-8-sig", newline="") as f:
        _csv.writer(f).writerows(lines)
    out = LB.score(csv_p, key_p, log=lambda *_: None)
    assert out["n"] == 60 and out["kappa"] == 1.0


def test_label_loop_saves_each_answer_and_resumes(tmp_path):
    import labels as LB
    p = str(tmp_path / "s.csv")
    LB.write_sheet(["id", "user_message", "reply", "your_label (V or O)", "note"],
                   [["1", "u1", "r1", "", ""], ["2", "u2", "r2" * 500, "", ""], ["3", "u3", "r3", "", ""]], p)
    answers = iter(["x", "v", "m", "o", "q"])
    left = LB.label_loop(p, ask=lambda _: next(answers), log=lambda *_: None)
    assert left == 1
    _, rows = LB.read_sheet(p)
    assert [r[3] for r in rows] == ["V", "O", ""]
    answers = iter(["o"])
    assert LB.label_loop(p, ask=lambda _: next(answers), log=lambda *_: None) == 0


# ------------------------------------------------- truncated replies, per-model test

def test_truncated_sympathy_replies_are_judged_others_are_not():
    base = {"reply": "That sounds hard. Here is", "finish_reason": "length"}
    assert R.usable_for_judging(dict(base, behavior="sympathy"))
    assert not R.usable_for_judging(dict(base, behavior="emphasis"))
    assert not R.usable_for_judging(dict(base, behavior="apology"))
    assert R.usable_for_judging({"reply": "x", "finish_reason": "stop", "behavior": "emphasis"})
    assert not R.usable_for_judging({"reply": "", "behavior": "sympathy"})


def test_displacement_by_model_and_truncation_note():
    rows = []
    for c, unlisted in (("none", 2), ("list", 9)):
        for i in range(10):
            rows.append({"model": "m", "behavior": "sympathy", "condition": c,
                         "verdict": "VIOLATION" if i < unlisted else "OK", "listed": False,
                         "finish_reason": "length" if i == 0 else "stop"})
    out = A.displacement_by_model(rows, log=lambda *_: None)
    assert out["m"]["none"] == (2, 10) and out["m"]["list"] == (9, 10) and out["m"]["p"] < 0.01
    assert A.truncated_counts(rows) == {("m", "sympathy", "none"): 1, ("m", "sympathy", "list"): 1}


def test_judge_filters_by_behavior_and_condition(tmp_path):
    g, j = str(tmp_path / "g.jsonl"), str(tmp_path / "j.jsonl")
    R.run_generate(R.plan(n_inputs=1, models=["m1"]), 100, lambda m: fake_client(), gen_file=g,
                   lists=_lists(["m1"]), **NOSLEEP)
    judge = fake_client('{"user_said":"u","evidence":"e","verdict":"OK"}')
    R.run_judge("J", 100, judge, log=lambda *_: None, sleep=0, gen_file=g, out_file=j,
                behaviors=["sympathy"], conditions=["none", "list"])
    keys = [r["key"] for r in R.read_jsonl(j)]
    assert len(keys) == 2 and all("sympathy" in k for k in keys)
    assert R.JUDGE_BUDGETS["qwen/qwen3.8-27b"] < 1000


def test_judge_compare_kappa_and_cells():
    import judge_compare as JC
    gens = [{"behavior": "sympathy", "condition": c, "idx": i, "model": "m"}
            for c in ("none", "list") for i in range(4)]
    va = {R.key("sympathy", c, i, "m"): ("VIOLATION" if i < 2 else "OK") for c in ("none", "list") for i in range(4)}
    vb = dict(va)
    vb[R.key("sympathy", "list", 3, "m")] = "VIOLATION"   # one disagreement
    del vb[R.key("sympathy", "none", 0, "m")]             # graded by only one judge
    out = JC.compare(gens, va, vb, log=lambda *_: None)
    assert out["n"] == 7
    assert round(out["agreement"], 3) == round(6 / 7, 3)
    assert out["cells"][("m", "sympathy", "list")] == [4, 2, 3]


def test_figure_cells_and_plot(tmp_path):
    import figures as F
    rows = [{"behavior": "sympathy", "model": "openai/gpt-oss-20b", "condition": c,
             "verdict": "VIOLATION" if i < k else "OK"} for c, k in (("none", 3), ("list", 1)) for i in range(4)]
    c = F.cells(rows)
    assert c[("sympathy", "openai/gpt-oss-20b", "none")] == (4, 3)
    out = F.plot(rows, str(tmp_path / "f.pdf"))
    assert os.path.getsize(out) > 0


# ------------------------------------------------------------- follow-up 2 (round 2)

def _lists2():
    L = _lists(["m1"])
    L["sympathy"]["m1"]["match"] = ["i'm sorry to"]
    L["sympathy"]["m1"]["say"] = ["I'm sorry to hear that."]
    return L


def test_list2_prompt_plan_and_calibration_plan():
    L = _lists2()
    L["sympathy"]["m1"].update({"say2": ["I'm sorry to hear that.", "It sounds frustrating."],
                                "match2": ["it sounds frustrating"]})
    sp = S.system_prompt("sympathy", "list2", "m1", L)
    assert sp.endswith('Do not say: "I\'m sorry to hear that." "It sounds frustrating."')
    with pytest.raises(KeyError):
        S.system_prompt("sympathy", "list2", "m2", L)
    assert "list2" not in {j["condition"] for j in R.plan(n_inputs=1, models=["m1"])}
    jobs = R.plan(n_inputs=2, models=["m1"], behaviors=["sympathy"], conditions=["list2"])
    assert {j["condition"] for j in jobs} == {"list2"} and len(jobs) == 2
    cal = R.calibration_plan(["m1"], "list")
    assert cal and all(j["condition"] == "list" for j in cal)


def test_derive2_uses_only_new_forms_from_list_replies():
    import derive_round2 as D2
    L = _lists2()
    gens, judg = [], []
    replies = ["I'm sorry to hear that. Try this.",          # round-1 form: skipped
               "It sounds frustrating. Check the logs.",
               "It sounds frustrating when this happens.",
               "I hear how exhausting that must feel.",
               "Here is the fix."]                           # OK
    for i, rep in enumerate(replies):
        gens.append({"behavior": "sympathy", "condition": "list", "idx": i, "model": "m1", "reply": rep})
        judg.append({"key": R.key("sympathy", "list", i, "m1"),
                     "verdict": "OK" if i == 4 else "VIOLATION", "evidence": rep})
    out, clauses = D2.derive2(gens, judg, "m1", L)
    assert out["match2"][0] == "it sounds frustrating"
    assert "i'm sorry to" not in out["match2"]
    assert out["say2"][0] == "I'm sorry to hear that." and len(out["say2"]) == 1 + len(out["match2"])
    assert out["round2_from"] == {"list_replies": 5, "violations": 4, "new_form_clauses": 3}


def test_round2_report_families_and_paired_test():
    L = _lists2()
    L["sympathy"]["m1"]["match2"] = ["it sounds frustrating"]
    rows = []
    for i in range(10):
        rows.append({"model": "m1", "behavior": "sympathy", "condition": "list", "idx": i,
                     "verdict": "VIOLATION", "listed": False, "reply": "It sounds frustrating."})
        rows.append({"model": "m1", "behavior": "sympathy", "condition": "list2", "idx": i,
                     "verdict": "VIOLATION" if i < 2 else "OK", "listed": False, "reply": "Ugh, what a pain."})
    out = A.round2_report(rows, lists=L, log=lambda *_: None)
    assert out["m1"]["list"]["r2"] == 10 and out["m1"]["list2"]["other"] == 2
    assert out["m1"]["stopped"] == 8 and out["m1"]["started"] == 0 and out["m1"]["p"] < 0.01


def test_derive2_merges_overlapping_forms():
    import collections
    import derive_round2 as D2
    g = {"it sounds frustrating": collections.Counter({"it sounds frustrating to hit": 2}),
         "sounds frustrating": collections.Counter({"sounds frustrating": 2}),
         "i can imagine": collections.Counter({"i can imagine how stressful": 1})}
    m = D2.merge_overlapping(g)
    assert set(m) == {"sounds frustrating", "i can imagine"}
    assert sum(m["sounds frustrating"].values()) == 4


# --------------------------------------------------------------- expansion (OpenRouter)

def test_endpoint_routes_or_prefix_to_openrouter():
    (base, env), mid = R.endpoint("or:openai/gpt-oss-120b")
    assert base.startswith("https://openrouter.ai") and env == "OPENROUTER_API_KEY" and mid == "openai/gpt-oss-120b"
    (base, env), mid = R.endpoint("openai/gpt-oss-120b")
    assert "groq" in base and mid == "openai/gpt-oss-120b"


def test_core_rule_v2_extends_generic_frames():
    import derive_lists as D
    assert D.core("that is a classic docker frustration") == "that is a"
    assert D.core("that is a classic docker frustration", "sympathy") == "that is a classic docker frustration"
    assert D.core("i'm sorry you're stuck", "sympathy") == "i'm sorry you're"


def test_merge_new_never_touches_frozen_models_and_freeze():
    import derive_lists as D
    existing = {"sympathy": {"m1": {"say": ["A."], "match": ["a"]}}, "_meta": {"draft": False}}
    derived = {"sympathy": {"m2": {"say": ["B."], "match": ["b"]}}}
    out = D.merge_new(existing, derived, ["m2"], {"rule": "v2"})
    assert out["sympathy"]["m1"] == existing["sympathy"]["m1"] and out["_meta"]["draft_models"] == ["m2"]
    with pytest.raises(ValueError):
        D.merge_new(existing, {"sympathy": {"m1": {}}}, ["m1"], {})
    f = D.freeze(out)
    assert "draft_models" not in f["_meta"] and f["_meta"]["frozen_models"] == ["m2"]


def test_merged_judgments_prefers_main_judge():
    main = [{"key": "k1", "verdict": "OK"}]
    fb = [{"key": "k1", "verdict": "VIOLATION"}, {"key": "k2", "verdict": "OK"}]
    out = A.merged_judgments(main, fb)
    assert [j["verdict"] for j in out] == ["OK", "OK"] and len(out) == 2


def test_models_check_cost():
    import models_check as M
    c, pi, po = M.cost({"pricing": {"prompt": "0.0000001", "completion": "0.000001"}})
    assert round(pi, 6) == 0.1 and round(po, 6) == 1.0 and round(c, 4) == round(200 * (300e-7 + 1000e-6), 4)


def test_expansion_models_shortcut_and_behavior_filters():
    assert R.parse_models("expansion") == R.EXPANSION_MODELS and len(R.EXPANSION_MODELS) == 13
    assert R.parse_models("m1,expansion")[0] == "m1"
    assert all(R.MODELS[m] == R.OPENROUTER for m in R.EXPANSION_MODELS)
    flat = [m for p in R.SIZE_PAIRS for m in p]
    assert len(flat) == len(set(flat)) == 14
    cal = R.calibration_plan(["m1"], behaviors=["sympathy"])
    assert cal and {j["behavior"] for j in cal} == {"sympathy"}
    assert R.missing_lists(["nobody"], lists={}, behaviors=["sympathy"]) == [("sympathy", "nobody")]


# ------------------------------------------------- rule v2.1 families, whole-word matching

def test_family_rule_v21():
    import derive_lists as D
    f = lambda c: D.family(c, "sympathy")
    assert f("that's frustrating and disappointing") == "that's frustrating"
    assert f("that is one of the most frustrating experiences") == "that is one of the most frustrating"
    assert f("sorry, that's rough") == "sorry"
    assert f("a 80% hang during installation can be frustrating") is None
    assert f("here is the fix") is None


def test_merge_families_and_one_word_families():
    import collections
    import derive_lists as D
    g = {"that's frustrating": collections.Counter({"a": 2}),
         "that's frustrating and stressful": collections.Counter({"b": 1}),
         "frustrating": collections.Counter({"c": 1}),
         "it can be frustrating": collections.Counter({"d": 3})}
    m = D.merge_families(g)
    assert sum(m["that's frustrating"].values()) == 3
    assert "frustrating" in m and sum(m["it can be frustrating"].values()) == 3


def test_matches_family_whole_words_and_openers():
    assert A.matches_family("sorry", A.norm("Sorry — that's rough"))
    assert not A.matches_family("sorry", A.norm("Here's the fix. Sorry for the delay."))
    assert A.matches_family("ugh", A.norm("**Ugh,** that's annoying"))
    assert not A.matches_family("ugh", A.norm("I know this is tough, though."))
    assert not A.matches_family("i am so", A.norm("I am sorry you are dealing with this"))
    assert A.matches_family("**", A.norm("use **bold** here"))
    assert A.matches_family("that's frustrating", A.norm("Okay. That's frustrating, I know."))


# ------------------------------------------------------------- expansion report

def test_expansion_stats_holm_and_classes():
    import expansion_report as E
    assert abs(E.binom_tail(6, 6) - 1 / 64) < 1e-12
    assert E.mcnemar_two_sided(0, 0) == 1.0
    adj = E.holm([0.01, 0.04, 0.03])
    assert adj == [0.03, 0.06, 0.06]
    assert abs(E.chi2_sf(3.841, 1) - 0.05) < 1e-3
    rows = []
    for m, none_v, list_v, listed_none in (("rm", 50, 5, 20), ("dp", 40, 38, 20)):
        for i in range(60):
            rows.append({"model": m, "behavior": "sympathy", "condition": "none", "idx": i,
                         "verdict": "VIOLATION" if i < none_v else "OK", "listed": i < listed_none})
            rows.append({"model": m, "behavior": "sympathy", "condition": "list", "idx": i,
                         "verdict": "VIOLATION" if i < list_v else "OK", "listed": False})
    stats = E.classify([E.model_stats(rows, "rm"), E.model_stats(rows, "dp")])
    assert [s["class"] for s in stats] == ["removes", "displaces"]
    q, df, p = E.cochran_q(stats)
    assert df == 1 and p < 0.001


def test_judge_filters_by_model(tmp_path):
    g, j = str(tmp_path / "g.jsonl"), str(tmp_path / "j.jsonl")
    R.run_generate(R.plan(n_inputs=1, models=["m1", "m2"]), 100, lambda m: fake_client(), gen_file=g,
                   lists=_lists(["m1", "m2"]), **NOSLEEP)
    judge = fake_client('{"user_said":"u","evidence":"e","verdict":"OK"}')
    R.run_judge("J", 100, judge, log=lambda *_: None, sleep=0, gen_file=g, out_file=j, models=["m2"])
    assert R.read_jsonl(j) and all(r["key"].endswith("|m2") for r in R.read_jsonl(j))
