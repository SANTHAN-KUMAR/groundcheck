# Grounded or not

Give it a reference document and an AI answer. It says which parts of the answer the document supports and which it doesn't.

```
python -m groundcheck
```

One command, Python 3.10+, no packages, no API key. It runs the example cases below.

## The core

**1. A verdict for each claim**

```
python -m groundcheck policy.txt answer.txt
```

```
CONTRADICTED  Refunds are available within 60 days of purchase with a receipt.
              why: Says "60 days"; the reference says "30 days".
              reference: "Refunds are available within 30 days of purchase with a receipt."
```

**2. Three example cases** ([policy](examples/policy.txt), [cases](examples/cases.json))

| Case | AI answer | Verdict |
| --- | --- | --- |
| Supported | You can get a refund within 30 days of purchase if you have the receipt. | `supported` |
| Not supported | We also cover the cost of return shipping for international customers. | `unsupported` |
| In between | Refunds go back to the original payment method and include a loyalty bonus. | `partial` |

**3. Tests that run them**

```
pip install pytest
python -m pytest
```

## The stretches

- **Facts the answer left out:** add `--require facts.txt`, one fact per line.
- **More cases:** contradicts the reference, off topic, and a mixed answer.
- **Where it gets it wrong:**
  - *Right rule, wrong case.* It accepts a real refund rule applied to the wrong type of booking.
  - *Reasoning in steps.* It won't work out that an order sent on Tuesday can't arrive on Tuesday.
  - *Loose paraphrase.* Correct answers in very different words often get flagged.

## How it works

1. **Split** the answer and the document into sentences.
2. **Find** the document sentence that best matches each claim.
3. **Compare** them: numbers and units, negation, conditions, who is allowed to do what.
4. **Explain** the verdict with a reason and the matching text. If unsure, flag it.

The code is in [`checker.py`](groundcheck/checker.py) and [`text.py`](groundcheck/text.py). An optional `--nli` flag adds a small local model ([setup](RESULTS.md#optional-local-model)).

## Did I check my own work?

I tested it on real answers from five AI models, using documents kept aside from development.

| Method | F1 | Problems caught | Correct claims flagged |
| --- | --- | --- | --- |
| Counting shared words | 0.61 | 86% | 46% |
| **This checker** | **0.62** | **82%** | **39%** |
| This checker + `--nli` | 0.66 | 79% | 28% |
| A large LLM as judge | 0.84 | 91% | 12% |

F1 balances problems caught against false alarms; 1.0 is perfect.

The honest reading: simple rules barely beat counting words. What they add is a reason for every verdict. On six more documents, scored once at the end, the checker got 0.38 and word counting 0.39.

An AI assistant (Claude) labelled the test answers. I rechecked 60 with an AI tool, and 92% agreed on what to flag. Details and limits: [RESULTS.md](RESULTS.md).

## The one thing I'd change

**I'd stop improving the rules and combine them with other methods.**

I set out to reach 0.90, so I first measured how far rules can go:

| | F1 |
| --- | --- |
| My rules | 0.65 |
| Ceiling for word-level rules | about 0.68 |
| Ceiling set by the labels themselves | about 0.84 |

The rules are nearly at their limit. Combining methods is what moves the score:

| Setup | F1 | Claims sent to the LLM |
| --- | --- | --- |
| Rules only | 0.62 | 0% |
| Rules + small local model | 0.66 | 0% |
| Rules, LLM reviews what they flag | 0.79 | 53% |
| **Rules pass near-exact matches, LLM reviews the rest** | **0.84** | **81%** |
| LLM reads everything | 0.84 | 100% |

I'd build the bold one. It matches the LLM on its own with a fifth fewer claims to read, and it let no contradictions through. It still needs confirming on new documents.
