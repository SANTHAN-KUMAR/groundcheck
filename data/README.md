# Documents and their licences

Every document may be redistributed. Excerpts are unchanged apart from removed page numbers and hidden comments; each entry in `manifest.json` has a checksum.

| Document | Split | Difficulty | Words | Licence | Source |
| --- | --- | --- | --- | --- | --- |
| gov_faers_readme | dev | hard | 796 | Public domain (US FDA) | FDA FAERS quarterly data extract, Readme.pdf (Feb 2022), sections A-B |
| open_branches | dev | hard | 810 | Apache-2.0 | github.com/Mbed-TLS/mbedtls BRANCHES.md |
| open_bridge | dev | hard | 869 | MIT | github.com/d-kavinraja/openbridge SECURITY.md |
| open_channels | dev | moderate | 598 | BSD-3-Clause | github.com/flutter/flutter docs/releases/Flutter-build-release-channels.md |
| open_libc | dev | moderate | 727 | MIT OR Apache-2.0 | github.com/rust-lang/libc CONTRIBUTING.md |
| syn_hotel | dev | hard | 326 | Project licence | Written for this benchmark |
| syn_leave | dev | moderate | 307 | Project licence | Written for this benchmark |
| syn_retention | dev | challenging | 344 | Project licence | Written for this benchmark |
| syn_returns | dev | easy | 141 | Project licence | Written for this benchmark |
| syn_sop | dev | challenging | 710 | Project licence | ClawCal synthetic corpus (author's own work) |
| syn_subscription | dev | moderate | 277 | Project licence | Written for this benchmark |
| gov_faers_faq | test | challenging | 1336 | Public domain (US FDA) | FDA FAERS quarterly data extract, FAQs.pdf (Oct 2024), questions 1-12 |
| open_android | test | moderate | 495 | BSD-3-Clause | github.com/flutter/flutter docs/contributing/Android-API-And-Related-Versions.md |
| open_cherrypick | test | moderate | 838 | BSD-3-Clause | github.com/flutter/flutter docs/releases/Flutter-Cherrypick-Process.md |
| open_conduct | test | easy | 268 | CC-BY-4.0 | Contributor Covenant 2.x, enforcement guidelines |
| open_llamacpp | test | hard | 423 | MIT | github.com/ggml-org/llama.cpp SECURITY.md |
| open_zerocopy | test | challenging | 810 | BSD-2-Clause OR Apache-2.0 OR MIT | github.com/google/zerocopy POLICIES.md |
| syn_baggage | test | moderate | 338 | Project licence | Written for this benchmark |
| syn_claims | test | hard | 401 | Project licence | Written for this benchmark |
| syn_loyalty | test | hard | 321 | Project licence | Written for this benchmark |
| syn_shipping | test | easy | 174 | Project licence | Written for this benchmark |
| syn_warranty | test | moderate | 213 | Project licence | Written for this benchmark |

`syn_*` documents are fictional and say so in their first lines. `open_conduct` is adapted from the Contributor Covenant (contributor-covenant.org), licensed CC BY 4.0; this is an excerpt. Licence texts are in `licenses/`.

The final test in `fresh/` has six more documents: `syn_*` are fictional, `open_contributing` is from Mbed TLS (Apache-2.0), `open_flaky` from Flutter (BSD-3-Clause) and `open_opencode` from OpenCode (MIT).

Files: `questions.json` (what the models were asked), `controlled.psv` (150 hand-written claims), `labels/` (labels for the models' answers), `LABELLING.md` (the rules used), `audit_sheet.csv` (60 claims labelled a second time, by the author with an AI tool).
