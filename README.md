# Grounded or not

Give it a reference document and an AI answer. It tells you which parts of the answer the document supports and which it doesn't.

```
python -m groundcheck
```

That runs the example cases. You need Python 3.10 or newer and nothing else.

To check your own files:

```
python -m groundcheck policy.txt answer.txt
```

Each sentence gets a verdict and a reason:

```
CONTRADICTED  Gift cards can be returned.
              why: One of the two is a negative statement and the other is not.
              reference: "Gift cards cannot be returned or exchanged."
```

## Example cases

| Case | Answer | Verdict |
| --- | --- | --- |
| Supported | You can get a refund within 30 days of purchase if you have the receipt. | supported |
| Not supported | We also cover the cost of return shipping for international customers. | unsupported |
| In between | Refunds go back to the original payment method and include a loyalty bonus. | partial |

There are three more in [examples/cases.json](examples/cases.json): one contradicts the [policy](examples/policy.txt), one is off topic and one is mixed.

## Tests

```
pip install pytest
python -m pytest
```

## How it works

1. It splits the answer and the document into sentences.
2. For each sentence in the answer, it finds the closest sentence in the document by comparing words.
3. It checks the two for different numbers, a "not" in only one of them, missing conditions, and rules about who is allowed to do something.
4. If it can't match a sentence, it flags it.

Most of the code is in [groundcheck/checker.py](groundcheck/checker.py).

It can also report required facts the answer left out:

```
python -m groundcheck policy.txt answer.txt --require facts.txt
```

## Where it gets it wrong

- It can accept a real rule used for the wrong case, like the normal cancellation rule on a group booking.
- It can't reason in steps. If an order ships on Tuesday with next-day delivery, it won't notice that "arrives on Tuesday" is wrong.
- It often flags correct sentences that are worded very differently from the document.

## How I checked it

I asked five AI models questions about 22 documents and tested the checker on their answers. These results are from the 11 documents I kept out of development.

| Method | F1 | Mistakes caught | Correct sentences flagged |
| --- | --- | --- | --- |
| Counting shared words | 0.61 | 86% | 46% |
| My checker | 0.62 | 82% | 39% |
| My checker with a small local model (`--nli`) | 0.66 | 79% | 28% |
| GPT as the judge | 0.84 | 91% | 12% |

F1 combines how many mistakes were caught with how many flags were right. 1.0 is perfect.

My rules score about the same as counting shared words, but they flag fewer correct sentences and give a reason. On six new documents at the end, the rules got 0.38 and word counting got 0.39.

Claude labelled the test answers. I went over 60 of them again with the help of an AI tool, and we agreed on 92% about whether to flag the sentence. [RESULTS.md](RESULTS.md) has the rest of the numbers, the limits, and the setup for `--nli`.

## One thing I'd change

I would stop adding rules and use them together with an LLM.

I wanted 0.90, so I checked how high rules could go. Mine score 0.65 on all the labelled sentences. A model trained on the same word-level information got to 0.68, so there isn't much left to gain. My second set of labels only scores about 0.84 against the first, so I wouldn't trust a 0.90 on this data anyway.

Combining the methods did more:

| Setup | F1 | Sentences sent to GPT |
| --- | --- | --- |
| Rules only | 0.62 | 0% |
| Rules and the small local model | 0.66 | 0% |
| Rules first, GPT checks what they flag | 0.79 | 53% |
| Rules pass near-exact matches, GPT checks the rest | 0.84 | 81% |
| GPT checks everything | 0.84 | 100% |

I would build the fourth one. It scores the same as GPT alone and sends about a fifth fewer sentences. I picked these setups after seeing the test results, so I'd test them on new documents first.
