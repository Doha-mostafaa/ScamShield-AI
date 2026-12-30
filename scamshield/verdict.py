"""Decide the risk level with an ordered table of rules. The first rule that matches wins.

The LLM has no part in this. Every report names the rule that produced it, so the same
input always gives the same answer and the answer can be defended.
"""

from __future__ import annotations

from .catalogue import CONFIDENCE_REASONS, RULE_REASONS
from .evidence import Findings
from .schemas import Confidence, DomainStatus, Language, RiskLevel, ScamType, Verdict

# Indicators that mean something on their own. URGENCY, LINK_CALL_TO_ACTION and
# ACCOUNT_WORDS_IN_URL are left out: they are too common in legitimate messages.
MEANINGFUL = {
    "ACCOUNT_THREAT", "VERIFICATION_REQUEST", "CREDENTIAL_ENTRY_REQUEST", "MONEY_REQUEST",
    "PRIZE", "UNREALISTIC_OFFER", "NEW_NUMBER_CLAIM", "CALLBACK_REQUEST", "SENDER_PERSONAL_NUMBER",
}
DECEPTIVE_URL = {"OFFICIAL_DOMAIN_EMBEDDED", "LOOKALIKE_CHARACTERS", "USERINFO_TRICK"}
LOOKALIKE_URL = {"SAME_NAME_OTHER_ENDING", "BRAND_NAME_IN_DOMAIN", "SIMILAR_SPELLING"}
ODD_URL = {"URL_IP_ADDRESS", "MIXED_SCRIPT_DOMAIN", "UNUSUAL_PORT"}


# Rules are tried in this order. The first letter of a name is its level.
RULE_ORDER = "H1 H2 H3 H4 H5 H6 M5 M1 M2 M4 M3 U2 U1 U3 L1 U4 L2".split()
LEVEL_OF_RULE = {"H": RiskLevel.HIGH, "M": RiskLevel.MEDIUM, "L": RiskLevel.LOW, "U": RiskLevel.UNKNOWN}


def decide(findings: Findings, language: Language) -> Verdict:
    codes = findings.codes
    has = codes.__contains__
    meaningful = codes & MEANINGFUL
    unofficial = [u for u in findings.urls if u.status is not DomainStatus.OFFICIAL]
    claims_institution = has("BRAND_MENTION") or has("BANK_CLAIM")
    asks_for_account_data = bool(codes & {"ACCOUNT_THREAT", "VERIFICATION_REQUEST", "CREDENTIAL_ENTRY_REQUEST"})

    matched = {
        "H1": has("CREDENTIAL_SHARE_REQUEST"),
        "H2": claims_institution and bool(unofficial) and asks_for_account_data,
        "H3": bool(codes & DECEPTIVE_URL),
        "H4": bool(codes & LOOKALIKE_URL) and bool(meaningful | (codes & {"URGENCY"})),
        "H5": claims_institution and has("CALLBACK_REQUEST") and bool(meaningful - {"CALLBACK_REQUEST", "SENDER_PERSONAL_NUMBER"}),
        "H6": bool(codes & {"PRIZE", "UNREALISTIC_OFFER"}) and bool(codes & {"MONEY_REQUEST", "VERIFICATION_REQUEST", "CREDENTIAL_ENTRY_REQUEST"}),
        "M5": bool(codes & {"AI_INSTRUCTION", "HIDDEN_CHARACTERS"}),
        "M1": claims_institution and has("BRAND_MENTION") and bool(unofficial),
        "M2": bool(codes & (LOOKALIKE_URL | ODD_URL)),
        "M4": bool(meaningful) and bool(unofficial),
        # "Urgent, call me on this number" is what friends write too, so that pair stays Unknown.
        "M3": len(meaningful) >= 2 or (len(meaningful - {"CALLBACK_REQUEST"}) == 1 and has("URGENCY")),
        "U2": findings.unsupported_script,
        "U1": findings.word_count < 2 and not findings.urls,
        "U3": bool(unofficial),
        "L1": bool(findings.urls) and not meaningful,
        "U4": len(meaningful) == 1,
        "L2": True,
    }
    rule_id = next(rule for rule in RULE_ORDER if matched[rule])
    level = LEVEL_OF_RULE[rule_id[0]]
    confidence, reasons = _confidence(rule_id, level, findings)
    return Verdict(
        risk_level=level,
        scam_type=_scam_type(level, codes, claims_institution, bool(unofficial)),
        confidence=confidence,
        confidence_reasons=[CONFIDENCE_REASONS[r][language] for r in reasons],
        rule_id=rule_id,
        rule_reason=RULE_REASONS[rule_id][language],
    )


def _confidence(rule_id: str, level: RiskLevel, findings: Findings) -> tuple[Confidence, list[str]]:
    """How complete the evidence is, never how likely fraud is."""
    if level is RiskLevel.UNKNOWN:
        return Confidence.LOW, ["NOT_ENOUGH"]

    codes = findings.codes
    reasons: list[str] = []
    gaps = 0
    if rule_id in ("H1", "H2", "H3"):
        reasons.append("DIRECT")
    elif level is RiskLevel.LOW:
        reasons.append("RULES_CAN_MISS")
        gaps += 1
    else:
        reasons.append("INDICATORS_ONLY")
        gaps += 1

    # H1 rests on the text alone, so an unknown link does not weaken it.
    if rule_id != "H1":
        if "URL_SHORTENER" in codes or "URL_UNPARSEABLE" in codes:
            reasons.append("HIDDEN_DESTINATION")
            gaps += 1
        elif "URL_NOT_IN_REGISTRY" in codes and not codes & (DECEPTIVE_URL | LOOKALIKE_URL):
            reasons.append("UNKNOWN_OWNER")
            gaps += 1
    if findings.word_count < 5 and not findings.urls:
        reasons.append("SHORT_TEXT")
        gaps += 1
    if any(u.registry_provisional for u in findings.urls):
        reasons.append("PROVISIONAL")
        gaps += 1
    level_by_gaps = {0: Confidence.HIGH, 1: Confidence.MEDIUM}
    return level_by_gaps.get(gaps, Confidence.LOW), reasons


def _scam_type(level: RiskLevel, codes: set[str], claims_institution: bool, unofficial: bool) -> ScamType:
    if level is RiskLevel.LOW:
        return ScamType.NONE_DETECTED
    if level is RiskLevel.UNKNOWN:
        return ScamType.UNDETERMINED
    imitates = bool(codes & (DECEPTIVE_URL | LOOKALIKE_URL))
    if codes & {"PRIZE", "UNREALISTIC_OFFER"}:
        return ScamType.PRIZE_OR_FEE
    if imitates or (claims_institution and (unofficial or "CREDENTIAL_SHARE_REQUEST" in codes or "CALLBACK_REQUEST" in codes)):
        return ScamType.BANK_IMPERSONATION
    if codes & {"CREDENTIAL_SHARE_REQUEST", "CREDENTIAL_ENTRY_REQUEST"}:
        return ScamType.CREDENTIAL_THEFT
    if "MONEY_REQUEST" in codes:
        return ScamType.PRIZE_OR_FEE
    if unofficial:
        return ScamType.SUSPICIOUS_LINK
    if "CALLBACK_REQUEST" in codes:
        return ScamType.CALLBACK
    return ScamType.GENERAL
