"""
SecurityReportSchema — output canônico do `#06-Security-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift), RS-022
(pip_audit em CI).
"""
from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator

VulnSeverity = Literal["critical", "high", "medium", "low", "info"]
AuditStatus = Literal["clean", "warnings", "failed", "not_applicable"]


class VulnerabilityEntry(StrictModel):
    """Vulnerabilidade detectada por scanner (pip-audit, npm-audit, etc.)."""

    id: str = Field(min_length=1, max_length=80)
    severity: VulnSeverity
    package: str = Field(min_length=1, max_length=200)
    version_affected: str = Field(min_length=1, max_length=80)
    fix_available: str | None = None
    description: str = Field(min_length=3, max_length=2000)


class SecurityReportSchema(TimestampedModel):
    """Output do `#06-Security-Agent`."""

    slug: str
    vulnerabilidades: list[VulnerabilityEntry] = Field(default_factory=list)
    pip_audit_status: AuditStatus
    npm_audit_status: AuditStatus = "not_applicable"
    score_geral: float = Field(ge=0.0, le=10.0)
    rs_implementados: list[str] = Field(default_factory=list)
    rs_pendentes: list[str] = Field(default_factory=list)
    notas: str = ""

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)
