"""Typed records shared by extraction, validation, and reporting."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class ParseStatus(str, Enum):
    ACCEPTED = "accepted"
    QUARANTINED = "quarantined"


class GateStatus(str, Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


@dataclass(slots=True)
class DocumentRecord:
    document_id: str
    input_url: str
    canonical_url: str | None
    title: str | None
    subtitle: str | None
    description: str | None
    published_date: str | None
    modified_date: str | None
    date_raw: str | None
    dateline_raw: str | None
    dateline_city: str | None
    dateline_region: str | None
    dateline_region_code: str | None
    dateline_country: str | None
    topics: list[str]
    body_text: str | None
    paragraphs: list[str]
    tables: list[dict[str, Any]]
    image_urls: list[str]
    word_count: int
    paragraph_count: int
    source_sha256: str
    entity_bundle: str | None
    parse_status: ParseStatus
    quality_flags: list[str]
    field_provenance: dict[str, str]
    field_confidence: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["parse_status"] = self.parse_status.value
        return result


@dataclass(slots=True)
class EventCandidate:
    event_id: str
    document_id: str
    action_type: str
    legal_stage: str
    count_min: int | None
    count_max: int | None
    count_qualifier: str | None
    evidence_text: str
    evidence_start: int
    evidence_end: int
    extraction_method: str
    confidence: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class PersonCandidate:
    mention_id: str
    document_id: str
    name_raw: str
    age: int | None
    residence_raw: str | None
    origin_country_raw: str | None
    evidence_text: str
    evidence_start: int
    evidence_end: int
    extraction_method: str
    confidence: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class FieldMetric:
    field: str
    reference_present: int
    extracted_present: int
    both_present: int
    exact_matches: int
    false_positives: int
    coverage: float
    agreement: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ValidationGate:
    name: str
    status: GateStatus
    observed: str
    requirement: str
    detail: str

    def to_dict(self) -> dict[str, str]:
        result = asdict(self)
        result["status"] = self.status.value
        return result


@dataclass(slots=True)
class ValidationResult:
    gates: list[ValidationGate]
    field_metrics: list[FieldMetric]
    reference_profile: dict[str, Any]
    document_profile: dict[str, Any]
    body_similarity: dict[str, float | int]
    row_accounting: dict[str, int]
    issues: list[dict[str, Any]] = field(default_factory=list)

    @property
    def status(self) -> GateStatus:
        statuses = {gate.status for gate in self.gates}
        if GateStatus.FAIL in statuses:
            return GateStatus.FAIL
        if GateStatus.WARN in statuses:
            return GateStatus.WARN
        return GateStatus.PASS

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "gates": [gate.to_dict() for gate in self.gates],
            "field_metrics": [metric.to_dict() for metric in self.field_metrics],
            "reference_profile": self.reference_profile,
            "document_profile": self.document_profile,
            "body_similarity": self.body_similarity,
            "row_accounting": self.row_accounting,
            "issues": self.issues,
        }
