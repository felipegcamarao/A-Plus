"""
ReviewReportSchema — output canônico do `#11-Review-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift).

6 dimensões canônicas do Review (A: requisitos, B: arquitetura, C: implementação,
D: testes, E: segurança, F: observabilidade).
"""
from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator

DimensaoReview = Literal["A", "B", "C", "D", "E", "F"]


class ReviewReportSchema(TimestampedModel):
    """Output do `#11-Review-Agent`."""

    slug: str
    dimensoes: dict[DimensaoReview, float] = Field(default_factory=dict)
    score_global: float = Field(ge=0.0, le=10.0)
    gaps: list[str] = Field(default_factory=list)
    recomendacoes: list[str] = Field(default_factory=list)
    aprovado: bool = False

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("dimensoes")
    @classmethod
    def _validate_dimension_scores(
        cls, v: dict[DimensaoReview, float]
    ) -> dict[DimensaoReview, float]:
        for dim, score in v.items():
            if not (0.0 <= score <= 10.0):
                raise ValueError(
                    f"score da dimensão {dim!r} fora do range 0-10: {score}"
                )
        return v
