"""Data models shared by every stage.

Pydantic checks structure and types only. Whether the LLM's wording is supported by
the evidence is checked separately in `grounding.py`.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["en", "ar"]


class RiskLevel(StrEnum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    UNKNOWN = "Unknown"


class Confidence(StrEnum):
    """How complete the evidence is. This is not the probability of fraud."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class ScamType(StrEnum):
    BANK_IMPERSONATION = "Bank impersonation"
    CREDENTIAL_THEFT = "Request for secret information"
    PRIZE_OR_FEE = "Prize or advance-fee scam"
    CALLBACK = "Call-back scam"
    SUSPICIOUS_LINK = "Suspicious link"
    GENERAL = "General suspicious message"
    NONE_DETECTED = "No scam pattern detected"
    UNDETERMINED = "Could not be determined"


class EvidenceKind(StrEnum):
    CONFIRMED = "confirmed"  # a fact Python checked, e.g. "this domain is in the registry"
    SUSPICIOUS = "suspicious"  # an indicator, never proof
    UNVERIFIED = "unverified"  # something we could not check


class Evidence(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    code: str
    kind: EvidenceKind
    source: Literal["text", "url", "sender"]
    title: str
    detail: str
    quote: str = ""
    start: int | None = None  # character offsets in the ORIGINAL message
    end: int | None = None


class DomainStatus(StrEnum):
    OFFICIAL = "official"
    NOT_IN_REGISTRY = "not_in_registry"
    SHORTENER = "shortener"
    IP_ADDRESS = "ip_address"
    UNPARSEABLE = "unparseable"


class URLAnalysis(BaseModel):
    raw: str
    host: str = ""
    registrable_domain: str = ""
    status: DomainStatus
    official_owner: str = ""
    registry_provisional: bool = False
    lookalike_of: str = ""
    flags: list[str] = Field(default_factory=list)
    start: int | None = None
    end: int | None = None


class Guideline(BaseModel):
    """A passage retrieved from the knowledge base."""

    doc_id: str
    title: str
    source_name: str
    source_url: str
    text: str


class Verdict(BaseModel):
    risk_level: RiskLevel
    scam_type: ScamType
    confidence: Confidence
    confidence_reasons: list[str]
    rule_id: str
    rule_reason: str


class ExplanationPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str = Field(description="ID of an evidence item, for example E1")
    why_it_matters: str = Field(min_length=5, max_length=600)


class LLMExplanation(BaseModel):
    """The only thing the LLM produces. It has no risk-level field on purpose."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=10, max_length=900)
    points: list[ExplanationPoint] = Field(max_length=12)
    recommended_actions: list[str] = Field(min_length=1, max_length=6)
    uncertainty: str = Field(min_length=5, max_length=600)


class SecurityReport(BaseModel):
    language: Language
    message: str
    sender: str = ""
    verdict: Verdict
    evidence: list[Evidence]
    urls: list[URLAnalysis]
    guidelines: list[Guideline] = Field(default_factory=list)
    explanation: LLMExplanation
    explanation_source: Literal["llm", "template"]
    notes: list[str] = Field(default_factory=list)  # e.g. why the LLM was not used
