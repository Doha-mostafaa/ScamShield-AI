"""Check that the LLM only said things the evidence supports.

Pydantic already guaranteed the structure. These checks look at the content. They are
simple pattern checks: they stop common failures (invented domains, phone numbers, evidence
IDs, overclaiming, unsafe advice) but they cannot prove that every sentence is true.
"""

from __future__ import annotations

import re

from .normalize import fold, script_counts
from .schemas import Evidence, EvidenceKind, Guideline, Language, LLMExplanation, Verdict
from .urls import find_urls, parse_url

_NEGATION = re.compile(
    r"(?:\b(?:not|never|nothing|don'?t|do not|avoid|cannot|can'?t|no|without|whether|if|isn'?t|rather than|instead of|nor|or)\b"
    r"|(?<!\w)(?:لا|لم|لن|ليس|ليست|عدم|تجنب|دون|غير|ما اذا|ان كان|ولا|او|احذر))(?!\w)[^.!?؟\n]{0,45}$",
    re.I,
)
_OVERCLAIMS = re.compile(
    r"\b(?:confirmed|proven|definite|certain)\s(?:scam|phishing|fraud|malicious|smishing)\b"
    r"|\b(?:definitely|certainly|undoubtedly|100%|guaranteed)\b"
    r"|\b(?:message|link|website|site|sms|domain|this|it)\sis\s(?:a\s|an\s)?(?:scam|phishing|fraud\w*|smishing|malicious|fake|safe|legitimate|genuine|trustworthy)\b"
    r"|\b(?:fake|forged|fraudulent|malicious)\s(?:link|url|website|site|domain|number|phone number|sender|page)\b"
    r"|\b(?:illegal|unlawful|against the law)\b|(?<!\w)غير قانوني\w*"
    r"|(?<!\w)(?:ال)?(?:رابط|رقم|موقع|نطاق|مرسل)\s(?:ال)?(?:مزور|مزيف|وهمي|احتيالي|خبيث)(?!\w)"
    r"|(?<!\w)(?:احتيال موكد|موكد انها|بالتاكيد|بالطبع|مضمون\w*|100%)(?!\w)"
    r"|(?<!\w)(?:الرساله|الرابط|الموقع|هذه رساله|هذا رابط|هذا موقع)\s(?:هي\s|هو\s)?(?:احتياليه?|مزوره?|مزيفه?|ضاره?|خبيثه?|امنه?|موثوقه?|سليمه?)(?!\w)",
    re.I,
)
_SAFETY_CLAIM = re.compile(
    r"\b(?:signs?|indicat\w+|appears?|seems?|suggests?|likely)\b[^.!?\n,]{0,25}\b(?:safe|legitimate|genuine|authentic|trustworthy)\b"
    r"|(?<!\w)(?:علامات|مؤشر\w*|موشر\w*|يبدو|تبدو|يشير|تشير|غالبا)\s[^.!?؟،\n]{0,25}(?:امنه?|سليمه?|موثوقه?|حقيقيه?|شرعيه?|ايجابي\w*)(?!\w)",
    re.I,
)
# Phrases that say the message contains a link or a number.
_LINK_IN_MESSAGE = re.compile(
    r"\bthe (?:\w+ )?(?:link|url)\b|(?<!\w)[وبل]?الرابط\s(?:المذكور|الموجود|المرفق|الوارد)", re.I
)
_PHONE_IN_MESSAGE = re.compile(
    r"\b(?:the|this) (?:phone )?number (?:provided|given|mentioned|in the)\b|(?<!\w)[وبل]?الرقم\s(?:المذكور|الموجود|المرفق|الوارد)", re.I
)
_UNSAFE_ADVICE = re.compile(
    r"\b(?:click|open|tap|follow|visit)\s(?:on\s)?(?:the|this|that)\s(?:\w+\s)?(?:link|url)\b"
    r"|\b(?:call|contact|text)\s(?:the|this)\s(?:phone\s)?number\s(?:in|from|provided)\b"
    r"|\b(?:reply|respond)\s(?:to\s(?:the|this)\s(?:message|sms|sender)|with)\b"
    r"|\b(?:send|share|provide|enter|give)\s(?:them\s|the\s|your\s)*(?:otp|pin|password|code|cvv|card)\b"
    r"|(?<!\w)(?:افتح|اضغط علي)\s(?:هذا\s)?(?:ال)?رابط|(?<!\w)(?:ارسل|شارك|ادخل|اكتب)\s(?:ال)?(?:رمز|كود|رقم السري|كلمه المرور|otp)",
    re.I,
)
_LEVEL_WORDS = {
    "Low": r"low", "Medium": r"medium|moderate", "High": r"high", "Unknown": r"unknown",
}
_LEVEL_WORDS_AR = {
    "Low": r"منخفض\w*", "Medium": r"متوسط\w*", "High": r"مرتفع\w*|عالي\w*", "Unknown": r"غير معروف\w*",
}


def _numbers(text: str) -> set[str]:
    compact = re.sub(r"(?<=\d)[\s\-](?=\d)", "", fold(text).text)
    return set(re.findall(r"\d{4,}", compact))


def _domains(text: str) -> set[str]:
    parsed = (parse_url(raw) for raw, _, _ in find_urls(text))
    return {p.registrable for p in parsed if p.ok}


def find_problems(
    answer: LLMExplanation,
    verdict: Verdict,
    evidence: list[Evidence],
    guidelines: list[Guideline],
    message: str,
    language: Language,
) -> list[str]:
    """Reasons to reject the answer. An empty list means it passed."""
    problems: list[str] = []
    everything = "\n".join(
        [answer.summary, answer.uncertainty, *answer.recommended_actions, *(p.why_it_matters for p in answer.points)]
    )
    folded = fold(everything).text

    known = {e.id: e for e in evidence}
    cited = {p.evidence_id for p in answer.points} | set(re.findall(r"\bE\d+\b", everything))
    unknown = sorted(cited - known.keys())
    if unknown:
        problems.append(f"It cites evidence that does not exist: {', '.join(unknown)}.")
    suspicious = {e.id for e in evidence if e.kind is EvidenceKind.SUSPICIOUS}
    if suspicious and not suspicious & {p.evidence_id for p in answer.points}:
        problems.append("It explains none of the suspicious indicators.")

    source = "\n".join(
        [message, *(f"{e.title} {e.detail} {e.quote}" for e in evidence), *(f"{g.text} {g.source_url}" for g in guidelines)]
    )
    new_domains = sorted(_domains(everything) - _domains(source))
    if new_domains:
        problems.append(f"It mentions domains that are not in the evidence: {', '.join(new_domains)}.")
    new_numbers = sorted(_numbers(everything) - _numbers(source))
    if new_numbers:
        problems.append(f"It mentions numbers that are not in the evidence: {', '.join(new_numbers)}.")

    for m in _OVERCLAIMS.finditer(folded):
        # Only the same clause counts: in "it is not listed, so it is fake" the claim is not negated.
        clause = re.split(r"[,،;؛:]", folded[max(0, m.start() - 60) : m.start()])[-1]
        if not _NEGATION.search(clause):
            problems.append(f"It states something as certain: \"{m.group()}\". Use wording such as 'shows signs of'.")
            break

    for m in _SAFETY_CLAIM.finditer(folded):
        clause = re.split(r"[,،;؛:]", folded[max(0, m.start() - 60) : m.start()])[-1]
        if not _NEGATION.search(clause) and not re.search(r"\b(?:not|no|un\w+)\b|(?<!\w)(?:غير|ليست?|لا)(?!\w)", m.group(), re.I):
            problems.append(f"It suggests the message is safe: \"{m.group()}\". Nothing here can show that.")
            break

    if _LINK_IN_MESSAGE.search(folded) and not find_urls(message):
        problems.append("It mentions a link, but the message contains no link.")
    if _PHONE_IN_MESSAGE.search(folded) and not re.search(r"\d{4,}", fold(message).text):
        problems.append("It mentions a phone number, but the message contains none.")

    for action in answer.recommended_actions:
        text = fold(action).text
        for m in _UNSAFE_ADVICE.finditer(text):
            if not _NEGATION.search(text[max(0, m.start() - 60) : m.start()]):
                problems.append(f"It gives unsafe advice: \"{action}\".")
                break

    level = verdict.risk_level.value
    for other in _LEVEL_WORDS:
        if other == level:
            continue
        en = rf"\b(?:{_LEVEL_WORDS[other]})[\s-]risk\b|\brisk(?: level)?(?: is|:| of)? (?:{_LEVEL_WORDS[other]})\b"
        ar = rf"(?<!\w)(?:خطر|خطوره|الخطر|الخطوره)\s(?:هو\s|:\s?)?(?:ال)?(?:{_LEVEL_WORDS_AR[other]})(?!\w)"
        if re.search(f"{en}|{ar}", folded, re.I):
            problems.append(f"It contradicts the risk level, which is {level}.")
            break

    scripts = script_counts(answer.summary)
    arabic, latin = scripts.get("ARABIC", 0), scripts.get("LATIN", 0)
    if (language == "ar" and arabic <= latin) or (language == "en" and latin <= arabic):
        problems.append(f"The summary is not written in {'Arabic' if language == 'ar' else 'English'}.")
    others = sum(n for s, n in script_counts(everything).items() if s not in ("ARABIC", "LATIN"))
    if others > 3:
        problems.append("It contains text in another writing system.")
    return problems
