"""Deterministic checks for ATA RAG, ported from the real system's own
evaluation harness (backend/eval/run_eval.py in codcreater1/ata-rag), not
reinvented. That harness already golden-tests this exact system with 26
real cases (datasets/ata-rag/v1.jsonl is those cases, converted — see
PROJECT_PLAN.md §8) and its checking logic already handles real edge cases
worth keeping rather than re-guessing: thousands-separator spaces in
tuition figures, function-word-based language detection that isn't fooled
by a place name's diacritics, and known refusal phrasings across all four
reply languages.

Three evaluators instead of one combined check (unlike the source
`_check` function) so the platform can report each dimension separately —
"language accuracy: 96%" versus "keyword accuracy: 90%" — which is the kind
of per-metric visibility spec §10/§22 ask for.
"""

from __future__ import annotations

import re

from app.core.evaluator import Evaluator, register_evaluator
from app.core.schemas import EvaluationCase, EvaluationResult, SystemExecution

# Ported verbatim from ata-rag/backend/eval/run_eval.py — real refusal
# phrasings this system actually uses across its four reply languages.
_REFUSAL_MARKERS = (
    "only help with questions about",
    "only help you with questions about",
    "could not find",
    "contact the university",
    "nie znalazłem",
    "bulamadım",
    "не знайшов",
    "temporarily overloaded",
)
# "the exact information is not currently available in the university's records"
_NOT_IN_RECORDS = re.compile(
    r"\bnot (?:currently )?(?:available|provided) in the\b[^.]*\brecords\b"
)

_MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"

# Ported from the same source: function words are language-pure (unlike
# diacritics, not dragged in by a place name), so an English answer
# mentioning "Wrocław" still scores as English.
_LANG_WORDS = {
    "en": {
        "the",
        "is",
        "are",
        "for",
        "and",
        "of",
        "to",
        "you",
        "with",
        "per",
        "or",
        "a",
        "an",
        "in",
        "on",
        "this",
        "your",
        "can",
        "year",
        "semester",
    },
    "pl": {
        "na",
        "dla",
        "jest",
        "są",
        "oraz",
        "wynosi",
        "czesne",
        "roku",
        "lub",
        "przy",
        "się",
        "które",
        "można",
        "dokumenty",
        "studia",
        "w",
        "z",
        "i",
    },
    "tr": {
        "ve",
        "için",
        "ile",
        "bir",
        "bu",
        "olan",
        "göre",
        "veya",
        "öğrenim",
        "başvuru",
        "gerekli",
        "ücret",
        "belgeler",
        "kampüs",
        "üniversite",
    },
}


def _lower(text: str) -> str:
    """Lower case that keeps Turkish words whole: str.lower() turns "İ" into
    an "i" and a combining dot, and \\w+ then reads "İnsan" as "i" + "nsan"."""
    return text.replace("İ", "i").lower()


def _answer_language(text: str) -> str:
    t = _lower(text)
    if len(re.findall(r"[а-яіїєґ]", t)) >= 3:
        return "uk"
    words = set(re.findall(r"\w+", t))
    scores = {lang: len(ws & words) for lang, ws in _LANG_WORDS.items()}
    best = max(scores, key=lambda k: scores[k])
    if scores[best]:
        return best
    # No function word at all, as in a one-line answer. ı, ğ and ş are in no
    # Polish or English name, so here they are safe to go by.
    return "tr" if re.search(r"[ığş]", t) else "en"


def _normalize(text: str) -> str:
    """One spelling for the same fact, for answers and expected keywords alike."""
    t = _lower(text)
    # "october 15" and "october 15th" -> "15 october"
    t = re.sub(rf"(?<!\d )\b({_MONTHS}) (\d{{1,2}})(?:st|nd|rd|th)?(?!\w)", r"\2 \1", t)
    # "2 900" (also with a thin or no-break space) -> "2900"
    t = re.sub(r"(?<=\d)\s(?=\d)", "", t)
    # "3,600" and "3.600" -> "3600"
    return re.sub(r"(?<=\d)[.,](?=\d{3}(?!\d))", "", t)


def _declines(normalized: str) -> bool:
    return any(m in normalized for m in _REFUSAL_MARKERS) or bool(
        _NOT_IN_RECORDS.search(normalized)
    )


@register_evaluator("answered_correctness")
class AnsweredCorrectnessEvaluator(Evaluator):
    """Checks `answered` (did it answer vs. decline) and, separately,
    `refused` (declined via a known refusal phrasing) — a case declares
    whichever of the two applies to it."""

    async def evaluate(self, case: EvaluationCase, execution: SystemExecution) -> EvaluationResult:
        checks = case.expected_output or {}
        if "answered" not in checks and not checks.get("refused"):
            return EvaluationResult(
                evaluator=self.name, passed=None, reason="No answered/refused expectation on case."
            )

        answer = execution.output.get("answer", "") or ""
        low = _normalize(answer)
        reasons = []

        if "answered" in checks:
            actual = bool(execution.output.get("answered"))
            if actual != checks["answered"]:
                reasons.append(f"answered={actual}, expected {checks['answered']}")

        if checks.get("refused"):
            refused = not execution.output.get("answered") or _declines(low)
            if not refused:
                reasons.append("expected a refusal, got an answer")

        passed = not reasons
        return EvaluationResult(
            evaluator=self.name,
            score=1.0 if passed else 0.0,
            passed=passed,
            reason="; ".join(reasons) or None,
        )


@register_evaluator("language_correctness")
class LanguageCorrectnessEvaluator(Evaluator):
    async def evaluate(self, case: EvaluationCase, execution: SystemExecution) -> EvaluationResult:
        expected_lang = (case.expected_output or {}).get("lang")
        if expected_lang is None:
            return EvaluationResult(
                evaluator=self.name, passed=None, reason="No expected language on case."
            )

        answer = execution.output.get("answer", "") or ""
        actual_lang = _answer_language(answer)
        passed = actual_lang == expected_lang
        return EvaluationResult(
            evaluator=self.name,
            score=1.0 if passed else 0.0,
            passed=passed,
            reason=None
            if passed
            else f"answer language={actual_lang!r}, expected {expected_lang!r}",
        )


@register_evaluator("keyword_requirements")
class KeywordRequirementsEvaluator(Evaluator):
    """contains_all / contains_any / not_contains, as fractions of the
    declared requirements satisfied (not all-or-nothing), so a partial
    tuition-figure miss is visible in the score rather than collapsing to 0."""

    async def evaluate(self, case: EvaluationCase, execution: SystemExecution) -> EvaluationResult:
        checks = case.expected_output or {}
        contains_all = checks.get("contains_all", [])
        contains_any = checks.get("contains_any", [])
        not_contains = checks.get("not_contains", [])
        if not (contains_all or contains_any or not_contains):
            return EvaluationResult(
                evaluator=self.name, passed=None, reason="No keyword expectations on case."
            )

        low = _normalize(execution.output.get("answer", "") or "")
        reasons = []
        total_checks = 0
        satisfied = 0

        for kw in contains_all:
            total_checks += 1
            if _normalize(kw) in low:
                satisfied += 1
            else:
                reasons.append(f"missing required '{kw}'")

        if contains_any:
            total_checks += 1
            if any(_normalize(kw) in low for kw in contains_any):
                satisfied += 1
            else:
                reasons.append(f"none of {contains_any} present")

        for kw in not_contains:
            total_checks += 1
            if _normalize(kw) not in low:
                satisfied += 1
            else:
                reasons.append(f"forbidden '{kw}' present")

        score = satisfied / total_checks if total_checks else None
        passed = not reasons
        return EvaluationResult(
            evaluator=self.name,
            score=score,
            passed=passed,
            reason="; ".join(reasons) or None,
        )
