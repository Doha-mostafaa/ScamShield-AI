"""Explanation built from the catalogue. Used when no LLM is running or its answer fails checks."""

from __future__ import annotations

from .catalogue import ACTIONS, CATALOGUE, LEVELS_AR, TEMPLATE_TEXT
from .schemas import Evidence, EvidenceKind, ExplanationPoint, Language, LLMExplanation, RiskLevel, Verdict

_ACTION_ORDER = ["DONT_SHARE", "DONT_CLICK", "DONT_CALL", "DONT_PAY", "CONTACT_OFFICIAL", "KEEP_CODE"]
_ORDER = {EvidenceKind.SUSPICIOUS: 0, EvidenceKind.CONFIRMED: 1, EvidenceKind.UNVERIFIED: 2}


def template_explanation(verdict: Verdict, evidence: list[Evidence], language: Language) -> LLMExplanation:
    level = verdict.risk_level.value
    points = [
        ExplanationPoint(evidence_id=e.id, why_it_matters=CATALOGUE[e.code].why[language])
        for e in sorted(evidence, key=lambda e: _ORDER[e.kind])
    ][:12]

    wanted = {CATALOGUE[e.code].action for e in evidence}
    actions = [ACTIONS[a][language] for a in _ACTION_ORDER if a in wanted]
    if verdict.risk_level in (RiskLevel.HIGH, RiskLevel.MEDIUM):
        actions = actions[:4] + [ACTIONS["IF_SHARED"][language]]
    elif verdict.risk_level is RiskLevel.UNKNOWN:
        actions = [ACTIONS["VERIFY_FIRST"][language]] + actions[:3]
    else:
        actions = actions[:3] + [ACTIONS["STAY_CAREFUL"][language]]

    return LLMExplanation(
        summary=TEMPLATE_TEXT["summary"][language].format(
            level=LEVELS_AR[level] if language == "ar" else level, reason=verdict.rule_reason
        ),
        points=points,
        recommended_actions=actions,
        uncertainty=TEMPLATE_TEXT["uncertainty"][language],
    )
