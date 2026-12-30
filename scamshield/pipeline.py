"""The complete analysis: evidence -> verdict -> guidance -> explanation -> report."""

from __future__ import annotations

import logging

from .config import MAX_MESSAGE_CHARS
from .evidence import collect
from .explain import template_explanation
from .llm import TextModel, explain_with_llm
from .normalize import script_counts
from .rag import Retriever
from .registry import Registry, load_registry
from .schemas import Language, SecurityReport
from .verdict import decide

log = logging.getLogger("scamshield")


def guess_language(message: str) -> Language:
    scripts = script_counts(message)
    return "ar" if scripts.get("ARABIC", 0) >= max(1, scripts.get("LATIN", 0) / 2) else "en"


class Analyzer:
    """Holds the registry and the optional AI parts. Works without either AI part."""

    def __init__(
        self, registry: Registry | None = None, retriever: Retriever | None = None, llm: TextModel | None = None
    ):
        self.registry = registry or load_registry()
        self.retriever = retriever
        self.llm = llm

    def analyze(
        self, message: str, sender: str = "", language: Language | None = None, use_llm: bool = True
    ) -> SecurityReport:
        message = message.strip()
        if not message:
            raise ValueError("The message is empty.")
        if len(message) > MAX_MESSAGE_CHARS:
            raise ValueError(f"The message is longer than {MAX_MESSAGE_CHARS} characters.")
        language = language or guess_language(message)

        findings = collect(message, self.registry, language, sender)
        verdict = decide(findings, language)
        notes: list[str] = []

        guidelines = []
        if self.retriever:
            try:
                guidelines = self.retriever.for_evidence(findings.evidence)
            except Exception:  # the report must still be produced if retrieval breaks
                log.exception("Guideline retrieval failed")
                notes.append("RETRIEVAL_FAILED")

        explanation, source = template_explanation(verdict, findings.evidence, language), "template"
        # Without evidence there is nothing to explain, and a model asked anyway invents some.
        if use_llm and self.llm and findings.evidence:
            try:
                answer, problems = explain_with_llm(
                    self.llm, message, verdict, findings.evidence, guidelines, language
                )
            except Exception:
                log.exception("The language model failed")
                answer, problems = None, []
                notes.append("LLM_FAILED")
            if answer:
                explanation, source = answer, "llm"
            elif problems:
                # The problems can quote the message, so only their number is logged.
                log.warning("LLM answer rejected (%d problems)", len(problems))
                notes.append("LLM_REJECTED")

        return SecurityReport(
            language=language,
            message=message,
            sender=sender.strip(),
            verdict=verdict,
            evidence=findings.evidence,
            urls=findings.urls,
            guidelines=guidelines,
            explanation=explanation,
            explanation_source=source,  # type: ignore[arg-type]
            notes=notes,
        )
