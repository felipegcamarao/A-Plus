"""
EscopoSchema — output canônico do `#01-Brainstorm-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift detectado por
`extra="forbid"`), GAP-NEW-016 (validação de prioridades P0/P1/P2).

R-01 (compat-friendly): permite escopos legados via campos opcionais
e listas com default vazio. Agentes #01 atualizados em Passo 2.3.5
para validar via `EscopoSchema.model_validate(...)` antes de salvar.
"""
from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator

PrioridadeFeature = Literal["P0", "P1", "P2"]
TamanhoProjeto = Literal["SMALL", "MEDIUM", "LARGE"]


class FuncionalidadeEntry(StrictModel):
    """Uma feature documentada no escopo (alvo do MVP ou backlog)."""

    nome: str = Field(min_length=3, max_length=120)
    prioridade: PrioridadeFeature
    descricao: str = Field(min_length=10, max_length=2000)
    fluxo: list[str] = Field(default_factory=list)
    validacoes: list[str] = Field(default_factory=list)
    regras_negocio: list[str] = Field(default_factory=list)


class EscopoSchema(TimestampedModel):
    """Output do `#01-Brainstorm-Agent` — escopo aprovado pelo usuário."""

    slug: str
    nome_projeto: str = Field(min_length=3, max_length=100)
    mvp: list[str] = Field(default_factory=list)
    funcionalidades_completas: list[FuncionalidadeEntry] = Field(default_factory=list)
    tamanho_classificado: TamanhoProjeto
    perguntas_pendentes: list[str] = Field(default_factory=list)
    decisoes_aprovadas: list[str] = Field(default_factory=list)

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("mvp")
    @classmethod
    def _validate_mvp_features_listed(cls, v: list[str]) -> list[str]:
        """Cada slug em `mvp` deve ser canônico (lowercase + hífen)."""
        for item in v:
            slug_validator(item)
        return v
