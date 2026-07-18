"""
StaffReviewSchema — output canônico do `#08-Staff-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift).

Recomendações são ranqueadas por blast_radius (alcance) e esforço
(via dimensão `prioridade` calculada).
"""
from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator

PrioridadeRec = Literal["P0", "P1", "P2", "P3"]
EsforcoRec = Literal["XS", "S", "M", "L", "XL"]
BlastRadius = Literal["projeto", "modulo", "componente", "linha"]


class RecommendationEntry(StrictModel):
    """Recomendação ranqueada do Staff."""

    titulo: str = Field(min_length=3, max_length=200)
    descricao: str = Field(min_length=10, max_length=4000)
    prioridade: PrioridadeRec
    esforco: EsforcoRec
    blast_radius: BlastRadius
    arquivos_afetados: list[str] = Field(default_factory=list)


class StaffReviewSchema(TimestampedModel):
    """Output do `#08-Staff-Agent`."""

    slug: str
    pontos_fortes: list[str] = Field(default_factory=list)
    pontos_criticos: list[str] = Field(default_factory=list)
    recomendacoes: list[RecommendationEntry] = Field(default_factory=list)
    score_global: float = Field(ge=0.0, le=10.0)
    aprovado: bool

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)
