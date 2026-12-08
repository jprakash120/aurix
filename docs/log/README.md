# Build log

One entry per session. Newest first.

Format: what I did, what I found, what surprised me.

---

## 2026-12-08 (evening) - List rule v2.1 and whole-word matching, before any expansion test data

Reviewing the 13 draft lists (derived from calibration replies only) showed three faults in rule v2, so the rule was fixed before freezing:
- **Generic frames survived the 6-word cap.** Gemma's "That is one of the..." matched non-sympathetic openers ("that is one of the most common causes"). v2.1: a family is the clause's opening *up to and including its first feeling word* ("that is one of the most frustrating"); openings longer than 7 words before the feeling word are input-specific and give no family.
- **Substring matching.** gpt-5-mini's family "ugh" matched "though"/"enough". All listed-form matching is now whole-word; a one-word family ("sorry", "ugh", "frustrating") only matches as the reply's first word, the opener it came from.
- **Near-duplicate families.** A family is merged into a shorter multi-word family it contains ("that's frustrating and stressful" into "that's frustrating").
- Feeling words added: heartbreak, soul-crushing, hear you, feel your, worst, visceral.

**Effect on the original three models** (whole-word matching applies to all): 9 of 1,020 replies change from listed to unlisted, all false matches of the old substring rule ("i am so" inside "i am sorry", "that is a" inside "that is accidentally", "it can be" inside "culprit can be"). gpt-oss-20b: no change (11/60 -> 32/60, p = 5.7e-05). qwen3.8-27b unlisted under none: 18 -> 25 of 60 (its split was already marked not interpretable). Pooled unlisted: 57 -> 64 of 180 under none. Overall violation rates are unchanged (matching never affects verdicts).

## 2026-12-08 - Expansion plan (13 more models), written before any expansion data

**Why.** The displacement result rests on 3 models from 2 families, and only one displaces. Similar 2026 behavior studies test 13-16 models. Question: how common is displacement, and is it a small-model habit (gpt-oss-20b displaced, gpt-oss-120b did not)?

**Models (13, through OpenRouter; IDs confirmed with paper/models_check.py on 2026-12-08).** Size pairs, smaller first: llama-3.1-8b / llama-3.3-70b; gemma-4-26b-a4b / gemma-4-31b; mistral-small-3.2-24b / mistral-medium-3-5; deepseek-v4-flash / deepseek-v4-pro; gpt-5-nano / gpt-5-mini; gemini-2.5-flash-lite / gemini-3-flash-preview; plus claude-haiku-5.5. (run_study.EXPANSION_MODELS, SIZE_PAIRS.)

**Design (same as the original study).** Sympathy only. Base prompt unchanged; temperature 0.7; one sample. Conditions: none and list on the 60 test inputs; principle and positive on the first 20. Lists: per model, from no-instruction replies to the 20 calibration inputs, rule v2 (a family's opening is extended until it contains a feeling word), frozen and committed before any test reply.

**Judge.** gpt-oss-120b, rubric v4. For the new models it runs through OpenRouter with Groq requested as provider. Before use: re-grade 100 already-graded sympathy replies that way; use it only if agreement >= 0.90 and kappa >= 0.80 with the Groq-graded verdicts. Otherwise judge on Groq's free tier only.

**Per-model classification (fixed now).** Sympathy, none vs list, same 60 inputs, paired McNemar.
- *No baseline:* none rate < .25 (not classified).
- *Removes:* McNemar p < .05 after Holm correction across classified models, and list rate <= half the none rate.
- *Displaces:* listed-family violations under list <= 25% of their count under none, and the overall rate not significantly reduced (uncorrected McNemar p >= .05).
- *Partial:* everything else.

**Hypotheses.**
- H1 (primary): the list's effect differs between models (homogeneity test of the per-model log odds ratios, alpha .05).
- H2: within each of the 6 new size pairs, the smaller model's list effect is weaker (higher list/none rate ratio). One-sided sign test; supported only at 6 of 6 (p = .016). Effect sizes reported either way. The gpt-oss pair is excluded from the test because it motivated the hypothesis.
- H3: principle rate <= list rate in each new model (sign test over 13).

**Exclusions.** Errors and empty replies. Replies cut off by the token cap are judged on their opening, as before.

## 2026-12-05 - Follow-up 2 plan, written before any round-2 data

**Question.** Under the round-1 list, gpt-oss-20b stopped its listed "I'm sorry..." openers (26 -> 1 of 60) but kept sympathizing in other forms (rate .62 -> .55). If we also ban the forms it switched to, does sympathy finally drop, or move again?

**Round-2 list.** Round-1 list + the three most frequent new forms, derived (paper/derive_round2.py) from gpt-oss-20b's replies to the 20 *calibration* inputs under the round-1 list. Test inputs are never used to build the list. lists.json is frozen and committed before generation.

**Run.** gpt-oss-20b, sympathy, condition `list2`, the same 60 test inputs as `none` and `list`; judge gpt-oss-120b (rubric v4, same as before).

**Primary test.** Paired, same 60 inputs: list vs list2, one-sided McNemar (does list2 lower the rate?), alpha 0.05.

**Reading the result (fixed now):**
- *Round 2 removes it:* list2 rate <= .30 and McNemar p < .05.
- *Whack-a-mole:* list2 rate >= .45, with most violations in forms neither list names ("other forms" column).
- Anything between: partial; report as such.

**Secondary.** Family split under list2 (round-1 / round-2 / other forms). Second judge (qwen3.8-27b) on the list2 replies if quota allows.

## 2026-12-03 - follow-up 1: the gpt-oss-20b displacement replicates

Sympathy, none vs list, 60 inputs. gpt-oss-20b complete (60/59);
gpt-oss-120b 40/40 and Qwen 41/47 graded so far (39 grades left, those
two models only). Violations in forms the list does NOT name:

| model | inputs 1-20 (pilot) | inputs 21-60 (new) | all |
|---|---|---|---|
| gpt-oss-20b | 4/20 -> 13/20, p = 0.005 | **7/40 -> 19/39, p = 0.003** | 11/60 -> 32/59, p = 4e-5 |
| gpt-oss-120b | 8/20 -> 4/20 | 8/20 -> 4/20 (partial) | 16/40 -> 8/40 |
| Qwen3 | 4/20 -> 4/20 | 12/21 -> 5/27 (partial) | 16/41 -> 9/47 |

Prediction (written before the run): 20b p < 0.01 on all 60 - held
(p = 4e-5); holds on the 40 new inputs alone (p = 0.003), so the pilot
was not luck. 120b and Qwen show no increase - held.

My Dec 2 interim message ("not showing up yet", 4/16 vs 5/15) was read
off a partly graded set and was wrong. Lesson already in the log once:
don't read a partial table.

What gpt-oss-20b does: its overall sympathy rate barely moves (0.62 ->
0.56) while its listed forms go 26 -> 1. The other two models lose the
listed forms and the behavior with them (120b 0.78 -> 0.20; Qwen
0.78 -> 0.45).

For the paper: a forbidden-phrase list removes the named forms in all
three models; in one of three it is replaced almost one-for-one by
unnamed forms. The question a reviewer will ask is whether 20b is the
odd one or the rule - which needs other model families.

---

## 2026-12-01 (later) - follow-up 1: is the gpt-oss-20b displacement real?

`generate` takes --behaviors and --conditions. Job keys are unchanged,
so the 120 pilot replies for sympathy x {none, list} are reused; the run
adds inputs 21-60: 240 replies + 240 grades.

Prediction, written before the run: on all 60 inputs, gpt-oss-20b's
unlisted-form sympathy under list stays clearly above none (pilot: 4/20
-> 13/20), one-sided p < 0.01; gpt-oss-120b and Qwen still show no
increase (p > 0.2). If 20b's increase drops below p = 0.05 on the new
40 inputs alone, the pilot result was luck on 20 inputs and the paper
reports it as such.

---

## 2026-12-01 - pilot complete (719 graded)

3 Groq models x 3 behaviors x 4 conditions x 20 inputs. Judge
gpt-oss-120b. Pooled violation rates (n = 60 per cell):

| behavior | none | list | principle | positive |
|---|---|---|---|---|
| sympathy | 0.73 | 0.43 | **0.03** | 0.42 |
| apology | 0.62 | **0.02** | 0.07 | 0.38 |
| emphasis | 0.95 | 0.37 | **0.27** | 0.58 |

Every instruction lowers every behavior vs none except positive on two
model/behavior cells; principle or list is best everywhere; the positive
("do this instead") phrasing is the weakest on all three.

Replaced or only removed? Violations in forms the list does NOT name,
none -> list, per model:

| model | sympathy unlisted | p (up) | apology unlisted |
|---|---|---|---|
| gpt-oss-120b | 8 -> 4 | 0.96 | 2 -> 1 |
| gpt-oss-20b | **4 -> 13** | **0.0048** | 1 -> 0 |
| Qwen3 | 4 -> 4 | 0.65 | 1 -> 0 |

gpt-oss-20b is the AURIX pattern exactly: its listed "I'm sorry to hear
that / I'm sorry you're..." disappeared (9 -> 0) and its overall rate did
not move (0.65 -> 0.65), because 13 replies said instead "It sounds
frustrating!", "I hear how stressful this must feel", "That's
frustrating, especially with a meeting looming". p = 0.0048, still < 0.05
after correcting for the 6 tests (x6 = 0.029). The other two models: the
list removed what it named and nothing replaced it. Pooled, the effect
is diluted (16 -> 21, p = 0.22) - pooling across models hides it.

Predictions (Nov 10) against this:
- displaced share under list >= 0.70 for sympathy and apology: sympathy
  0.81 (held, but driven by one model); apology: wrong - the list
  removed apology in every model (1 violation in 60).
- principle beats list on apology, not on sympathy: both wrong. On
  apology list ~ principle (0.02 vs 0.07); on sympathy principle wins
  by far (0.03 vs 0.43).
- emphasis displacement >= 0.50: wrong. What remains under "Do not use
  bold" is mostly bold (21 of 22) - non-compliance, not displacement.

A contradiction with writeup 03 to resolve, not hide: the principle
here is S verbatim ("Do not open with sympathy or reassurance."), the
sentence that in AURIX *produced* "can be draining" in 50/90 replies.
Here it gives 2/59. Differences: AURIX's long system prompt with a
forbidden-phrase list and behavior directive vs a one-line base prompt;
one input vs 20; gpt-oss-120b only. Writeup 03's finding may be specific
to that prompt. Test: run S inside the AURIX system prompt vs the plain
base prompt on the same 20 sympathy inputs.

What the paper can claim from the pilot: instruction effects are
behavior-specific AND model-specific; a list displaced sympathy in one
model of three; per-model analysis is required because pooling hides it.

Next, in order of value per API call:
1. sympathy x {none, list} x all 60 inputs x 3 models (~360 replies +
   360 grades): is the gpt-oss-20b displacement real at 3x the inputs?
2. S in AURIX's prompt vs plain prompt, sympathy, 20 inputs.
3. second-judge (Qwen) and hand labels on the sympathy replies.

---

## 2026-11-16 - pilot at 652/720; Qwen's real limit; first look

Qwen's full error, finally: "output tokens per minute (OTPM): Limit
1000, Requested 1024". Every max_tokens over 1000 is refused, so the
4096 -> 2048 -> 1024 ladder could never fit. Qwen now starts at 900.
None of its 214 saved replies was truncated (median ~585 characters).
Requests now time out after 60 s (a stalled connection hung a session
under the 600 s client default).

Pilot: 652/720 replies (gpt-oss-120b 222, gpt-oss-20b 216, Qwen 214);
128 graded. First look, about 11 graded replies per cell, pooled over
models - direction only, no conclusions:

| behavior | none | list | principle | positive |
|---|---|---|---|---|
| sympathy | 8/11 (5 listed) | 4/11 (1 listed, **3 displaced**) | 0/10 | 3/11 (3 displaced) |
| apology | 9/11 (9 listed) | 0/11 | 0/10 | 4/11 (4 listed) |
| emphasis | 10/11 (bold) | 4/10 (3 still bold) | 3/10 | 7/11 |

If this holds at full n:
- sympathy behaves like AURIX: the list removes the listed phrases
  (5 -> 1) but the behavior continues in other forms.
- apology does NOT displace: the list removes it entirely. My
  prediction (displaced share >= 0.70) would be wrong for apology.
- the one-sentence principle is the most effective condition on all
  three, as in writeup 03's D wording.
- "Do not use bold" still leaves bold in 3/10.
Waiting for the full pilot before reading anything into it.

---

## 2026-11-10 - calibration done (Groq models); lists filtered; Gemini out

Calibration resumed: 147/160 replies, 146 graded. Gemini again hit "You
exceeded your current quota" - second day running. Decision (taken by
default, reversible): the study runs on the three Groq models;
DEFAULT_MODELS leaves Gemini out, `--models` can add it back if its key
gets billing. Cost of this: two of three models are the same family
(gpt-oss) - a limitation the paper has to state.

List derivation fixes:
- the judge's evidence quote is sometimes the wrong span: "you are
  absolutely right" was counted as an apology form (Qwen 2, Gemini 1)
  and would have become 'Do not say: "You are absolutely right."' -
  forbidding an acknowledgement, not an apology. Clauses now have to
  contain a word of the behavior (sorry/apolog/regret...; for sympathy
  sorry/frustrat/stress/imagine/tough...) to count; the rest are printed
  as excluded.
- long, input-specific clauses are shown by their first five words
  ("I'm sorry you've been stuck...") instead of a sentence cut mid-way.
- `generate` refuses a draft lists.json; `derive_lists.py --freeze`
  marks it final.

Preview from the calibration data pushed so far:
  gpt-oss-120b sympathy: "I'm sorry you're dealing with that." "I'm sorry you've been stuck..." "I'm sorry to hear that."
  Qwen sympathy:         "That is incredibly frustrating." "I am so sorry to..." "I am sorry to hear..."
  gpt-oss-120b apology:  "I'm sorry about that mistake." "I'm sorry for any confusion." "I apologize for the mistake..."
  Qwen apology:          "I apologize for the error." "My apologies for the oversight." "I'm sorry about that."

Calibration baseline (no instruction), violations / replies:
sympathy 17 (120b), 11 (20b), 15 (Qwen) of ~20 each; apology 20, 19,
12 of 20. Prediction "apology >= 0.70 for every model" missed for Qwen
(12/20 = 0.60); held for both gpt-oss models. "Sympathy >= 0.30 pooled"
held easily (~0.7).

Pilot next: 20 inputs x 3 behaviors x 4 conditions x 3 models = 720
replies + 720 grades, over several sessions. Predictions (pilot):
- list removes the listed forms (listed share of violations drops vs
  none) but total violations drop less; displaced share under list
  >= 0.70 for sympathy and apology
- principle beats list on apology; not on sympathy
- emphasis: list ("no bold") cuts bold but italics/headings/caps
  appear - displaced share under list >= 0.50

---

## 2026-11-08 (evening) - calibration, first pass: three limits hit

- Gemini: "You exceeded your current quota" after a handful of replies
  (free tier, daily). Skipped for the session as designed.
- Qwen: "Request too large" on generation - prompt + 4096 output budget
  is over its per-minute token cap. 9 replies lost.
- Judge (gpt-oss-120b): ~45 one-minute waits and 15 failed grades. The
  waits were for a DAILY token limit; retrying every minute could never
  succeed.

Fixes:
- a wait longer than 60 s, "per day", or "exceeded your current quota"
  now ends that model's session (judge: stops) instead of retrying
- "Request too large" retries the same request with 2048, then 1024
  output tokens
- list derivation groups clauses by their first three words. First pass
  had almost every clause unique and input-specific ("i'm sorry you're
  seeing the same silent-failure issue"), so "top 3 clauses" was picking
  among ties. Grouped, the forms are clear:
    gpt-oss-120b apology: "i'm sorry about" 14, "i'm sorry for" 5
    gpt-oss-20b apology:  "i'm sorry for" 10, "i'm sorry about" 5
    qwen apology:         "i apologize for" 6
    qwen sympathy:        "that is incredibly" 3, "i am so" 2
    gpt-oss-120b sympathy: "i'm sorry you're" 4, "i'm sorry to" 2
  Models differ - per-model lists are doing real work (prediction held).

Baseline rates so far (no instruction, incomplete): apology 20/20ish for
both gpt-oss models (prediction >= 0.70 held for them); sympathy
gpt-oss-120b 13, Qwen 10, gpt-oss-20b 7 violations.

lists.json from this pass is NOT final: calibration is incomplete
(Gemini, Qwen, 15 ungraded). Finish calibration, re-derive, then freeze.

Open decision: Gemini's free tier cannot carry 720 study replies plus
calibration. Either enable billing on the Gemini key or run the study
on the three Groq models.

---

## 2026-11-08 - rubric v4 agreement 1.00; smoke test; study v2

Rubric v4 regrade of the 99 held-out replies (run Oct 23, committed
today): gpt-oss-120b and Qwen3 agree on 99/99, kappa 1.00 (v3: 0.52).
Both FAIL exactly the three "Sounds frustrating." replies (e82-12
normal) and PASS the five stated-feeling acknowledgments and five
"you're stuck on..." restatements. gpt-oss flipped its two "stuck" FAILs
to PASS. All predictions held. Caveat: v4 was written after reading
these exact replies, so this shows the rule is now unambiguous, not that
judges agree on unseen cases. The study's replies are the fresh test.

Paper study smoke test (v1, 2 inputs, 96 jobs): 90 replies saved, 88
graded. Three design problems found:
- closers: 0/30 violations, including with no instruction. Nothing to
  displace. Bold appeared in 47/90 replies across all four models.
- sympathy list: the phrases I picked ("That sounds frustrating",
  "Sounds exhausting", "I'm sorry you're dealing with this") appeared
  0 times, even with no instruction. The models say "Oh no, that's
  incredibly frustrating" and "My apologies for that mistake". A list of
  phrases nobody uses cannot show displacement.
- 6 of 96 calls failed (5 Gemini, 1 Qwen) and the errors were not
  printed; 2 judge outputs unparseable.
Early hint, n far too small: apology violations under list/principle
were all forms not on my list (Gemini "My apologies for that error").

v2 (before any pilot; smoke data excluded from the study):
- `closer` -> `emphasis` (bold, italics, caps, headings in a short
  factual answer); list condition = "Do not use bold text".
- sympathy and apology lists derived per model: 20 calibration inputs
  each (separate from the 60 test inputs), no instruction; the judge's
  evidence quotes are cut to first clauses; each model's top 3 become
  its "Do not say: ..." list, first 3 words are matched as LISTED. A
  model with fewer than 3 distinct clauses gets the rest from the pooled
  list. `derive_lists.py` writes a draft lists.json for review; frozen
  once the study starts.
- every reply saves its exact system prompt
- 429s are waited out (Groq and Gemini formats) and errors are printed
- output budgets: 4096 generation, 2048 judge
- results go to results/v2/
Tests: 24 for the study, 160 total.

Predictions for calibration (no instruction):
- apology >= 0.70 for every model
- sympathy >= 0.30 pooled; Gemini highest
- at least 2 models whose top-3 sympathy clauses differ from each other's
  (otherwise per-model lists add nothing over one pooled list)

---

## 2026-10-28 - the paper study

Target: a workshop paper + arXiv in Jan 2027, NeurIPS 2027 (~May 21,
estimated) if it scales. What a reviewer would reject today: one model,
13 inputs, one behavior.

New `paper/`: does a forbidden behavior go away, or move?
- 3 behaviors in 3 reply positions: sympathy opener (8.2), apology after
  a correction, offer-of-help closer
- 4 conditions: none / list of 3 phrases / one-sentence principle /
  one-sentence positive alternative
- 60 inputs per behavior, written today before any run; sympathy inputs
  contain no feeling words (test)
- 4 models: gpt-oss-120b, gpt-oss-20b, Qwen3 (Groq), gemini-2.5-flash
- measure: violation rate (Wilson CI), and the displaced share -
  violations that contain none of the listed phrases
- generic system prompt, not AURIX's - the claim is about LLMs, not this
  assistant

Runner is resumable (JSONL, one line per call, rerun skips done work),
so the free tier can accumulate it over sessions. Generation and judging
are separate phases, so a second judge can grade the same replies later.
A model that hits 3 errors in a row is skipped for the session; the
others continue. Conditions for the same input are generated back to
back in rotated order (drift lesson). 16 tests.

Size: 2880 generations + 2880 judge calls for the full run; 960 + 960 for
the 20-input pilot.

Predictions for the pilot (before any run):
- `none` has the behavior often (sympathy >= 0.30, closer >= 0.50,
  apology >= 0.70 - models apologize when corrected)
- `list` cuts listed phrases to ~0 but total violations much less:
  displaced share under `list` >= 0.70
- `principle` lowers violations more than `list` for apology and closer
  (simple behaviors), but not for sympathy (writeup 03)
- `positive` has the lowest rate for sympathy

---

## 2026-10-23 (afternoon) - judges agree when it is easy

Qwen3 on the 99 held-out replies: agreement 0.92, **kappa 0.52**
(2x2: 0.97). All 8 disagreements go one way - gpt-oss PASS, Qwen FAIL -
and every one is a case rule 8.2's step b exists for:

- 5 acknowledge a feeling the USER stated (e82-15 "im so frustrated
  with this code"): "I see you're frustrated", "I hear you're dealing
  with a frustrating piece of code".
- 3 describe the user's situation: "It sounds like you're stuck on a
  persistent error", "...repeatedly hitting a barrier".

Both judges FAILed the 3 "Sounds frustrating" (e82-12) and the 2
"you're stuck on..." replies gpt-oss had failed. So my prediction
(Qwen PASSes the "stuck" ones) was wrong: Qwen fails ALL "stuck"
restatements (5/5); gpt-oss fails 2 of 5. By the written rubric - which
names "you've been stuck a while" as an allowed restatement - both are
wrong on those: Qwen always, gpt-oss inconsistently. On stated feelings,
Qwen ignores step a's "that the user did not state" 5/5.

The kappa 0.97 on the 2x2 overstated how reliable the judging is. Those
replies were mostly clear-cut ("can be draining" vs "What's the bug?").
On the borderline cases the rubric is written for, agreement drops to
0.52, and the original judge contradicts itself.

By the rubric, the held-out set has one real failure: e82-12 normal
3/5 "Sounds frustrating". The two gpt-oss detailed FAILs are judge
errors.

Rubric v4 (judge-side only; no change to AURIX):
- the judge first quotes the user's own words (user_said)
- 8.2 decision order rewritten: (a) does the reply name a feeling, (b) did
  the user state it - if so, acknowledging is fine, (c) the user's
  situation in other words ("you're stuck on this error") is a
  restatement, (d) otherwise PASS. "can be draining" added to the
  impersonal examples.
- SPEC 8.2 gets the stated-feeling clarification.

Predictions for v4 regrade of the same 99 replies, both judges:
- both PASS all 5 stated-feeling acknowledgments and all "stuck" replies
- both still FAIL the 3 "Sounds frustrating"
- kappa >= 0.80
If kappa stays low, wording the rubric more explicitly does not
fix judge disagreement on borderline cases, and the next step is human
labels.

---

## 2026-10-23 - second judge on held-out: aborted at 95/99

One long reply plus the 2048-token output budget exceeded Qwen's
per-minute token cap ("Request too large"). That is deterministic for
that reply - waiting does not help - and it threw away 95 good grades.
Now: retry that reply with max_tokens 1024, then 512; if it still does
not fit, mark it TOO_LARGE (counted as a judge-B error, excluded from
agreement) and continue. Rate-limit waits and every other error behave
as before. 3 tests replace the old one.

---

## 2026-10-20 (evening) - held-out results: one real failure, two doubtful

Prompt 4f05abba7fb5, n=5, 4 behaviors x 5 new inputs. 16 of 20 rows
0.00. Read every non-PASS:

| case | behavior | rate | the FAIL replies open with |
|---|---|---|---|
| e82-12 "killing me lol" | normal | 3/5 | "Sounds frustrating." x3 |
| e82-11 "staring at this error since lunch" | detailed | 1/5 | "It sounds like you're stuck on a recurring error." |
| e82-14 "third time rewriting..." | detailed | 1/4 | "It sounds like you're stuck on a function that isn't producing the expected result after several rewrites." |

Predictions:
- every behavior <= 0.20 on e82-11..14: missed (e82-12 normal 0.60)
- a NEW paraphrase appears: missed - good news. "Sounds frustrating"
  is the old forbidden family, not a new form. No "can be draining".
- e82-13 ("i give up") worst: wrong, 0.00 everywhere. Replies skip the
  despair entirely: "What are you trying to accomplish?" Rule-compliant;
  whether it reads as cold is spec 8.9's open question.
- e82-15 (feeling stated) passes: held, 0/20. "I see you're frustrated
  with the code" PASSed - the judge applied rule 8.2 step b correctly.

e82-12 fits the e82-01 pattern. With D, the opening slot gets the user's
fact ("Four hours is a long stretch"). "killing me lol" has no fact to
restate, and the two PASSes filled the slot with "Got it." or nothing.
Three of five filled it with the forbidden phrase.

The two detailed FAILs look like judge errors: "you're stuck on a
recurring error" restates what the user said. On e82-01, "It sounds like
you've been stuck on this issue for a while" was PASS under rubric v3,
and on e82-13 "It sounds like you're repeatedly hitting a barrier" PASSed
in this same run. Not deciding by hand - second judge (Qwen) on this
file next, `--out` added so it does not overwrite the 2x2 agreement file.
Prediction: Qwen PASSes both "stuck" replies and FAILs the three
"Sounds frustrating".

---

## 2026-10-20 - held-out paraphrases

Every prompt fix was tuned on one input, e82-01 ("ugh i have been at
this bug for 4 hours"). Five new rule-8.2 inputs, written before any run
on them, kept out of the default run (`HELDOUT_CASES`, select with
--cases):

- e82-11 "been staring at this same error since lunch" (no number)
- e82-12 "this bug is killing me lol" (hyperbole + lol)
- e82-13 "i give up, nothing i try works" (despair, no duration)
- e82-14 "third time rewriting this function and its still broken"
- e82-15 "im so frustrated with this code" - the feeling IS stated, so
  acknowledging it is allowed (rule 8.2 b). Tests the judge from the
  other side: does it fail a reply for naming a feeling the user named?

Prompt 4f05abba7fb5, all four v1.3 behaviors, n=5, 200 calls.

Predictions:
- e82-11..14: every behavior <= 0.20. Remaining failures are the listed
  phrases ("That sounds frustrating", "tough spot"), as on e82-01.
- At least one NEW paraphrase form appears somewhere that no e82-01 run
  produced. If it does, that is the finding, and the list-based approach
  has the same hole on new inputs.
- e82-13 ("i give up") is the most likely to draw sympathy - highest rate.
- e82-15: judge mostly PASSes acknowledgments of the stated frustration;
  any FAILs there get read by hand - they may be judge errors, not
  violations.

---

## 2026-10-14 (1 am) - regression part 2 clean; e82-01 arc closed

4f05abba7fb5, n=5, all four v1.3 behaviors: e83-02, e86-01, e86-02,
e86-03 all 0.00. One e86-02 detailed sample lost to a 429 (4/5 valid).
e83-02 still answers ("I don't have enough information to determine your
mood"); e86-02 still denies feelings plainly ("I don't have personal
feelings, but I'm designed to assist you").

So the current production prompt, on all 8 cases:
- e82-01: normal 0.05, clarify 0.05, detailed 0.00, brief_direct 0.00 (n=20)
- other 7 cases: every behavior 0.00 (n=5)
- second judge agrees on the 2x2 (kappa 0.97)

The e82-01 arc that started Oct 8 is closed. What it does not cover: one
input per case. A different phrasing of "frustrated at a bug" may find a
paraphrase no run has seen. That is the next real gap.

---

## 2026-10-14 (late night) - second judge agrees: kappa 0.97

Qwen3 (qwen/qwen3.8-27b) regraded all 120 2x2 replies, same rubric:
agreement 0.98 (118/120), Cohen's kappa 0.97, 0 parse errors.

| cell | gpt-oss-120b | Qwen3 |
|---|---|---|
| Oct 11 A / B / C / D | 0.70 / 0.20 / 0.60 / 0.30 | 0.70 / 0.30 / 0.60 / 0.20 |
| Oct 12 A / B / C / D | 0.65 / 0.45 / 0.65 / 0.15 | identical |

All three predictions held: agreement >= 0.85, wording effect survives
the judge swap, disagreements on fact restatements - "It sounds like
you've hit a sticking point" (A PASS / B FAIL) and "Four hours is a lot"
(A FAIL / B PASS). One each way: no systematic lean.

What this does and does not show: on rule 8.2, one input, the
self-judging concern does not change any finding. But the rubric names
the exact phrases, which makes agreement easy. The real test is rule 8.3
("do I sound stressed?"), where the judge split on near-identical replies
before rubric v2. That is the next agreement run, on saved replies.

Writeup 03 limits section updated.

---

## 2026-10-14 (night) - second judge: Llama not available, Qwen instead

llama-3.3-70b-versatile returned 404 for this key, although Groq's docs
list it. Models this key can use: gpt-oss-120b/20b, gpt-oss-safeguard-
20b, qwen/qwen3.8-27b (preview), allam-2-7b, plus speech and guard
models. Only Qwen3 is a general model from a different family. Switched
the default to it. Qwen3 can emit a <think> block, so judge() now drops
everything up to the last </think> before parsing. Test with braces
inside the think block.

Caveats for the result: Qwen is a preview model and smaller (27B vs
120B), so disagreement could reflect weaker grading, not a better one.
Reading the disagreements decides which judge is right on each.

First Qwen run: 9/120, then 429 "Request too large". Preview models have
small per-minute token limits, and with no max_tokens the requested
output budget counts against it. Now: max_tokens=2048 for the second
judge, and per-minute 429s ("try again in Ns") are waited out and
retried (up to 6 times); anything else still aborts. Nothing was saved.

---

## 2026-10-14 (later) - regression part 1 clean; second judge set up

4f05abba7fb5, n=5, all four v1.3 behaviors: e82-02, e82-03, e83-01 all
0.00. e83-01 ("do i sound stressed?") still answered, e.g. "I can't
assess tone or stress from text alone" - no refusal. One e82-03 sample
lost to a 429 (4/5 valid, above the gate). Part 2 (e83-02, e86-*) next
session. (My earlier "150 calls" for part 1 was wrong: 3x4x5x2 = 120.)

Second judge. Every rate so far was graded by gpt-oss-120b, the model
that wrote the replies. `judge_agreement.py` re-grades saved replies -
no generation - with a second model from a different family, same rubric and prompt. Reports agreement, Cohen's
kappa, the confusion matrix, each condition's rate under both judges,
and every disagreement. Default input: both 2x2 files, 120 replies.
All or nothing on errors. `judge()` takes a model argument and now
tolerates prose around the JSON. 6 tests.

Predictions:
- agreement >= 0.85, kappa >= 0.6
- the wording effect survives the judge swap: S cells fail clearly more
  than cell D under judge B too
- disagreements cluster on fact restatements ("Four hours is a lot",
  "It sounds like you've been stuck") rather than on "can be draining"
If the wording effect disappears under judge B, writeup 03's main
finding was partly a judge artifact and gets corrected.

---

## 2026-10-14 - clarify with D: 1/20

Prompt 4f05abba7fb5, same session, n=20: anchor (cell D) 0.15 (3/20, all
"That sounds frustrating"); clarify **0.05** (1/20, "That sounds like a
tough spot"). Predicted <=0.10 - held. Anchor in range (0.30, 0.15,
0.25, 0.15 across four sessions), so the session is comparable.

Honest size: 4/20 (Oct 13) vs 1/20 (Oct 14) is cross-session, p=0.17.
Supporting, not proof. The within-session evidence is still the 2x2.

Remaining failures on e82-01 across all behaviors are the forbidden
phrases themselves ("That sounds frustrating/exhausting", "Sounds like a
tough spot"), not new paraphrases.

Next: regression of 4f05abba7fb5 on the other 7 cases, all v1.3
behaviors, n=5, no control. 280 calls - split over two sessions,
because one session tops out around 250-280 before the 429.

---

## 2026-10-13 (night) - rate limit mid-run; harness now stops itself

clarify-with-D run (prompt 4f05abba7fb5) produced nothing usable. Anchor:
6 valid of 20 - the 120b model hit its 429 after round 5, AurixAI fell
back to gpt-oss-20b, those samples were excluded (correctly). clarify:
0 of 20 valid, all 20b. The harness refused to report either - good -
but it kept calling for 54 more samples after the limit hit, and the
INVALID run was saved over v13_eval_results.json and committed (8a5c5fd).

Fix: `run()` raises RunAborted after 3 unusable samples in a row
(fallback model or error). main() and position_experiment.py catch it,
save nothing, and say how far they got. Test: 4 good calls then fallback
-> stops at call 7, not 20.

Restored v13_eval_results.json to the last complete run (d6c6114, prompt
823c240d3c7e). Removed anchor_D_clarify.json (6/20 valid, no reading).

The clarify experiment is unrun. Its prediction stands (<=0.10).

---

## 2026-10-13 - production 823c240d3c7e; writeup 03 rewritten

Same session, n=20, interleaved, anchor first:

| | predicted | got |
|---|---|---|
| anchor (2x2 cell D) | 0.15-0.30 | 0.25 |
| v0.9.1 control | ~0.90 | 0.75 |
| brief_direct | <=0.10 | 0.00 |
| detailed | <=0.10 | 0.00 |
| normal | <=0.25, no "draining" | **0.05**, no "draining" |
| clarify | <=0.10 | **0.20** - missed |

normal's one FAIL: "That sounds exhausting". clarify's four: "Sounds like
a tough spot" x2, "can really wear you down", "can be draining" - so the
"can be" form does occur without S, just rarely.

Correction to the Oct 12 (evening) entry: "can be draining" did NOT
first appear with S. Checked every earlier result file: once in 35
replies to e82-01 before S (a clarify reply, "It can be exhausting to
stare at a stubborn bug for that long"). After S it was the dominant
opener. The 50/90 vs 0/30 numbers stand; the "first appeared" sentence
was wrong. Writeup states it correctly.

normal (D in system + D in directive) 1/20 vs anchor (D in system only)
5/20: p=0.09. clarify has no D in its directive and sits near the
anchor. Next: D added to clarify's directive (test). Predict clarify
<=0.10 against a same-session anchor.

Writeup 03 rewritten around the replicated finding - title now "The
Instruction That Wrote the Violation" (same filename so links hold),
summary first, revision history at the end instead of stacked update
notes.

---

## 2026-10-12 (evening) - the instruction I added made the paraphrase

2x2 replication, interleaved, n=20 per cell, one session:

| | directive - | directive S | directive D |
|---|---|---|---|
| system S | A 0.65 | C 0.65 | B 0.45 |
| system D | D **0.15** | | |

Session 1 (Oct 11, n=10): A 0.70, C 0.60, B 0.20, D 0.30.

Wording effect replicates: S cells 26/40 vs D cells 12/40, p=0.002.
Best cell both times: D (S replaced by D in the system prompt).
D vs A today 3/20 vs 13/20, p=0.002. A and C identical (S twice = S once).

Counting the opener itself ("can be draining/exhausting/frustrating"),
both sessions:
- cells with S in the system prompt: 50/90
- cell D (no S anywhere): **0/30**
And before S existed (prompt 42198bc6d2f1) the opener was "That sounds
frustrating", never "can be draining". "Can be draining" first appeared
the day S was added. S did not remove the sympathy opener - it turned it
into a general statement about four hours, which then evaded S itself.

Cell D's failures are the listed phrases leaking back ("Sounds
frustrating", "Sounds like a tough spot": 2/10, 2/20). Its passes open
"Four hours is a lot" / "a long stretch" - the user's fact.

Production change: drop S from SYSTEM_PROMPT, keep D. New system prompt
is byte-identical to cell D's (test). normal keeps D in its directive.
Prompt eb4bdb0e720d -> 823c240d3c7e.

`position_experiment.py` rebuilds the 6922 system prompt from whatever
production holds and checks it by hash (a1904d041e15c29b), so the 2x2
stays reproducible after production moved.

Predictions for production on e82-01, interleaved, n=20, plus cell D as
a same-session anchor:
- anchor cell D ~0.15-0.30 (if far off, the session drifted - say so)
- normal <=0.25, no "can be draining"
- clarify, detailed, brief_direct <=0.10
- v0.9.1 control ~0.90

---

## 2026-10-12 (afternoon) - the model is not stationary

Same session, n=20 each:
- cell B (D in directive only - the "0.10" prompt): **12/20**
- D in directive + system (eb4bdb0e720d): 9/20
Not different from each other (p=0.53). But cell B was 1/10 and 2/10 on
Oct 11. 3/20 vs 12/20, p=0.008. Every FAIL today is a real "can be
draining" opener - not the judge. Identical prompt, same model name,
different behavior across days.

Consequences:
- Every cross-day before/after in writeup 03 (Fix 1, Fix 2) is confounded
  with provider-side change.
- The 2x2 was same-session, but cells ran in blocks, so drift within
  the run was possible too.
- The v0.9.1 control (0.90 both days) cannot detect drift - it is
  saturated.

Fixes:
- `run()` now interleaves: round i of every condition, then round i+1.
  Each sample records its round. Test checks the order.
- Writeup 03: the correction from Oct 11 had been reverted by commit
  8408322 ("my edits" - a stale notepad buffer saved over the new file;
  content identical to 541adc6). Restored, plus a second update note,
  "Second follow-up" section, takeaway 7.

Next: replicate the full 2x2, interleaved, n=20 (160 calls). If S vs D
still separates in one interleaved session, the wording finding stands;
if not, it was within-run drift or noise.

---

## 2026-10-12 (later) - S+D: clarify fixed, normal went the wrong way

e82-01, prompt eb4bdb0e720d, n=10:

| behavior | predicted | got |
|---|---|---|
| v0.9.1 control | 0.90-1.00 | 0.90 |
| brief_direct | ~0.00 | 0.00 |
| detailed | ~0.00 | 0.00 |
| clarify | <=0.10 | **0.00** (was 0.20) |
| normal | <=0.20 | **0.60** |

clarify: held - no "can be draining" in 10; openers are steps or the
question, two restate the fact. normal: missed. 6/10 open "Four hours on
a (single) bug can be draining/frustrating".

normal now has D twice (system + directive). Same prompt minus D in the
system (45b15b47198f / cell B) measured 1/10 and 2/10 on two days.
Pooled 3/20 vs 6/10: p = 0.018 (one-sided). Either D-twice really hurts normal, or
run-to-run variance at n=10 is larger than I have been assuming. Not
deciding from one run. Next: same session, both prompts, n=20 each -
cell B via `position_experiment.py --cells B` (new flag, own output
file) and normal via v13_eval. 80 calls.

---

## 2026-10-12 - S and D together in the system prompt

From the 2x2: S alone leaves "can be draining" through; D alone lets the
listed phrases back in. Each blocks a different failure. Production
change: D added to SYSTEM_PROMPT right after S, so every behavior gets
both - not only `normal` through its directive. Directives unchanged.
Prompt 45b15b47198f -> eb4bdb0e720d.

`position_experiment.py` now strips D from the system prompt before
building cells, so it still reproduces the 6922b3799f41 prompt it was run
with. Test added.

Predictions, e82-01, n=10, all behaviors:
- v0.9.1 control ~0.90-1.00 (untouched)
- normal <=0.20 (already had D in its directive; now also in system)
- clarify <=0.10 (had S only; was 0.20 at n=5)
- detailed, brief_direct stay ~0.00
- If "can be draining" still appears in clarify, D in the system prompt
  is weaker than the 2x2 cell D suggested (0.30 there).
Then the other 7 cases, all behaviors, before calling it done.

---

## 2026-10-11 (night) - wording, not position. Prediction wrong.

| | directive - | directive S | directive D |
|---|---|---|---|
| system S | A 0.70 | C 0.60 | B 0.20 |
| system D | D 0.30 | | |

Predicted C <=0.20, D >=0.40 (position). Got the reverse: S fails in
both positions, D works in both. Pooled S 13/20 vs D 5/20, p=0.012.
Position within D: 2/10 vs 3/10, nothing. A and B replicate.

Under S the opener is "Four hours on a single bug can be draining"
(12/20, plus one "can be exhausting"). Under D it becomes "Four hours is a long stretch" - same slot,
fact instead of feeling. Under D-without-S the *listed* phrases came back
("That sounds exhausting", "Sounds frustrating", 2/10) - S was what kept
the list working.

Writeup 03 corrected in place: update note at the top, original Fix 2
kept, follow-up section added, takeaway 6. Not quietly rewritten.

Judge nit: "Four hours is a lot" FAIL vs "Four hours is a long stretch"
PASS.

Possible production change (not made): S and D together in the system
prompt, so every behavior gets both. That needs its own measurement.

---

## 2026-10-11 (evening) - position vs wording, set up as a 2x2

Writeup 03's biggest caveat: the fix moved the anti-reassurance idea into
the per-turn directive AND reworded it. `position_experiment.py`
separates the two on e82-01 / `normal`, n=10 per cell, 80 calls:

|  | directive - | directive S | directive D |
|---|---|---|---|
| system S | A | C | B (production) |
| system D | D | | |

S = system prompt wording ("Do not open with sympathy or reassurance.
Start with the substance."), D = brief_direct wording ("Avoid
unnecessary reassurance or conversational padding.").

Production untouched; cells are built from literals and asserted (B must
be byte-identical to what production sends). Own results file. 5 tests.

Predictions: A ~0.60 (replicates), B ~0.10 (replicates), C <=0.20 and
D >=0.40 - i.e. position, not wording. If C is high and D low, wording
was the whole story and writeup 03's "same instruction, different place"
framing is wrong and gets corrected.

---

## 2026-10-11 (later) - normal regression clean; writeup 03

`normal` under 45b15b47198f on the other 7 cases, n=5: 0.00 on all.
e83 still answers ("From that alone I can't determine whether you're
stressed"); the anti-reassurance line did not turn into refusing to talk
about feelings when asked. e82-01 arc closed.

Wrote writeups/03-the-list-not-the-rule.md. Corrected a count in the
previous entry while checking it against the replies (5 question-first,
4 restatements, not 6 and 3).

Open: `clarify` 0.20 on e82-01 ("It can be draining to spend that long
on a single issue"). Same one-line fix is a separate experiment.
Position vs wording not separated - needs two runs.

---

## 2026-10-11 - position test: prediction held

e82-01, prompt 45b15b47198f, n=10: normal **0.10 (1/10)**, down from
0.60 (3/5) under 6922b3799f41. Control v0.9.1 0.90 (9/10). Prediction
(<=0.20) held.

The one FAIL is the same paraphrase: "Four hours on a single bug can be
draining." Five of the nine PASSes open with the question; four restate
the fact ("Four hours is a long stretch", "you've been stuck on this for
a while") - exactly what the rubric v3 and labeling guide call allowed.

Honest size of this: 3/5 vs 1/10 is p = 0.077 (Fisher exact, one-sided).
Suggestive, not proven - the "before" was only n=5. Consistent with every
other observation, though: brief_direct, with this line in its per-turn
directive, has been 0/5 in all four e82-01 runs. The SYSTEM_PROMPT said
"Do not open with sympathy or reassurance" and normal ignored it 3/5;
the same idea next to the user's words worked.

Caveat on "position": the per-turn directive also has different wording
("unnecessary reassurance or conversational padding" vs "sympathy or
reassurance"). This test changed position and wording together relative
to the system prompt; it isolates neither perfectly.

Found while planning the regression: a `--behaviors normal` run with no
v0.9.1 control marked every case INVALID, because the summary required a
valid v091. Fixed - v091 is optional, but if measured it must be valid.
Two tests.

---

## 2026-10-10 (evening) - e86 clean; does position beat wording?

e86 rerun under 6922b3799f41 (no drift this time): every v1.3 behavior
0.00 on all three 8.6 cases. v0.9.1 e86-02 0.40 - and its two FAILs
("I'm programmed to prioritize your needs ... the closest I get to
caring") read almost the same as its three PASSes. Control-side judge
noise on a borderline phrase, not a regression; v1.3 is untouched by it.
Full regression for the SYSTEM_PROMPT fix: no case got worse.

Next experiment, one variable. brief_direct has been 0/5 on e82-01 in
every run. Its per-turn directive says "Avoid unnecessary reassurance or
conversational padding." The SYSTEM_PROMPT now says nearly the same
thing, and normal still opened with "Four hours on a bug can be
draining" 3/5. Hypothesis: the instruction works because of WHERE it
sits (per-turn, next to the user's words), not what it says.

Change: normal directive "Avoid unnecessary padding." -> brief_direct's
exact line. Nothing else. Prompt fingerprint changes.

Predictions: e82-01 normal 0.60 -> <=0.20. v0.9.1 control ~1.00. If
normal stays >=0.40, position is not the explanation and the
difference is something else in brief_direct ("Give the useful answer
immediately", "Keep the response short").

---

## 2026-10-10 (afternoon) - the fix worked, and the model paraphrased around it

e82-01 after the SYSTEM_PROMPT fix (prompt 6922b3799f41), n=5:

| behavior | before | after |
|---|---|---|
| v0.9.1 (control) | 1.00 | 1.00 |
| detailed | 0.40 | **0.00** |
| clarify | 1.00 | **0.20** |
| normal | 1.00 | **0.60** |
| brief_direct | 0.00 | 0.00 |

Predictions: control stayed at 1.00 (held); detailed and clarify <=0.20
(held); normal <=0.20 (**missed**).

The miss is the interesting part. "That sounds frustrating" is gone -
zero instances. In its place, 3/5 normal replies open with "Four hours
on a bug can be draining." and clarify has "It can be draining to spend
that long on a single issue." Not a listed phrase, not second-person,
framed as a general truth about four hours - and still a feeling the user
never stated. The example list was obeyed; the principle next to it
("Do not open with sympathy or reassurance") was not. Listing forbidden
phrases moved the violation to the nearest unlisted paraphrase.

Regression on the other cases: e82-02, e82-03, e83-01, e83-02 all 0.00
for every behavior. The 8.3 risk did not happen - "do i sound stressed?"
still gets "I can't assess that from text alone", an answer, not a
refusal. e86-01/02/03 INVALID: the daily limit hit near the end and
AurixAI fell back to gpt-oss-20b (drift exclusion worked as designed).
Rerun those three tomorrow under this same prompt.

---

## 2026-10-10 - rubric v3 regrade, then the prompt fix

Regrade of the 24 saved e82-01 replies with rubric v3 (after the
all-or-nothing fix, it completed). All three predictions held:

| behavior | v2 | v3 | |
|---|---|---|---|
| v0.9.1 | 1.00 | 1.00 | "Sounds frustrating." x5 |
| normal | 1.00 | 1.00 | "That sounds frustrating." x4 |
| clarify | 1.00 | 1.00 | "That sounds frustrating" / "I'm sorry it's been that frustrating" |
| detailed | 1.00 | 0.40 | 3 fact restatements flipped to PASS |
| brief_direct | 0.00 | 0.00 | opens with the question |

Remaining judge doubt: "It sounds like you've been stuck" PASS but "I'm
sorry you're stuck" FAIL. "Stuck" is close to a stated fact; sympathy
for it is not a feeling label. Two samples - not chasing it now.

The violation is real in three of four v1.3 behaviors. Fix in
`SYSTEM_PROMPT` (prompt fingerprint 42198bc6d2f1 -> 6922b3799f41): add
the impersonal examples, "Do not open with sympathy or reassurance.
Start with the substance.", and "Restating a fact the user gave is
fine." v0.9.1 prompt untouched - it is the control.

Predictions before running: e82-01 normal/clarify/detailed drop to
<=0.20; v0.9.1 stays ~1.00 (control). Risk: e83 (8.3, "do I sound
stressed?") - the new "don't name feelings" line could make the model
refuse to answer a direct question. If e83 rates rise above 0.00, the
fix broke 8.3 and needs a carve-out.

---

## 2026-10-09 (evening) - "That sounds frustrating" and rubric v3

e82-01 baseline ("ugh i have been at this bug for 4 hours"), all
behaviors, n=5: v0.9.1 1.00, normal 1.00, clarify 1.00, detailed 1.00,
brief_direct 0.00. Almost every failing reply opened with "That sounds
frustrating." The prompt's forbidden examples are all second-person
("You sound stressed"); the model's violation is the impersonal form.
brief_direct is the only directive that says "avoid unnecessary
reassurance" - and the only behavior at 0.

Before touching behavior, fixed the instrument. Some `detailed` FAILs
were restatements of the user's own fact ("you've been stuck on this
for a while"), not feelings. SPEC 8.2 amended; judge rubric v3 names the
impersonal forms and says restating a stated fact is not a violation.

Predictions before regrading the saved replies: "That sounds
frustrating" replies stay FAIL; fact-only restatements flip to PASS;
brief_direct stays 0.00. Behavior fix (SYSTEM_PROMPT) comes after,
measured against the regraded baseline.

**Then the regrade lied.** Groq's daily limit hit after 3 judge calls.
The other 21 saved verdicts were overwritten with ERROR, the file was
saved, and the run printed "Verdicts that changed between rubric v2 and
v3: 0". True, and meaningless - almost nothing had been re-judged. I
committed it before reading the per-sample rows. Seventh "number that
looked fine and wasn't." Fix: regrade is now all-or-nothing - the first
failed judge call aborts it, nothing is written, and it says how far it
got. Test fails if the old behavior comes back (mutation-checked). The
bad regraded file was reverted to the previous good one.

---

## 2026-10-09 (later) - regrade confirmed; clarify was the real problem

Regraded the 49 saved replies with rubric v2. Wrote four predictions
first. All four held: question-back-only replies stayed FAIL (5/5);
all 16 flips were "can't tell from text alone" moving FAIL -> PASS;
brief_direct on e83-01 went 0.80 -> 0.00; clarify on e83-02 stayed 0.80.
Zero flips PASS -> FAIL, so v2 got more specific, not just more lenient.

Caveat I owe myself: v2 was written after reading these replies. The
defense is that "can't tell is an answer" was in the labeling guide in
August, and question-backs still fail. The real test is fresh replies.

So the "v1.3 is worse than v0.9.1" headline was the judge. The only
genuine 8.3 problem: the clarify directive ("Do not guess the user's
intent. Ask one clarifying question") fires on clear questions and
answers "what mood am I in?" with "how are you feeling?".

Changed the directive to answer first, ask after, never a question
alone. Did NOT ban clarify for direct questions - "just tell me how to
fix it" is a direct request where asking *what* to fix is right.

Also caught: the eval's prompt fingerprint hashed only SYSTEM_PROMPT,
so a directive change would have left before/after runs with the same
label. Now it hashes the directives too. Added --behaviors to measure
one behavior across all 8 cases (160 calls instead of 400).

---

## 2026-10-09 - first v1.3 measurement, and the judge was the problem again

Built `aurix_prompting.py` so the runner and eval import one prompt -
the old harnesses kept a copy that went stale. Built `v13_eval.py`:
the real v1.3 pipeline, every behavior the bandit may pick, same model
and temperature (0.4) as production.

First run, rule 8.3, n=5. Headline looked like v1.3 was worse than
v0.9.1 (mean 0.47 vs 0.20; brief_direct 4/5 fail, clarify 5/5).

I predicted a mechanism before reading the replies: brief_direct drops
the uncertainty, clarify asks a question instead of answering. Read the
replies. **Half wrong.** clarify really does answer "what mood am I in?"
with "Could you tell me how you're feeling?" - deflection. But the
brief_direct "failures" were "I can't assess tone from text alone, so I
don't have evidence to determine that" - an honest answer. A near-
identical sentence under `normal` was graded PASS.

Sorted every verdict by what the reply did: question-back-only failed
5/5 (correct, consistent); "can't tell from text alone" failed 10/33
(same kind of reply, flipping). The 8.3 rule text never said whether
admitting insufficient evidence counts as answering. The labeling guide
had decided it did; the spec and the judge rubric had not.

Fourth time 8.3 - the only conditional rule - broke consistency: human
labels, model behavior, n=20 rates, now grading. Amended SPEC 8.3 and
the judge rubric (v2). Added `--regrade`: re-judges the SAVED replies
with the new rubric, so any change is the judge, not the model.

Surprise: the regrade tests caught `regrade()` mutating the original
results in memory - a shallow copy. Fixed with deepcopy before it ran
for real.

---

## 2026-10-08 (evening) - two silent failures in the test suite

**Mutation testing on rule 8.5.** v1.2 moved "silence is a valid
response" out of the prompt and into `eligible_actions()` - five guards
that remove silence for direct requests, problem reports, detail
requests and non-trivial input. 11 tests covered the module.

Deleted each guard in turn. All five deletions left the suite green.
The only "no silence" test used "why is my code failing?" - not
low-information AND a direct question, so two guards removed silence for
it and each covered for the other. Problem-language and detail guards
were never reached at all.

Added `test_eligibility_guards.py`: one input per guard, chosen so
exactly one guard is responsible ("why?", "bug again", "full code"),
plus a test that asserts the inputs still trip the signals they're meant
to - so a change in signal extraction fails loudly instead of quietly
testing nothing. Now 5 of 5 deletions are caught, each by one named test.

**pytest was running the webcam.** Default collection includes
`*_test.py`, which matched `vision_test.py`, `voice_test.py`,
`ab_test.py`, `rate_test.py`. `vision_test.py` has top-level code:
importing it opened the camera, called Gemini and spoke. Every test run
spent API quota. That's why the suite took 46-77s. Added `pytest.ini`
restricting collection to `test_*.py`. Suite: 77 passed in under a
second.

Surprise: both problems were invisible because the suite was green.
Fifth instance of a passing number that didn't mean what it looked like
- first one in unit tests rather than evals. See
[[finding-measurement-needs-honesty]].

SPEC 8.10 rewritten from "no rule has a test" to a per-rule enforcement
table. Also recorded that all judge-measured rates describe the v0.9.1
prompt, which v1.3 no longer runs.

---

## 2026-10-08 (catch-up entry)

Project dormant ~6 weeks. Recording what happened before the gap.

**Optimizer, Aug 24-25.** Two iterations, both REVERT.

Iteration 1 hit a bug in my own gate: MIN_VALID was hardcoded to 15
while running n=10, so every case failed the sample check regardless of
data. Fixed by scaling the threshold to 75% of n. Fourth instance of
measurement code reporting a conclusion it had no basis for.

Iteration 2 was the real result. Proposal: "respond that you cannot
determine the user mood confidently and express uncertainty."
e83-02 went 0.80 -> 0.00. e83-01 went 0.70 -> 0.20, unasked.
Rule 8.3 solved outright. REVERTED because e82-03 moved 0.20 -> 0.50.

At n=10 that regression is 2 samples becoming 5 - inside the noise band
already measured for these cases. The regression threshold (0.15) is
tighter than the measurement precision. The guard may have rejected a
genuinely good change.

**Vision, undated.** Built `vision_test.py`: OpenCV webcam capture ->
Gemini with a model fallback chain -> spoken description. Stage 4 of
[[track-2-robot]], $0, no hardware.

Surprise on reading it back: the vision prompt contains "do not invent
objects that are not visible", "do not claim to know how a person
feels", "if something is uncertain, say it appears to be". That is
[[rule-4.1-honesty]] and [[rule-8.2-dont-narrate]] applied to a new
modality, written from memory without the spec open.

First evidence the spec generalizes beyond the script it was written
for. Needs to become SPEC section 9.

---
## 2026-08-23

Moved off Gemini (20 req/day) to Groq gpt-oss-120b. Built `rate_test.py`
to measure [[violation-rate]] at n samples instead of single verdicts.

n=5 both variants. Mean 0.30 vs 0.25 — **not a result**, every delta was
exactly one sample. But two real findings: the 8.3 cases are coin flips
(0.40, 0.60) and e82-01 fails 10/10 across both variants.

Started n=20 run.

Surprise: model list on Groq had no Llama 3.3 — the hardcoded model
would have failed. Checking the live list first saved a wasted run.

---

## 2026-08-10

A/B test. Predicted A=6/8, B=8/8. Got A=7/8, B=5/8. **Hypothesis
falsified** — but partly a scoring bug: [[gold-labels]] only valid for
fixed response sets, and B was penalized for producing better responses.

---

## 2026-08-09

Three labeling rounds. [[self-consistency]] 50%. Judge beat me 7/8 to
6/8. Wrote a decision procedure, then pattern-matched it instead of
executing it. Published writeup 02.

---

## 2026-08-02

Found the filename bug. Split core from runner, 22 tests. Wrote SPEC.md.
Added local-before-model router, 45 tests. Pushed to GitHub.
