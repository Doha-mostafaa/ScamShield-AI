"""The Official Bank Domain Registry: the only source of truth for "is this domain official?".

RAG and the LLM never answer that question.
"""

from __future__ import annotations

import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from .normalize import fold

REGISTRY_PATH = Path(__file__).resolve().parent.parent / "data" / "registry" / "banks.json"


class DomainRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: str  # registrable domain, e.g. "nbe.com.eg", never "www.nbe.com.eg"
    source_url: HttpUrl
    found_on: date
    # "provisional": found on the institution's own pages through a web search.
    # "verified": a named person opened the official source and confirmed it.
    status: Literal["provisional", "verified"]
    verified_by: str = ""
    last_verified: date | None = None

    @model_validator(mode="after")
    def _verified_needs_a_person(self) -> "DomainRecord":
        if self.status == "verified" and not (self.verified_by and self.last_verified):
            raise ValueError(f"{self.domain}: 'verified' needs verified_by and last_verified")
        return self


class PhoneRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: str
    source_url: HttpUrl


class Institution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name_en: str
    name_ar: str
    aliases: list[str]  # names people write in messages
    brand_tokens: list[str]  # names that imitators put inside domains, folded, no spaces
    domains: list[DomainRecord] = Field(min_length=1)
    phones: list[PhoneRecord] = Field(default_factory=list)

    def name(self, language: str) -> str:
        return self.name_ar if language == "ar" else self.name_en


class Registry:
    def __init__(self, institutions: list[Institution]):
        self.institutions = institutions
        self._by_domain: dict[str, tuple[Institution, DomainRecord]] = {}
        self._by_phone: dict[str, Institution] = {}
        for inst in institutions:
            for record in inst.domains:
                if record.domain in self._by_domain:
                    raise ValueError(f"Domain listed twice in the registry: {record.domain}")
                self._by_domain[record.domain] = (inst, record)
            for phone in inst.phones:
                self._by_phone[phone.number] = inst
        # Longest alias first, so "Banque Misr" wins over any shorter alias inside it.
        pairs = [(fold(a).text, inst) for inst in institutions for a in inst.aliases]
        pairs.sort(key=lambda p: -len(p[0]))
        self._alias_owner = dict(pairs)
        # One optional Arabic prefix letter: "والبنك الأهلي", "ببنك مصر", "لبنك مصر"
        self._alias_re = re.compile(
            r"(?<!\w)[وبلف]?(" + "|".join(re.escape(a) for a, _ in pairs) + r")(?!\w)"
        )

    def lookup(self, registrable_domain: str) -> tuple[Institution, DomainRecord] | None:
        """Exact match on the registrable domain. Never a substring match."""
        return self._by_domain.get(registrable_domain.lower())

    def lookup_phone(self, digits: str) -> Institution | None:
        return self._by_phone.get(digits)

    def domains(self) -> list[tuple[str, Institution]]:
        return [(d, inst) for d, (inst, _) in self._by_domain.items()]

    def find_mentions(self, folded_text: str) -> list[tuple[Institution, int, int]]:
        """Institutions named in folded text, with their positions. One hit per institution."""
        found: dict[str, tuple[Institution, int, int]] = {}
        for m in self._alias_re.finditer(folded_text):
            inst = self._alias_owner[m.group(1)]
            found.setdefault(inst.id, (inst, m.start(1), m.end(1)))
        return list(found.values())


@lru_cache(maxsize=1)
def load_registry(path: Path = REGISTRY_PATH) -> Registry:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Registry([Institution.model_validate(item) for item in data["institutions"]])
