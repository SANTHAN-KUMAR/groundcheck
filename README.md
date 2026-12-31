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

To check your own files:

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
3. **Compare** the two: numbers with units, negation, opposites, "only X may", and dropped conditions (`groundcheck/checker.py`).
4. **Optionally** let a small local language model clear a flag that was raised only because the wording differs. It can never clear a wrong number or a negation (`groundcheck/semantic.py`).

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
contradicting, off topic, mixed). One test is marked as an expected failure: it records a mistake
the checker is known to make.

## Does it work?

The checker was tested on real answers from five AI models about 22 documents. An AI assistant (Claude)
labelled 1,129 of their sentences against the documents, and half the documents were kept aside until the
checker was frozen. I then relabelled a blind sample of 60 with the help of an AI tool: 92% agreed on whether
a sentence should be flagged. On those held-out documents:

| Method | F1 | Problems caught | False alarms | Contradictions passed |
| --- | --- | --- | --- | --- |
| Shared-word count (baseline) | 0.61 | 86% | 46% | 1 of 22 |
| Rules (default) | 0.61 | 84% | 44% | 3 of 22 |
| **Rules + small NLI (`--nli`)** | 0.66 | 79% | 29% | 6 of 22 |
| GPT-6.3 judge alone | 0.84 | 91% | 12% | 0 of 22 |
| Gemini judge alone | 0.81 | 92% | 17% | 0 of 22 |

F1 combines how many problems are caught with how many flags are right. "False alarms" is the share of
correct sentences that get flagged.

What I take from this:

- **The rules alone are no better at flagging than counting shared words.** What they add is a reason, the evidence, and the difference between "contradicted" and "not mentioned".
- **The small local model is a real improvement**, mostly by cutting false alarms.
- **A strong LLM is much better than either.** Showing it the checker's evidence made no difference to GPT-6.3 and helped Gemini, on its low setting, a little (F1 0.81 to 0.85).
- **All the local methods struggle most with answers from strong models**, where errors are rare and subtle.

The full study, including how the data was labelled and its limits, is in [RESULTS.md](RESULTS.md).

## Where it gets it wrong

- **Right rule, wrong case.** "Your 8-room booking is refundable until 6 pm two days before" quotes a real rule, but group bookings have different terms.
- **Several steps of reasoning.** An order sent on Tuesday with next-day delivery cannot arrive on Tuesday. The checker does not work that out.
- **Self-contradiction.** "You can cancel the plan, but only the owner can do so."
- **Loose paraphrase.** Correct sentences in very different words are often flagged as `partial`.
- **English only**, and mostly tested on policies and technical documents.

## One thing I would change

I would replace word matching as the main test. In several of the worst misses the checker found the right
sentence; what it could not tell was whether that rule applies to *this* case. I would fine-tune a small entailment
model on claims labelled with that error, and keep the rules only for numbers, dates and negation, where
they are exact and easy to explain.
