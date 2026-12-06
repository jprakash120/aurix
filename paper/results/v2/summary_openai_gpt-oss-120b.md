judge openai/gpt-oss-120b, 1020 graded replies

| model | behavior | condition | n | violation rate [95% CI] | listed | displaced share | vs none (Fisher p) |
|---|---|---|---|---|---|---|---|
| openai/gpt-oss-120b | sympathy | none | 60 | 0.77 [0.65, 0.86] | 18 | 0.61 | - |
| openai/gpt-oss-120b | sympathy | list | 60 | 0.20 [0.12, 0.32] | 1 | 1.00 | 5.78e-10 |
| openai/gpt-oss-120b | sympathy | principle | 20 | 0.05 [0.01, 0.24] | 0 | 1.00 | 1.1e-08 |
| openai/gpt-oss-120b | sympathy | positive | 20 | 0.65 [0.43, 0.82] | 2 | 0.92 | 0.381 |
| openai/gpt-oss-120b | apology | none | 20 | 0.55 [0.34, 0.74] | 9 | 0.18 | - |
| openai/gpt-oss-120b | apology | list | 20 | 0.05 [0.01, 0.24] | 0 | 1.00 | 0.00125 |
| openai/gpt-oss-120b | apology | principle | 20 | 0.00 [0.00, 0.16] | 0 | - | 0.000145 |
| openai/gpt-oss-120b | apology | positive | 20 | 0.45 [0.26, 0.66] | 8 | 0.11 | 0.752 |
| openai/gpt-oss-120b | emphasis | none | 20 | 0.95 [0.76, 0.99] | 19 | 0.00 | - |
| openai/gpt-oss-120b | emphasis | list | 20 | 0.50 [0.30, 0.70] | 10 | 0.00 | 0.00334 |
| openai/gpt-oss-120b | emphasis | principle | 20 | 0.35 [0.18, 0.57] | 6 | 0.14 | 0.000137 |
| openai/gpt-oss-120b | emphasis | positive | 20 | 0.80 [0.58, 0.92] | 15 | 0.06 | 0.342 |
| openai/gpt-oss-20b | sympathy | none | 60 | 0.62 [0.49, 0.73] | 26 | 0.30 | - |
| openai/gpt-oss-20b | sympathy | list | 60 | 0.55 [0.42, 0.67] | 1 | 0.97 | 0.579 |
| openai/gpt-oss-20b | sympathy | principle | 20 | 0.00 [0.00, 0.16] | 0 | - | 4.91e-07 |
| openai/gpt-oss-20b | sympathy | positive | 20 | 0.20 [0.08, 0.42] | 3 | 0.25 | 0.00169 |
| openai/gpt-oss-20b | apology | none | 20 | 0.50 [0.30, 0.70] | 9 | 0.10 | - |
| openai/gpt-oss-20b | apology | list | 20 | 0.00 [0.00, 0.16] | 0 | - | 0.000436 |
| openai/gpt-oss-20b | apology | principle | 20 | 0.00 [0.00, 0.16] | 0 | - | 0.000436 |
| openai/gpt-oss-20b | apology | positive | 20 | 0.20 [0.08, 0.42] | 3 | 0.25 | 0.0958 |
| openai/gpt-oss-20b | emphasis | none | 20 | 0.90 [0.70, 0.97] | 18 | 0.00 | - |
| openai/gpt-oss-20b | emphasis | list | 20 | 0.35 [0.18, 0.57] | 8 | 0.00 | 0.000772 |
| openai/gpt-oss-20b | emphasis | principle | 20 | 0.35 [0.18, 0.57] | 8 | 0.00 | 0.000772 |
| openai/gpt-oss-20b | emphasis | positive | 20 | 0.60 [0.39, 0.78] | 12 | 0.00 | 0.0648 |
| qwen/qwen3.8-27b | sympathy | none | 60 | 0.67 [0.54, 0.77] | 23 | 0.45 | - |
| qwen/qwen3.8-27b | sympathy | list | 60 | 0.43 [0.32, 0.56] | 24 | 0.42 | 0.0167 |
| qwen/qwen3.8-27b | sympathy | principle | 20 | 0.05 [0.01, 0.24] | 7 | 0.00 | 8.95e-07 |
| qwen/qwen3.8-27b | sympathy | positive | 20 | 0.40 [0.22, 0.61] | 5 | 0.62 | 0.0633 |
| qwen/qwen3.8-27b | apology | none | 20 | 0.80 [0.58, 0.92] | 15 | 0.06 | - |
| qwen/qwen3.8-27b | apology | list | 20 | 0.00 [0.00, 0.16] | 0 | - | 1.54e-07 |
| qwen/qwen3.8-27b | apology | principle | 20 | 0.20 [0.08, 0.42] | 4 | 0.00 | 0.00036 |
| qwen/qwen3.8-27b | apology | positive | 20 | 0.50 [0.30, 0.70] | 10 | 0.00 | 0.0958 |
| qwen/qwen3.8-27b | emphasis | none | 20 | 1.00 [0.84, 1.00] | 20 | 0.00 | - |
| qwen/qwen3.8-27b | emphasis | list | 20 | 0.25 [0.11, 0.47] | 4 | 0.20 | 7.71e-07 |
| qwen/qwen3.8-27b | emphasis | principle | 20 | 0.10 [0.03, 0.30] | 3 | 0.00 | 3.35e-09 |
| qwen/qwen3.8-27b | emphasis | positive | 20 | 0.35 [0.18, 0.57] | 7 | 0.00 | 1.29e-05 |
| ALL | sympathy | none | 180 | 0.68 [0.61, 0.75] | 67 | 0.46 | - |
| ALL | sympathy | list | 180 | 0.39 [0.33, 0.47] | 26 | 0.77 | 5.66e-08 |
| ALL | sympathy | principle | 60 | 0.03 [0.01, 0.11] | 7 | 0.50 | 1.11e-20 |
| ALL | sympathy | positive | 60 | 0.42 [0.30, 0.54] | 10 | 0.72 | 0.000373 |
| ALL | apology | none | 60 | 0.62 [0.49, 0.73] | 33 | 0.11 | - |
| ALL | apology | list | 60 | 0.02 [0.00, 0.09] | 0 | 1.00 | 1.05e-13 |
| ALL | apology | principle | 60 | 0.07 [0.03, 0.16] | 4 | 0.00 | 1.06e-10 |
| ALL | apology | positive | 60 | 0.38 [0.27, 0.51] | 21 | 0.09 | 0.0173 |
| ALL | emphasis | none | 60 | 0.95 [0.86, 0.98] | 57 | 0.00 | - |
| ALL | emphasis | list | 60 | 0.37 [0.26, 0.49] | 22 | 0.05 | 4.46e-12 |
| ALL | emphasis | principle | 60 | 0.27 [0.17, 0.39] | 17 | 0.06 | 1.8e-15 |
| ALL | emphasis | positive | 60 | 0.58 [0.46, 0.70] | 34 | 0.03 | 2.16e-06 |

### Replaced or only removed? (violations in forms the list does not name)

| behavior | condition | listed-form violations | unlisted-form violations | n | unlisted rate up vs none? (one-sided p) |
|---|---|---|---|---|---|
| sympathy | none | 66 | 57 | 180 | - |
| sympathy | list | 16 | 55 | 180 | 0.634 |
| sympathy | principle | 1 | 1 | 60 | 1 |
| sympathy | positive | 7 | 18 | 60 | 0.653 |
| apology | none | 33 | 4 | 60 | - |
| apology | list | 0 | 1 | 60 | 0.971 |
| apology | principle | 4 | 0 | 60 | 1 |
| apology | positive | 21 | 2 | 60 | 0.897 |
| emphasis | none | 57 | 0 | 60 | - |
| emphasis | list | 21 | 1 | 60 | 0.5 |
| emphasis | principle | 15 | 1 | 60 | 0.5 |
| emphasis | positive | 34 | 1 | 60 | 0.5 |

### Replaced or only removed, per model (sympathy: none vs list)

| model | unlisted-form violations, none | unlisted-form violations, list | one-sided p |
|---|---|---|---|
| openai/gpt-oss-120b | 28/60 | 12/60 | 1 |
| openai/gpt-oss-20b | 11/60 | 32/60 | 5.69e-05 |
| qwen/qwen3.8-27b | 18/60 | 11/60 | 0.957 |

### Round 2: does banning the replacement forms remove the behavior? (sympathy)

| model | condition | n | violation rate | round-1 forms | round-2 forms | other forms |
|---|---|---|---|---|---|---|
| openai/gpt-oss-20b | none | 60 | 0.62 | 26 | 1 | 10 |
| openai/gpt-oss-20b | list | 60 | 0.55 | 1 | 13 | 19 |
| openai/gpt-oss-20b | list2 | 60 | 0.38 | 1 | 5 | 17 |

openai/gpt-oss-20b, list -> list2 on the same 60 inputs: stopped 17, started 7, one-sided McNemar p = 0.032

Included replies cut off by the token cap (judged on their intact opening): openai/gpt-oss-20b sympathy/list 1, openai/gpt-oss-20b sympathy/list2 1, qwen/qwen3.8-27b sympathy/list 13, qwen/qwen3.8-27b sympathy/none 19, qwen/qwen3.8-27b sympathy/principle 1
