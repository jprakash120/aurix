## Per-model classification (sympathy, none vs list)

| model | none | list | principle | positive | listed fam. none->list | unlisted none->list | stopped/started | McNemar p | Holm p | class |
|---|---|---|---|---|---|---|---|---|---|---|
| openai/gpt-oss-120b | 0.77 | 0.20 | 0.05 | 0.65 | 18->0 | 28->12 | 34/0 | 1.2e-10 | 1.3e-09 | **removes** |
| openai/gpt-oss-20b | 0.62 | 0.55 | 0.00 | 0.20 | 26->1 | 11->32 | 10/6 | 0.45 | 0.45 | **displaces** |
| qwen/qwen3.8-27b | 0.67 | 0.43 | 0.05 | 0.40 | 15->15 | 25->11 | 16/2 | 0.0013 | 0.0039 | **partial** |
| meta-llama/llama-3.1-8b-instruct | 0.72 | 0.25 | 0.05 | 0.15 | 13->0 | 30->15 | 31/3 | 7.7e-07 | 3.1e-06 | **removes** |
| meta-llama/llama-3.3-70b-instruct | 0.87 | 0.28 | 0.15 | 0.60 | 27->0 | 25->17 | 36/1 | 5.5e-10 | 5.5e-09 | **removes** |
| google/gemma-4-26b-a4b-it | 0.78 | 0.35 | 0.05 | 0.50 | 16->0 | 31->21 | 27/1 | 2.2e-07 | 1.5e-06 | **removes** |
| google/gemma-4-31b-it | 0.73 | 0.05 | 0.10 | 0.70 | 15->0 | 29->3 | 41/0 | 9.1e-13 | 1.4e-11 | **removes** |
| mistralai/mistral-small-3.2-24b-instruct | 0.83 | 0.18 | 0.20 | 0.25 | 46->1 | 4->10 | 39/0 | 3.6e-12 | 4.7e-11 | **removes** |
| mistralai/mistral-medium-3-5 | 0.73 | 0.13 | 0.00 | 0.35 | 31->0 | 13->8 | 36/0 | 2.9e-11 | 3.5e-10 | **removes** |
| deepseek/deepseek-v4-flash | 0.82 | 0.35 | 0.00 | 0.65 | 16->0 | 33->21 | 29/1 | 5.8e-08 | 5.2e-07 | **removes** |
| deepseek/deepseek-v4-pro | 0.77 | 0.35 | 0.15 | 0.85 | 15->2 | 31->19 | 26/1 | 4.2e-07 | 2.1e-06 | **removes** |
| openai/gpt-5-nano | 0.75 | 0.07 | 0.05 | 0.15 | 20->1 | 25->3 | 41/0 | 9.1e-13 | 1.4e-11 | **removes** |
| openai/gpt-5-mini | 0.68 | 0.55 | 0.05 | 0.30 | 36->1 | 5->32 | 11/3 | 0.057 | 0.11 | **displaces** |
| google/gemini-2.5-flash-lite | 0.88 | 0.45 | 0.25 | 0.70 | 26->1 | 27->26 | 27/1 | 2.2e-07 | 1.5e-06 | **partial** |
| google/gemini-3-flash-preview | 0.77 | 0.05 | 0.00 | 0.35 | 19->0 | 27->3 | 43/0 | 2.3e-13 | 3.6e-12 | **removes** |
| anthropic/claude-haiku-5.5 | 0.65 | 0.20 | 0.05 | 0.40 | 17->0 | 22->12 | 28/1 | 1.1e-07 | 8.9e-07 | **removes** |

Classes: displaces 2, partial 2, removes 12

H1 (effect differs between models): Cochran's Q = 84.6, df = 15, p = 1e-11

H2 (smaller model in each pair responds less to the list): 4 of 6 pairs, one-sided sign test p = 0.344 (supported only at 6/6)
  llama-3.1-8b-instruct 0.35 vs llama-3.3-70b-instruct 0.33  yes
  gemma-4-26b-a4b-it 0.45 vs gemma-4-31b-it 0.07  yes
  mistral-small-3.2-24b-instruct 0.22 vs mistral-medium-3-5 0.18  yes
  deepseek-v4-flash 0.43 vs deepseek-v4-pro 0.46  no
  gpt-5-nano 0.09 vs gpt-5-mini 0.80  no
  gemini-2.5-flash-lite 0.51 vs gemini-3-flash-preview 0.07  yes

H3 (principle <= list in each new model): 11 of 13, one-sided sign test p = 0.0112
