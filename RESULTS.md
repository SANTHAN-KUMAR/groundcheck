# How the checker was tested

**In short:** rules alone reach F1 0.62, a small local model lifts that to 0.66, and an LLM reaches 0.84. Rules cannot get much further, but combined with an LLM they match it.

## The data

- **22 documents** in 17 domains: 11 open-licence or US government, 11 fictional policies ([sources](data/README.md)).
- **144 questions**, including ones the document can't answer and ones with a false premise.
- **Real answers from five AI models**, from weak to strong.
- **1,129 labelled sentences**: 638 for development, 491 held out. The split is by document.

How often the models' sentences were not fully supported:

| Model | Sentences | Not fully supported |
| --- | --- | --- |
| allam-2-7b | 345 | 67% |
| gpt-oss-20b | 158 | 27% |
| Qwen3 4B | 183 | 24% |
| Qwen3 8B | 285 | 18% |
| Qwen3.8 27B | 158 | 5% |

The stronger models rarely invent facts. They apply a real rule to the wrong case, drop a condition, or add a reassuring detail.

## Held-out results

The first version was frozen, and its verdicts saved, before any held-out answer was labelled.

| Method | Precision | Recall | F1 | 95% interval | False-positive rate | Contradictions passed | Time per claim |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Shared-word count (baseline) | 0.47 | 0.86 | 0.61 | 0.46 to 0.73 | 0.46 | 1 of 22 | - |
| Rules (default) | 0.48 | 0.84 | 0.61 | 0.49 to 0.69 | 0.44 | 3 of 22 | under 1 ms |
| Small NLI model only | 0.46 | 0.87 | 0.60 | 0.47 to 0.69 | 0.49 | 6 of 22 | 217 ms |
| **Rules + small NLI (`--nli`)** | 0.57 | 0.79 | 0.66 | 0.53 to 0.73 | 0.29 | 6 of 22 | up to 217 ms |
| GPT-6.3 judge alone | 0.78 | 0.91 | 0.84 | 0.76 to 0.89 | 0.12 | 0 of 22 | 231 ms |
| GPT-6.3 judge + rules | 0.77 | 0.92 | 0.84 | 0.75 to 0.89 | 0.13 | 0 of 22 | 214 ms |
| GPT-6.3 judge + NLI | 0.77 | 0.92 | 0.84 | 0.76 to 0.90 | 0.13 | 0 of 22 | 220 ms |
| GPT-6.3 judge + rules + NLI | 0.76 | 0.92 | 0.83 | 0.75 to 0.89 | 0.14 | 0 of 22 | 218 ms |
| Gemini judge alone | 0.73 | 0.92 | 0.81 | 0.72 to 0.88 | 0.17 | 0 of 22 | 323 ms |
| Gemini judge + rules + NLI | 0.77 | 0.94 | 0.85 | 0.77 to 0.90 | 0.13 | 0 of 22 | 395 ms |

Which differences are real:

| Comparison | Change in F1 | 95% interval | Likely real? |
| --- | --- | --- | --- |
| Rules (default) vs Shared-word count (baseline) | -0.001 | -0.046 to +0.043 | not shown |
| Rules + small NLI (`--nli`) vs Shared-word count (baseline) | +0.049 | -0.015 to +0.111 | not shown |
| Rules + small NLI (`--nli`) vs Rules (default) | +0.051 | +0.025 to +0.077 | yes |
| GPT-6.3 judge alone vs Rules + small NLI (`--nli`) | +0.179 | +0.111 to +0.270 | yes |
| GPT-6.3 judge + rules vs GPT-6.3 judge alone | -0.001 | -0.031 to +0.025 | not shown |
| GPT-6.3 judge + NLI vs GPT-6.3 judge alone | +0.002 | -0.020 to +0.020 | not shown |
| GPT-6.3 judge + rules + NLI vs GPT-6.3 judge alone | -0.005 | -0.030 to +0.009 | not shown |
| Gemini judge + rules + NLI vs Gemini judge alone | +0.035 | +0.005 to +0.087 | yes |

**Later version.** The rules were then improved using development answers. On the same held-out set they now score 0.62 (was 0.61) and wrongly flag 39% of correct sentences (was 44%). This is the version in the repo.

## The ceiling for rules

| Question | Answer |
| --- | --- |
| How do the current rules score on all 1,129 sentences? | 0.65 |
| How well can a trained model do with the same 34 word-level signals? | 0.65 to 0.68 |
| Does comparing who, action, condition and amount help? | No change (AUC 0.843 with and without) |
| How does the second labelling score against the first? | About 0.84 |

The last row means a score of 0.90 would mostly show that the checker had learned my labels.

## Combining the methods

| Setup | F1 | LLM reads | Problems caught | False alarms | Contradictions passed |
| --- | --- | --- | --- | --- | --- |
| Rules | 0.62 | 0% | 82% | 39% | 4 of 22 |
| Rules, NLI clears soft flags | 0.66 | 0% | 79% | 28% | 5 of 22 |
| + GPT-6.3 reviews what is still flagged | 0.78 | 44% | 72% | 5% | 5 of 22 |
| Rules, GPT-6.3 reviews every flag | 0.79 | 53% | 75% | 7% | 4 of 22 |
| Same, and approvals matching under 90% | 0.83 | 78% | 87% | 10% | 0 of 22 |
| Same, and approvals matching under 100% | 0.84 | 81% | 88% | 11% | 0 of 22 |
| GPT-6.3 reads everything | 0.84 | 100% | 91% | 12% | 0 of 22 |

These setups were designed after the held-out results were known, so they are promising, not proven.

## Six new documents

By then the held-out set had influenced decisions, so I ran one last test: six new documents, 72 new answers, rules fixed first, scored once.

| Method | F1 | 95% interval | Problems caught | False alarms |
| --- | --- | --- | --- | --- |
| Counting shared words | 0.39 | | 90% | 60% |
| Rules | 0.38 | 0.20 to 0.51 | 69% | 43% |
| Rules + small local model | 0.43 | 0.24 to 0.57 | 69% | 34% |

F1 is lower partly because only 18% of these sentences had a problem. For the same two answering models, the rules scored 0.44 on the held-out set.

## What was tried and dropped

| Idea | F1 | Decision |
| --- | --- | --- |
| Embedding similarity alone (MiniLM) | 0.43 | Dropped. It measures topic, not truth: "receipt needed" and "no receipt needed" look alike. |
| Larger NLI model (DeBERTa-v3 base, 8-bit) | 0.56 | Dropped. Worse than the small one, possibly because of 8-bit compression; the full-size version was not tested. |
| Small NLI model alone (DeBERTa-v3 xsmall) | 0.62 | Kept as a helper. |
| Rules + small NLI, fitted weights | 0.69 | Not used. A single readable rule scored 0.68. |
| **Rules + small NLI, one hand-written rule** | **0.68** | **Used.** |

These are development scores.

## Limits

- **An AI assistant (Claude) assigned the labels.** LLM judges may agree with it for the wrong reasons.
- **The second labelling was done with an AI tool**, so it is a cross-check, not independent human verification. It covers 60 claims: 80% got the same label, and 92% the same decision to flag or not.
- **The original labels look lenient.** The recheck found a problem in 4 of 24 sentences labelled `supported`.
- **The test sets are small**, so the intervals are wide.
- **Each LLM judge ran once**, through a command-line tool. Gemini ran on its low setting.

## Optional local model

About 130 MB, runs on the CPU. It can clear a flag raised by different wording, but never a wrong number or a negation.

```
pip install -r requirements-nli.txt
python research/fetch_models.py nli-xsmall
python -m groundcheck policy.txt answer.txt --nli
```

## Reproduce the numbers

No model or key needed; all answers and verdicts are saved in `results/`.

```
pip install numpy scikit-learn
python research/report.py         # held-out results, first version
python research/bench.py test     # held-out results, current rules
python research/ceiling.py        # ceiling and combinations
python research/fresh.py score    # six new documents
python research/audit.py score    # agreement between labellings
```
