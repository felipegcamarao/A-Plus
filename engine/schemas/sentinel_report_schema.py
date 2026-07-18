"""
SentinelReportSchema — output canônico do `#10-Sentinel-Agent`.

ADR-004 (Pydantic v2) + ADR-002 (Sentinel canônico #10).

Cobertura: GAP-NEW-002 (drift), Dimensão 2.7 do Review (output structured).
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator

GAP_ID_REGEX = re.compile(r"^GAP-(NEW-)?\d{3}$")
GapImpact = Literal["alto", "medio", "baixo"]
GapEsforco = Literal["XS", "S", "M", "L", "XL"]


class GapEntry(StrictModel):
    """Gap identificado pelo Sentinel."""

    id: str
    titulo: str = Field(min_length=3, max_length=200)
    descricao: str = Field(min_length=10, max_length=4000)
    impact: GapImpact
    esforco: GapEsforco
    indice: float = Field(ge=0.0, le=10.0)
    referencias: list[str] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not GAP_ID_REGEX.match(v):
            raise ValueError(
                f"GAP id inválido: {v!r}. Esperado regex {GAP_ID_REGEX.pattern}."
            )
        return v


class SentinelReportSchema(TimestampedModel):
    """Output do `#10-Sentinel-Agent` — auditoria Dimensão 2.7."""

    slug: str
    score_2_7: float = Field(ge=0.0, le=10.0)
    subscores_2_7: dict[str, float] = Field(default_factory=dict)
    gaps: list[GapEntry] = Field(default_factory=list)
    top_5_recomendacoes: list[dict] = Field(default_factory=list)
    upgrade_roadmap: dict[str, list[str]] = Field(default_factory=dict)
    quota_tavily_used: int = Field(ge=0, default=0)
    quota_tavily_limit: int = Field(ge=1, default=1000)

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("subscores_2_7")
    @classmethod
    def _validate_subscores_range(cls, v: dict[str, float]) -> dict[str, float]:
        for k, val in v.items():
            if not (0.0 <= val <= 10.0):
                raise ValueError(f"subscore {k!r} fora do range 0-10: {val}")
        return v
