"""Stage 5: run every check and turn the results into numbered, traceable evidence."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .catalogue import CATALOGUE
from .normalize import fold, hidden_splitters, script_counts
from .registry import Registry
from .schemas import DomainStatus, Evidence, Language, URLAnalysis
from .text_rules import find_text_hits
from .urls import analyze_url, find_urls


@dataclass(frozen=True)
class Findings:
    evidence: list[Evidence]
    urls: list[URLAnalysis]
    word_count: int
    unsupported_script: bool

    @property
    def codes(self) -> set[str]:
        return {e.code for e in self.evidence}


def _looks_like_mobile(sender: str) -> bool:
    digits = re.sub(r"\D", "", fold(sender).text)
    return len(digits) >= 8 and not re.search(r"[^\W\d_]", sender)


def collect(
    message: str,
    registry: Registry,
    language: Language,
    sender: str = "",
    *,
    use_text: bool = True,
    use_urls: bool = True,
) -> Findings:
    """`use_text` and `use_urls` exist so that evaluation can switch off one half."""
    items: list[Evidence] = []

    def add(code: str, source: str, quote: str = "", span: tuple[int, int] | None = None, **values: object) -> None:
        entry = CATALOGUE[code]
        values = {"quote": quote, **values}
        items.append(
            Evidence(
                id="",  # numbered at the end, in reading order
                code=code,
                kind=entry.kind,
                source=source,  # type: ignore[arg-type]
                title=entry.title[language].format(**values),
                detail=entry.detail[language].format(**values),
                quote=quote,
                start=span[0] if span else None,
                end=span[1] if span else None,
            )
        )

    found_urls = find_urls(message)
    # Text rules must not react to words inside a link, so links are blanked out first.
    # The replacement keeps the length, so offsets still match the original message.
    masked = message
    for _, start, end in found_urls:
        masked = masked[:start] + "\ufffc" * (end - start) + masked[end:]
    folded = fold(masked)
    mentions = registry.find_mentions(folded.text)

    bank_claim = False
    if use_text:
        hits = find_text_hits(folded.text, registry.lookup_phone)
        for hit in hits:
            span = folded.original_span(hit.start, hit.end)
            quote = message[span[0] : span[1]]
            if hit.code == "BANK_CLAIM":
                bank_claim = True
                if mentions:
                    continue  # the named institution is the better evidence
            values: dict[str, object] = {}
            if hit.code == "REGISTERED_PHONE":
                owner = registry.lookup_phone(folded.text[hit.start : hit.end].replace(" ", ""))
                values["brand"] = owner.name(language) if owner else ""
            add(hit.code, "text", quote, span, **values)
        hidden = hidden_splitters(masked)
        if hidden:
            add("HIDDEN_CHARACTERS", "text", span=(hidden[0], hidden[0] + 1), count=len(hidden))
        for inst, start, end in mentions:
            span = folded.original_span(start, end)
            add("BRAND_MENTION", "text", message[span[0] : span[1]], span, brand=inst.name(language))

    urls: list[URLAnalysis] = []
    if use_urls:
        named = {inst.id for inst, _, _ in mentions} if use_text else set()
        for raw, start, end in found_urls:
            url = analyze_url(raw, registry, start, end)
            urls.append(url)
            _add_url_evidence(url, named, registry, language, add)

    if use_text and sender.strip():
        if _looks_like_mobile(sender):
            if mentions or bank_claim:
                add("SENDER_PERSONAL_NUMBER", "sender", sender.strip())
        else:
            add("SENDER_NAME_UNVERIFIED", "sender", sender.strip())

    # Order by position in the message. Findings without a position (the sender) go last.
    items.sort(key=lambda e: len(message) if e.start is None else e.start)
    items = [e.model_copy(update={"id": f"E{n}"}) for n, e in enumerate(items, 1)]

    scripts = script_counts(masked)
    letters = sum(scripts.values())
    supported = scripts.get("ARABIC", 0) + scripts.get("LATIN", 0)
    return Findings(
        evidence=items,
        urls=urls,
        word_count=len(re.findall(r"\w+", folded.text)),
        unsupported_script=letters > 0 and supported < letters / 2,
    )


def _add_url_evidence(url: URLAnalysis, named: set[str], registry: Registry, language: Language, add) -> None:
    span = (url.start, url.end) if url.start is not None and url.end is not None else None
    values: dict[str, object] = {"domain": url.registrable_domain}

    if url.status is DomainStatus.UNPARSEABLE:
        add("URL_UNPARSEABLE", "url", url.raw, span)
        return
    if url.status is DomainStatus.OFFICIAL:
        owner = next(i for i in registry.institutions if i.id == url.official_owner)
        add("URL_OFFICIAL", "url", url.raw, span, **values, brand=owner.name(language))
        for flag in url.flags:
            add(flag, "url", url.raw, span, **values)
        return

    institutions = [i for i in registry.institutions if i.id in named]
    if url.status is DomainStatus.IP_ADDRESS:
        add("URL_IP_ADDRESS", "url", url.raw, span, **values)
    elif url.status is DomainStatus.SHORTENER:
        add("URL_SHORTENER", "url", url.raw, span, **values)
    elif institutions:
        add(
            "BRAND_DOMAIN_MISMATCH", "url", url.raw, span, **values,
            brand=institutions[0].name(language),
            official=institutions[0].domains[0].domain,
        )
    else:
        add("URL_NOT_IN_REGISTRY", "url", url.raw, span, **values)

    imitated = registry.lookup(url.lookalike_of) if url.lookalike_of else None
    for flag in url.flags:
        add(
            flag, "url", url.raw, span, **values,
            official=url.lookalike_of,
            brand=imitated[0].name(language) if imitated else "",
        )
