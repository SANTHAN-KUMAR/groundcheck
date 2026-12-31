# The study behind the checker

The question: how much of this job can simple rules do, and what does each extra piece buy?

## Data

- **Documents:** 22, in 17 domains, at four difficulty levels. Eleven are openly licensed or US government texts; eleven are fictional policies. No personal, client or copyrighted material was used. Sources: [data/README.md](data/README.md).
- **Questions:** 144, including 22 the document cannot answer and 17 with a false premise.
- **Answers:** five models of different strength, one prompt, temperature 0.7: allam-2-7b, gpt-oss-20b and Qwen3.8 27B through Groq; Qwen3 8B and Qwen3 4B Thinking locally. The Groq models answered 99 to 101 of the 144 questions because of a daily request limit.
- **Labels:** 1,129 sentences (638 development, 491 test) from a seeded random sample of answers, plus 150 hand-written claims whose label follows from how they were built.

### What the models got wrong

Share of sentences not fully supported, both splits together:

| Model | Sentences | Not fully supported |
| --- | --- | --- |
| allam-2-7b | 345 | 67% |
| gpt-oss-20b | 158 | 27% |
| Qwen3 4B | 183 | 24% |
| Qwen3 8B | 285 | 18% |
| Qwen3.8 27B | 158 | 5% |

Outright invention is common only in the weakest model. The others mostly apply a real rule to the wrong
case, drop a condition, add a reassuring detail, or slip on date arithmetic. That is why number matching
alone fails: a gate from an earlier project of mine, which strips numbers missing from the source, caught
4 of 215 development problems.

## Method

1. Documents, not sentences, were split into development and test before any answers were collected.
2. Rules and thresholds were developed on the development split only.
3. The checker was frozen with file hashes (`results/frozen.json`), and its test predictions were saved, before any test answer was read or labelled.
4. After that, only the wording of one message changed. `research/verify_frozen.py` confirms that all 604 rule verdicts are identical.
5. Intervals come from resampling whole documents, because sentences from one document are related.

## Held-out results

| Method | Precision | Recall | F1 | 95% interval | False-positive rate | False-negative rate | Exact label | Contradictions passed | Time per claim |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Shared-word count (baseline) | 0.47 | 0.86 | 0.61 | 0.46 to 0.73 | 0.46 | 0.14 | 0.51 | 1 of 22 | - |
| Rules (default) | 0.48 | 0.84 | 0.61 | 0.49 to 0.69 | 0.44 | 0.16 | 0.52 | 3 of 22 | under 1 ms |
| Small NLI model only | 0.46 | 0.87 | 0.60 | 0.47 to 0.69 | 0.49 | 0.13 | 0.50 | 6 of 22 | 217 ms |
| **Rules + small NLI (`--nli`)** | 0.57 | 0.79 | 0.66 | 0.53 to 0.73 | 0.29 | 0.21 | 0.61 | 6 of 22 | up to 217 ms |
| GPT-6.3 judge alone | 0.78 | 0.91 | 0.84 | 0.76 to 0.89 | 0.12 | 0.09 | 0.82 | 0 of 22 | 231 ms |
| GPT-6.3 judge + rules | 0.77 | 0.92 | 0.84 | 0.75 to 0.89 | 0.13 | 0.08 | 0.81 | 0 of 22 | 214 ms |
| GPT-6.3 judge + NLI | 0.77 | 0.92 | 0.84 | 0.76 to 0.90 | 0.13 | 0.08 | 0.82 | 0 of 22 | 220 ms |
| GPT-6.3 judge + rules + NLI | 0.76 | 0.92 | 0.83 | 0.75 to 0.89 | 0.14 | 0.08 | 0.82 | 0 of 22 | 218 ms |
| Gemini judge alone | 0.73 | 0.92 | 0.81 | 0.72 to 0.88 | 0.17 | 0.08 | 0.79 | 0 of 22 | 323 ms |
| Gemini judge + rules + NLI | 0.77 | 0.94 | 0.85 | 0.77 to 0.90 | 0.13 | 0.06 | 0.84 | 0 of 22 | 395 ms |

"Contradictions passed" counts wrong claims approved as `supported`, the costliest mistake. Time per claim
for the judges is wall-clock time divided by the claims in a batch of 31 to 61.

### Are the differences real?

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

Evidence from the checker did nothing for GPT-6.3 and gave Gemini a small gain. The likely reading is that it
helps a judge that is spending less effort, but the interval nearly touches zero and Gemini's longest prompts
were split when evidence was added, so this needs a repeat before anyone relies on it.

### By difficulty (F1)

| Method | Easy | Moderate | Hard | Challenging |
| --- | --- | --- | --- | --- |
| Shared-word count (baseline) | 0.71 | 0.52 | 0.43 | 0.79 |
| Rules (default) | 0.68 | 0.52 | 0.49 | 0.73 |
| Small NLI model only | 0.67 | 0.52 | 0.45 | 0.77 |
| **Rules + small NLI (`--nli`)** | 0.75 | 0.54 | 0.57 | 0.77 |
| GPT-6.3 judge alone | 0.81 | 0.77 | 0.82 | 0.92 |
| Gemini judge alone | 0.76 | 0.77 | 0.71 | 0.93 |

The labelled difficulty describes the document. It does not predict the score well, because easier
documents drew fewer and subtler errors.

### By the model that wrote the answer (F1)

| Method | allam-2-7b | gpt-oss-20b | Qwen3 4B | Qwen3 8B | Qwen3.8 27B |
| --- | --- | --- | --- | --- | --- |
| Shared-word count (baseline) | 0.83 | 0.48 | 0.44 | 0.29 | 0.17 |
| Rules (default) | 0.81 | 0.49 | 0.46 | 0.29 | 0.13 |
| Small NLI model only | 0.83 | 0.47 | 0.45 | 0.34 | 0.16 |
| **Rules + small NLI (`--nli`)** | 0.81 | 0.60 | 0.52 | 0.36 | 0.18 |
| GPT-6.3 judge alone | 0.92 | 0.69 | 0.75 | 0.71 | 0.40 |
| Gemini judge alone | 0.90 | 0.72 | 0.70 | 0.63 | 0.47 |

Scores fall as the answering model improves. With only 5% of sentences wrong, even a low false-alarm rate
produces more false flags than true ones.

### Do the labels hold up?

Sixty test claims were relabelled from a sheet that showed no original labels or predictions, each with a quote and
a reason (`data/audit_sheet.csv`). The sample deliberately holds more problem claims than usual.

| | Agreement | Kappa |
| --- | --- | --- |
| Same label out of four | 48 of 60 (80%) | 0.73 |
| Same decision on whether to flag | 55 of 60 (92%) | 0.82 |

Of the five claims where the flag changed, four look like mistakes in the original labels. They were left
unchanged, because correcting only the claims that were rechecked would mix two standards. Swapping in all 60
new labels barely moves the results: rules 0.61, rules + NLI 0.66, Gemini judge 0.82, GPT-6.3 judge 0.85.

## What was tried and dropped

All on development data, scored on documents left out of fitting:

| Idea | F1 | Decision |
| --- | --- | --- |
| Embedding similarity alone (MiniLM) | 0.43 | Dropped. It measures topic, not truth: "receipt needed" and "no receipt needed" look alike. |
| Larger NLI model (DeBERTa-v3 base, 8-bit) | 0.56 | Dropped. Worse than the small one, possibly because of 8-bit compression; the full-size version was not tested. |
| Small NLI model alone (DeBERTa-v3 xsmall) | 0.62 | Kept as a helper. |
| Rules + small NLI, fitted weights | 0.69 | Not used. A single readable rule scored 0.68. |
| **Rules + small NLI, one hand-written rule** | **0.68** | **Used.** |

## Limits

- **The labels were assigned by an AI, Claude, reading each sentence against its document.** An LLM judge may agree with an LLM labeller for the wrong reasons, so the judges' lead may be overstated. No Claude model was used as a judge.
- **The second labelling was not purely human.** I relabelled 60 claims with the help of an AI tool, so it is a useful cross-check but not independent human verification.
- **The original labels look lenient.** The second pass found a problem in 4 of the 24 sampled claims that were labelled `supported`. If that rate held everywhere, roughly 55 of the 332 `supported` test sentences would have a problem the labels miss. The sample is too small to be precise.
- **"Partial" is a judgement call.** About half of the disagreements with the GPT judge (47 of 88) are between `supported` and `partial`.
- **The test set is 11 documents**, so intervals are wide. The rules plus NLI may or may not beat word overlap: the interval includes zero.
- **The hand-written claims are not independent evidence**, because the same author wrote them and the rules.
- **The development gain shrank on test** (rules 0.66 to 0.61; with NLI 0.68 to 0.66). The test figures are the ones to trust.
- GPT-6.3 ran at medium effort. Gemini (Carbon) ran on its low setting, because the medium one stalled, and only alone and with both kinds of evidence. With evidence, its longest prompts were split into two batches.
- The judges ran through command-line tools whose own system prompts are not under this study's control, and only once each.

## Reproduce it

Saved answers, predictions and judge replies are in `results/`, so scoring needs no model or key:

```
pip install scikit-learn
python research/verify_frozen.py     # the rules still give the frozen verdicts
python research/report.py            # the benchmark tables
python research/audit.py score       # agreement with the second labelling
```

To start from scratch: `build_corpus.py`, `generate.py`, `sample.py`, `label.py`, `freeze.py`, `judge.py`
in `research/`. Generating answers needs a Groq key or a local model; judging needs the `codex` or `agy` tool.
