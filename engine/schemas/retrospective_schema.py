"""
RetrospectiveSchema — output canônico do `#12-Retrospective-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift), GAP-NEW-009 (memória
procedural — workflows propostos para `workflows.md` em v4.0); REL-05.4
(`memoria_aplicada` — julgamento declarado de uso da memória, decisão D-09).
"""
from __future__ import annotations

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator
from .safelog_schema import MEMORY_ID_TOKEN_REGEX


class MemoriaAplicadaItem(StrictModel):
    """UMA entrada de memória que influenciou decisões do ciclo (D-09/M3).

    Applied é JULGAMENTO DECLARADO pela Retrospective — nunca auto-detectado
    (LLM-judge/grep rejeitados no escopo). A justificativa é 1 linha e fica no
    ARTEFATO; ao safelog cross-projeto só vão os ids (RS-TEL-003/ADR-041).
    """

    id: str
    justificativa: str = Field(min_length=5, max_length=240)

    @field_validator("id")
    @classmethod
    def _id_token(cls, v: str) -> str:
        if not MEMORY_ID_TOKEN_REGEX.match(v):
            raise ValueError(
                f"id de memória inválido: {v[:80]!r} — esperado token "
                f"{MEMORY_ID_TOKEN_REGEX.pattern} (uuid/slug curto, sem prosa)"
            )
        return v

    @field_validator("justificativa")
    @classmethod
    def _justificativa_uma_linha(cls, v: str) -> str:
        if "\n" in v or "\r" in v:
            raise ValueError("justificativa deve ter exatamente 1 linha")
        return v


class RetrospectiveSchema(TimestampedModel):
    """Output do `#12-Retrospective-Agent` — fechamento do projeto."""

    slug: str
    score_pipeline: dict[str, float] = Field(default_factory=dict)
    score_global: float = Field(ge=0.0, le=10.0)
    licoes_aprendidas: list[str] = Field(default_factory=list)
    backlog_gerado: list[str] = Field(default_factory=list)
    patterns_propostos: list[str] = Field(default_factory=list)
    antipatterns_propostos: list[str] = Field(default_factory=list)
    workflows_propostos: list[str] = Field(default_factory=list)
    artefatos_validados: dict[str, bool] = Field(default_factory=dict)
    # REL-05.4 (D-09): ids de memória surfaced que influenciaram decisões,
    # com 1 linha de justificativa cada. OPCIONAL — retros legadas continuam
    # válidas (default lista vazia). O trilho do gate da fase 7 emite o evento
    # memory_applied no safelog a partir deste campo (só ids).
    memoria_aplicada: list[MemoriaAplicadaItem] = Field(default_factory=list)

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("score_pipeline")
    @classmethod
    def _validate_score_pipeline_range(cls, v: dict[str, float]) -> dict[str, float]:
        for fase, score in v.items():
            if not (0.0 <= score <= 10.0):
                raise ValueError(
                    f"score da fase {fase!r} fora do range 0-10: {score}"
                )
        return v
