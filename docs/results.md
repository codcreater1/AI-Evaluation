# Results of 25 December 2026

From the [run on `main`](https://github.com/codcreater1/AI-Evaluation/actions/runs/51824522780). The September numbers
are in [PROJECT_PLAN.md](../PROJECT_PLAN.md), section 9.7.

## Scores

Not every check applies to every question, so the totals differ.

| System | Check | Passed |
|---|---|---|
| ATA RAG, deployed service, 102 cases | answered or declined correctly | 94 of 95 |
| | language of the answer | 22 of 24 |
| | required facts | 67 of 71 |
| | **every check that applies** | **96 of 102** |
| Internship Report Reviewer, fresh container, 50 cases | decision | 50 of 50 |
| | list of findings | 50 of 50 |
| | extracted fields | 50 of 50 |

The gate reports 0.9507 for required facts, not 67 / 71 = 0.9437, because it gives half a point for one of two facts.

## The six misses

An AI assistant read the answers and traced the causes; no person has labelled them.

The language check for `lang-tr-architecture` and the refusal check were fixed on 27 December. The numbers above are
from before the fix. The wrong expected language of `lang-tr-master-programmes` is still in the locked dataset.

| Case | What happened | Where the error is |
|---|---|---|
| `programmes-master-list` | seven programmes listed, Interior Design missing | answer incomplete |
| `lang-tr-master-programmes` | Executive MBA missing. The Turkish answer was also taken for English, and the case itself wrongly expects Polish | answer incomplete, and the language check |
| `housing-dormitory-duration` | "The provided context does not contain information", expected October to July | facts not found |
| `campuses-total-count` | "2 campuses", expected 5 | wrong count, or the two sides count differently |
| `lang-tr-architecture` | a correct Turkish answer taken for Polish. `"İnsan".lower()` gives an "i" plus a combining dot, the check splits the word there, and a lone "i" is on its Polish word list | language check |
| `admissions-refund-policy` | declined with "I can only help you with questions about", while the check looks for "only help with questions about". The service had not flagged the reply as declined either | refusal check |

The expected facts were recorded in September. They were not compared with the university's website again, so a miss
can also mean that the page has changed.

## What this run does not show

78 of the 102 chatbot answers came from its cache. Four runs on this day gave the same scores for that reason, and
they count as one measurement, not as four.
