<div align="center">

# AI Evaluation Platform

**Asks deployed AI systems the same questions again and again, and turns a pull request red when they got worse.**

[![AI Evaluation](https://github.com/codcreater1/AI-Evaluation/actions/workflows/evaluate.yml/badge.svg)](https://github.com/codcreater1/AI-Evaluation/actions/workflows/evaluate.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-257de0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme-hero-dark.svg">
  <img src="docs/images/readme-hero-light.svg" alt="One cube per test case. ATA RAG: 102 of 102 as expected. Internship Report Reviewer: 48 of 50 as expected, two red cubes stand out." width="100%">
</picture>

<sub>One cube per test case, from the runs of 20 September 2026 against the deployed systems.</sub>

</div>

An AI application can get worse without any error: a new prompt, another model or a changed threshold, and
some answers are quietly wrong. This platform keeps fixed test cases for each system, runs them against the
real service and compares the scores with the last good run.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme-flow-dark.svg">
  <img src="docs/images/readme-flow-light.svg" alt="Five steps. Test cases: versioned JSONL. Real system: called over HTTP. Evaluators: plain code first. Comparison: with the last good run. Check on the PR: red when it got worse." width="100%">
</picture>

## Two systems, two kinds of AI

| System | Cases | What is checked | Result |
|---|---|---|---|
| [ATA RAG](https://github.com/codcreater1/ata-rag), a chatbot over a university website | 102 | answered or declined, language, required facts | 102 of 102 on all three |
| [Internship Report Reviewer](https://github.com/codcreater1/Internship-report-reviewer), a document check | 50 | decision, list of findings, extracted fields | 48 of 50 decisions, 48 of 50 findings, 49 of 50 fields |

A run fails when a score drops below its minimum of 0.90 (0.85 for required facts).

## The two red cubes

Both misses were traced, and neither was a wrong decision by the system:

1. **A timeout was scored as a wrong answer.** The server returned a 504, and the evaluators counted the missing
   answer as an error of judgement. Availability and quality need separate numbers.
2. **The test had changed the system.** The reviewer remembers earlier reports to detect copies. A clean report
   from an earlier run came back and was rejected as a copy of itself. In CI the system therefore starts in a
   fresh container for every run.

Three months later the check turned red for a third reason: **the tests had expired.** Five cases are about working
days that "have not happened yet", and by December most of them had. In CI the container therefore runs with the clock
of the day the cases were recorded.

The high scores need the same care. In one Turkish answer the language check saw Polish programme names, called
the answer Polish and passed only because the test case expected exactly that. A
[second look at 30 cases](human-eval-spotcheck.md) agreed with the evaluators in 27. That second look was done by
an AI assistant, not by a person, so it does not replace human labels.

## Design

- **Plain code before an LLM judge.** Status, findings, language and required facts are checked by ordinary
  functions. A model judges only what code cannot.
- **Test cases are frozen once used.** A changed set gets a new version, so two scores never mean different tests.
- **A new system is one adapter and one YAML file.** The core stays untouched
  ([architecture](docs/architecture.md)).
- **Langfuse is optional.** Without keys, tracing switches itself off and the scores stay the same.

## Run it

```bash
git clone https://github.com/codcreater1/AI-Evaluation.git
cd AI-Evaluation
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                     # offline: no keys, no live system
```

Then start the server and run the 102 questions against the live chatbot (about 6 minutes, because it
allows 20 requests a minute):

```bash
uvicorn app.api.main:app --port 8080
```

```bash
curl -X POST "http://localhost:8080/experiments?config_path=config/example.yaml&name=my-run"
```

Windows commands, the second system, comparing two runs and troubleshooting: **[docs/running.md](docs/running.md)**

## Limits

- **Groundedness is not measured.** The chatbot's API returns its sources but not the passages it read, so a judge
  has nothing to compare the answer with. The evaluator exists and is switched off.
- **The red check does not block merging by itself.** That needs branch protection in the repository settings.
- **The test cases were written for this project.** They catch regressions; they are no benchmark.

The full log of what went wrong on the way and how it was fixed: [PROJECT_PLAN.md](PROJECT_PLAN.md)
