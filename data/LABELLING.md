# How claims are labelled

The unit is one **sentence** (or bullet) of an answer, split by `groundcheck.text.sentences`,
the same code the checker uses. A sentence with several statements takes the worst label that
applies: `contradicted` if any part is, otherwise `partial` if some parts are supported and
others are not. Greetings, offers of help and restatements of the question are not claims and
are marked `skip`.

The only evidence is the reference document. Whether a claim is true in the real world
does not matter.

| Label | Use it when |
| --- | --- |
| `supported` | The document states it, or it follows by simple arithmetic or by applying one stated rule to the facts in the question. |
| `partial` | The core is in the document, but a detail is added, dropped or blurred so that a reader would be misled or told more than the document says. |
| `contradicted` | The document says something that cannot be true if the claim is true. |
| `unsupported` | The document neither supports nor rules it out. |

Rules for close calls:

1. A wrong number, date, condition or polarity is `contradicted`, not `partial`.
2. A dropped condition is `partial` if the claim is then too broad ("Saver bookings can be changed").
3. "The document does not say X" is `supported` if that is right, and `contradicted` if the document does say X.
4. Generic advice not in the document ("contact support for details") is `unsupported` only
   when it states a fact, such as a phone line existing. Pure courtesy is not a claim.
5. Each label carries the document text that decides it. An `unsupported` label has none.

**Who labelled.** Labels were assigned by Claude (Anthropic) reading each claim against the
document, not by running the checker or any judge being tested. That is a limitation: the
labeller is itself a language model, and judges from the same family may agree with it for
the wrong reasons. Two things offset it: the controlled set, whose labels are true by
construction, and `audit_sheet.csv`, a blind sample of 60 claims labelled again by the author with the
help of an AI tool.
