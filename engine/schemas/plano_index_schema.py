"""
PlanoIndexSchema — manifesto canônico da suíte de planos do `#03-Plan-Agent v3.0.0+`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift), GAP-NEW-016 (mapeamento RS).

Convenção: ADRs vivem APENAS no manifesto. Sub-planos referenciam por ID,
nunca duplicam o conteúdo (ver 00-INDEX.md desta evolução).
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator
from .context_schema import ADRStatus, StackEntry

ADR_ID_REGEX = re.compile(r"^ADR-\d{3}$")
TamanhoProjeto = Literal["SMALL", "MEDIUM", "LARGE"]


class ADREntry(StrictModel):
    """Architecture Decision Record (Michael Nygard)."""

    id: str
    titulo: str = Field(min_length=3, max_length=200)
    data: date
    status: ADRStatus
    contexto: str = Field(min_length=10, max_length=4000)
    decisao: str = Field(min_length=10, max_length=4000)
    alternativas: list[dict] = Field(default_factory=list)
    consequencias_positivas: list[str] = Field(default_factory=list)
    consequencias_negativas: list[str] = Field(default_factory=list)
    criterio_revisao: str = Field(min_length=10, max_length=2000)

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not ADR_ID_REGEX.match(v):
            raise ValueError(
                f"ADR id inválido: {v!r}. Esperado regex {ADR_ID_REGEX.pattern}."
            )
        return v


class MilestoneBlockRef(StrictModel):
    """Linha da tabela 'ORDEM DE EXECUÇÃO DOS MILESTONE BLOCKS'."""

    ordem: int = Field(ge=1, le=16)  # ADR-023: cap ampliado 8→16 (alinhado com SubPlanoSchema.ordem)
    sub_plano_path: Path
    bloco_tematico: str = Field(min_length=3, max_length=200)
    versao_alvo: str
    passos_count: int = Field(ge=1)
    pre_requisitos: list[str] = Field(default_factory=list)
    estimativa: str = Field(min_length=1, max_length=80)


class RSMappingEntry(StrictModel):
    """Linha do mapeamento RS-XXX → sub-plano + passo."""

    rs_id: str
    heranca: str
    sub_plano: str
    passo: str
    criterio_resumido: str


class PlanoIndexSchema(TimestampedModel):
    """Manifesto da suíte (`00-INDEX.md` do `#03-Plan-Agent v3.0.0+`)."""

    slug: str
    tamanho_projeto: TamanhoProjeto
    total_milestone_blocks: int = Field(ge=1, le=16)  # ADR-023: cap ampliado 8→16 (Pipeline A+ Pós-v4 = 11 blocks)
    total_passos: int = Field(ge=1)
    resumo_executivo: str = Field(min_length=100, max_length=4000)
    status_inputs: dict[str, str] = Field(default_factory=dict)
    restricoes: list[str] = Field(default_factory=list)
    stack_consolidada: list[StackEntry] = Field(default_factory=list)
    adrs: list[ADREntry] = Field(default_factory=list)
    modelo_dados: str = Field(min_length=10)
    ordem_execucao: list[MilestoneBlockRef]
    mapeamento_rs: list[RSMappingEntry] = Field(default_factory=list)

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("ordem_execucao")
    @classmethod
    def _validate_ordem_unique_and_sequential(
        cls, v: list[MilestoneBlockRef]
    ) -> list[MilestoneBlockRef]:
        ordens = [m.ordem for m in v]
        if len(set(ordens)) != len(ordens):
            raise ValueError(f"ordem_execucao tem ordens duplicadas: {ordens}")
        if sorted(ordens) != list(range(1, len(ordens) + 1)):
            raise ValueError(
                f"ordem_execucao deve ser 1..N sequencial. Recebido: {sorted(ordens)}"
            )
        return v
