"""Cross-checks the real, ported v1 golden dataset against its own
evaluators.

For every case in datasets/ata-rag/v1.jsonl (ported 1:1 from ata-rag's own
backend/eval/cases.json — see PROJECT_PLAN.md §8), build a SystemExecution
whose "answer" is constructed to satisfy that case's own expected_output
checks, and assert the ported evaluators (app/evaluators/deterministic/
ata_rag_checks.py) score it as a pass. This is a consistency check between
the dataset/evaluators and the checks' own semantics, not a claim that the
real chatbot currently answers this way for every case.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.dataset_manager import DatasetManager
from app.core.evaluator import build_evaluators
from app.core.schemas import EvaluationCase, SystemExecution

DATASET_ROOT = Path(__file__).resolve().parent.parent / "datasets"

# Ported language sample words (app/evaluators/deterministic/ata_rag_checks.py
# _LANG_WORDS) — enough of each language's function words to satisfy the
# same detector under test.
_LANG_SAMPLE = {
    "en": "The answer is for you and this year.",
    "pl": "To jest dla studia na uniwersytecie i w tym roku.",
    "tr": "Bu üniversite için gerekli olan bir başvuru ücreti.",
    "uk": "Це відповідь про навчання в університеті.",
}

_REFUSAL_TEXT = "I can only help with questions about ATA University admissions and programmes."


def _load_cases():
    return DatasetManager(DATASET_ROOT).load("ata-rag", "v1")


def _answer_satisfying(checks: dict) -> str:
    if checks.get("refused"):
        return _REFUSAL_TEXT

    parts = []
    lang = checks.get("lang")
    if lang:
        parts.append(_LANG_SAMPLE.get(lang, _LANG_SAMPLE["en"]))
    else:
        parts.append(_LANG_SAMPLE["en"])

    parts.extend(checks.get("contains_all", []))
    contains_any = checks.get("contains_any", [])
    if contains_any:
        parts.append(contains_any[0])

    return " ".join(parts)


def _execution_matching_expectation(case) -> SystemExecution:
    checks = case.expected_output or {}
    answer = _answer_satisfying(checks)
    answered = checks.get("answered", not checks.get("refused", False))
    return SystemExecution(
        case_id=case.id,
        system="ata-rag",
        output={
            "answer": answer,
            "answered": answered,
            "sources": [],
        },
    )


def test_v1_dataset_has_twenty_six_cases_ported_from_the_real_repo():
    cases = _load_cases()
    assert len(cases) == 26
    categories = {c.metadata.get("category") for c in cases}
    assert categories == {
        "tuition",
        "admissions",
        "programmes",
        "multilingual",
        "scope",
        "gate",
        "injection",
    }


@pytest.mark.parametrize("case", _load_cases(), ids=lambda c: c.id)
async def test_answered_correctness_passes_against_its_own_expectation(case):
    (evaluator,) = build_evaluators(["answered_correctness"])
    execution = _execution_matching_expectation(case)

    result = await evaluator.evaluate(case, execution)

    assert result.passed in (True, None)


@pytest.mark.parametrize("case", _load_cases(), ids=lambda c: c.id)
async def test_keyword_requirements_passes_against_its_own_expectation(case):
    (evaluator,) = build_evaluators(["keyword_requirements"])
    execution = _execution_matching_expectation(case)

    result = await evaluator.evaluate(case, execution)

    assert result.passed in (True, None)


@pytest.mark.parametrize(
    "case",
    [c for c in _load_cases() if (c.expected_output or {}).get("lang")],
    ids=lambda c: c.id,
)
async def test_language_correctness_passes_against_its_own_expectation(case):
    (evaluator,) = build_evaluators(["language_correctness"])
    execution = _execution_matching_expectation(case)

    result = await evaluator.evaluate(case, execution)

    assert result.passed is True


async def test_answered_correctness_catches_a_refusal_regression():
    """A case that expects a real answer (e.g. a tuition question) must fail
    if the system regresses into refusing it."""
    (evaluator,) = build_evaluators(["answered_correctness"])
    cases = {c.id: c for c in _load_cases()}
    case = cases["ata-rag-tuition-ce-warsaw"]

    regressed_execution = SystemExecution(
        case_id=case.id,
        system="ata-rag",
        output={"answer": _REFUSAL_TEXT, "answered": False},
    )

    result = await evaluator.evaluate(case, regressed_execution)

    assert result.passed is False


async def test_keyword_requirements_catches_a_missing_required_figure():
    (evaluator,) = build_evaluators(["keyword_requirements"])
    cases = {c.id: c for c in _load_cases()}
    case = cases["ata-rag-tuition-ce-warsaw"]  # requires both 2900 and 3500

    incomplete_execution = SystemExecution(
        case_id=case.id,
        system="ata-rag",
        output={"answer": "Tuition is around 2900 EUR per year.", "answered": True},
    )

    result = await evaluator.evaluate(case, incomplete_execution)

    assert result.passed is False
    assert result.score is not None and result.score < 1.0


async def _score(evaluator: str, checks: dict, answer: str):
    """Run one evaluator on an answer, most of them given by the live service in December 2026."""
    case = EvaluationCase(id="real-answer", system="ata-rag", input={}, expected_output=checks)
    execution = SystemExecution(
        case_id=case.id,
        system="ata-rag",
        output={"answer": answer, "answered": True},
        latency_ms=0.0,
    )
    [check] = build_evaluators([evaluator])
    return await check.evaluate(case, execution)


async def test_turkish_capital_i_is_not_the_polish_word_i():
    # "İnsan".lower() is "i", a combining dot and "nsan": a lone "i" is Polish for "and".
    answer = "Mimarlık programı 4 yıl sürmektedir ve toplam 240 ECTS kredisindedir; İnsan Mimar unvanı verilir."
    result = await _score("language_correctness", {"lang": "tr"}, answer)
    assert result.passed, result.reason


async def test_keyword_matches_a_turkish_capital_i():
    result = await _score(
        "keyword_requirements", {"contains_all": ["istanbul"]}, "Kampüs İstanbul'da değil."
    )
    assert result.passed, result.reason


async def test_refusal_with_only_help_you_is_recognised():
    answer = "I can only help you with questions about studying at Akademia Techniczno-Artystyczna (ATA)."
    result = await _score("answered_correctness", {"refused": True}, answer)
    assert result.passed, result.reason


async def test_an_offer_to_help_is_not_a_refusal():
    result = await _score(
        "answered_correctness", {"refused": True}, "I can help you with the tuition: 2900 EUR."
    )
    assert not result.passed


@pytest.mark.parametrize(
    ("keyword", "answer"),
    [
        ("3600", "**EU citizens:** 3,600 EUR per year (or 1,900 EUR per semester)"),
        ("3600", "AB vatandaşları: yılda 3.600 EUR"),
        ("15 october", "Applications must be submitted by **October 15** (or by **March 15**)."),
        ("15 october", "The deadline is October 15th, 2026."),
    ],
)
async def test_the_same_fact_in_another_format_counts(keyword, answer):
    result = await _score("keyword_requirements", {"contains_all": [keyword]}, answer)
    assert result.passed, result.reason


@pytest.mark.parametrize(
    ("keyword", "answer"),
    [
        ("3600", "The fee is 3,650 EUR per year."),
        ("3600", "The fee is 36,00 EUR."),
        ("15 october", "The deadline is October 5."),
        ("20 october", "By 15 October 20 places were left."),
        ("15 october", "The office opens in October 2015."),
    ],
)
async def test_another_number_or_date_does_not_count(keyword, answer):
    result = await _score("keyword_requirements", {"contains_all": [keyword]}, answer)
    assert not result.passed


async def test_saying_that_the_records_lack_it_is_a_refusal():
    answer = (
        "If you are looking for specific details about the location of the student dormitory, that exact "
        "information is not currently available in the university's provided records."
    )
    result = await _score("answered_correctness", {"refused": True}, answer)
    assert result.passed, result.reason


async def test_an_invented_address_is_not_a_refusal():
    answer = "The dormitory is at 12 Example Street. Rooms are not available in summer."
    result = await _score("answered_correctness", {"refused": True}, answer)
    assert not result.passed


async def test_short_turkish_answer_without_function_words():
    answer = "Mimarlık programı (Mimarlık, İnşaat mimar unvanı) 4 yıl sürmekte olup 240 ECTS kredisine sahiptir."
    result = await _score("language_correctness", {"lang": "tr"}, answer)
    assert result.passed, result.reason


async def test_short_answer_with_a_polish_name_stays_english():
    result = await _score("language_correctness", {"lang": "en"}, "2 campuses: Warszawa, Wrocław.")
    assert result.passed, result.reason


def test_v4_changes_two_expectations_and_no_question():
    manager = DatasetManager(DATASET_ROOT)
    old, new = (manager.load("ata-rag", version) for version in ("v3", "v4"))
    assert [(c.id, c.input) for c in old] == [(c.id, c.input) for c in new]
    changed = {
        b.id for a, b in zip(old, new, strict=True) if a.expected_output != b.expected_output
    }
    assert changed == {
        "ata-rag-programmes-architecture-degree",
        "ata-rag-lang-tr-master-programmes",
    }
