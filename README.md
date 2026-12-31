# groundcheck

Give it a reference document and an AI answer. It says which parts of the answer the document
supports, which it contradicts, and which it never mentions, with the evidence for each verdict.

```
python -m groundcheck
```

That runs the example cases. It needs Python 3.10 or newer and nothing else: no packages, no API key.

```
CONTRADICTED  Refunds are available within 60 days of purchase with a receipt.
              why: Says "60 days"; the reference says "30 days".
              reference: "Refunds are available within 30 days of purchase with a receipt."
```

To check your own files, save the reference and answer as UTF-8 text. Use one required fact per line
in the optional facts file.

```
python -m groundcheck policy.txt answer.txt
python -m groundcheck policy.txt answer.txt --question "Can I get a refund?" --require facts.txt --json
```

`--require` lists facts the answer must include and reports any it leaves out.

## Verdicts

| Verdict | Meaning |
| --- | --- |
| `supported` | The document says this. |
| `partial` | Related text was found, but the claim adds, drops or overstates something. |
| `contradicted` | The document says otherwise. |
| `unsupported` | Nothing in the document is about this. |

When the checker is unsure it flags the claim. A false alarm costs someone a quick look; a false
"supported" puts an invented policy in front of a customer.

## How it works

1. **Split** the answer into sentences, and the document into sentences that remember their heading or table header (`groundcheck/text.py`).
2. **Find** the document sentences that share the claim's most distinctive words.
3. **Compare** quantities, negation, roles and conditions. Matching phrases in one passage give extra evidence for a paraphrase. The checker treats “five working days” and “5 business days” alike and flags “5 calendar days” (`groundcheck/checker.py`).
4. **Optionally** let a small local language model clear a flag that was raised only because the wording differs. It cannot override a number or polarity conflict detected by the rules (`groundcheck/semantic.py`).

Step 4 is off by default. To use it (about 130 MB of downloads, runs on the CPU):

```
pip install -r requirements-nli.txt
python research/fetch_models.py nli-xsmall
python -m groundcheck policy.txt answer.txt --nli
```

## Tests

```
pip install pytest
python -m pytest
```

The tests run the example cases in `examples/cases.json` (supported, not supported, in between,
contradicting, off topic, mixed). Regression tests also cover negation, misleading questions, false claims of silence and evidence selection.
Paired tests check that a paraphrase passes and a similar sentence with a changed fact gets flagged.

## Evaluation

The checker was tested on answers that five AI models wrote about 22 documents.

| Test | F1 | Problems caught | Correct sentences flagged |
| --- | --- | --- | --- |
| Held-out documents, 491 sentences | 0.62 | 82% | 39% |
| Six new documents, 272 sentences, scored once at the end | 0.38 | 69% | 43% |

F1 combines how many problems are caught with how many flags are right. The second score is lower partly
because only two fairly reliable models wrote those answers, so there were few problems to find; on the
held-out documents the same two models gave 0.44. The rules were also revised after the first test was scored,
which is why the second one exists. **On both tests the rules score about the same as counting
shared words** (0.61 and 0.39), with fewer false alarms and a reason for each verdict.

The labels were assigned by an AI assistant (Claude). I relabelled a blind sample of 60 with the help of an
AI tool, and 92% agreed on whether to flag. [RESULTS.md](RESULTS.md) has the full study and its limits.

## Where it gets it wrong

- **One verdict per sentence.** A sentence with several claims can get a single mixed verdict.
- **Missing information.** The checker can miss a topic described using different words.
- **Right rule, wrong case.** "Your 8-room booking is refundable until 6 pm two days before" quotes a real rule, but group bookings have different terms.
- **Several steps of reasoning.** An order sent on Tuesday with next-day delivery cannot arrive on Tuesday. The checker does not work that out.
- **Loose paraphrase.** Correct sentences in very different words are often flagged as `partial`.
- **English only**, and mostly tested on policies and technical documents.

## One thing I would change

**I would stop making the rules smarter and combine them with the other methods.**

I first wanted to push the rules past an F1 of 0.90. Before writing more of them, I measured how far
rules could go at all:

| Ceiling | F1 |
| --- | --- |
| The rules today | 0.65 |
| The best a trained model could do with the same word-level clues | 0.68 |
| A second labelling scored against the original labels | 0.84 |

The rules are already within about 0.03 of what matching words, numbers and negation can give. Comparing
structured facts (who, action, condition, amount) added nothing. And since two careful labellings only
reach 0.84 against each other, 0.90 would mean fitting the labels, not getting better at the job.

So the way up is to use each method for what it is good at. On the held-out test documents:

| Setup | F1 | Share the LLM reads | Contradictions passed |
| --- | --- | --- | --- |
| Rules | 0.62 | none | 4 of 22 |
| Rules, then the small local model clears false alarms | 0.66 | none | 5 of 22 |
| Rules, then an LLM reviews every flag | 0.79 | 53% | 4 of 22 |
| Rules approve only near-exact matches, the LLM reviews the rest | 0.84 | 81% | 0 of 22 |
| The LLM reads everything | 0.84 | 100% | 0 of 22 |

I would build the fourth one: rules for what they can settle for free and explain exactly, and an LLM for
the rest. It matches the LLM alone but does not beat it, so the gain is cost and explanations. The next
real step up would be a small entailment model fine-tuned on the main failure, a true rule applied to the
wrong case. That part is not built yet. The numbers come from `python research/ceiling.py`.
