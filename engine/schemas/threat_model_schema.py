"""
ThreatModelSchema — output canônico do `#02-Threat-Model-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-016 (rastreabilidade
threat→RS), GAP-NEW-002 (drift detectado).

`RSDetailEntry` estende `RSEntry` (de context_schema) adicionando o
campo `vinculado_a` que lista os IDs das threats que o RS mitiga.
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator
from .context_schema import RSEntry

THREAT_ID_REGEX = re.compile(r"^AT-\d{2}$")
StrideCategory = Literal["S", "T", "R", "I", "D", "E"]


class ThreatEntry(StrictModel):
    """Ameaça catalogada (ID AT-NN, categoria STRIDE, score DREAD)."""

    id: str
    nome: str = Field(min_length=3, max_length=120)
    stride: StrideCategory
    descricao: str = Field(min_length=10, max_length=2000)
    dread_3: int = Field(ge=1, le=10)
    dread_5: int = Field(ge=1, le=50)

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not THREAT_ID_REGEX.match(v):
            raise ValueError(
                f"AT id inválido: {v!r}. Esperado regex {THREAT_ID_REGEX.pattern}."
            )
        return v


class RSDetailEntry(RSEntry):
    """RSEntry estendido com `vinculado_a` (lista de IDs AT-NN mitigados)."""

    vinculado_a: list[str] = Field(default_factory=list)

    @field_validator("vinculado_a")
    @classmethod
    def _validate_vinculado_a(cls, v: list[str]) -> list[str]:
        for ref in v:
            if not THREAT_ID_REGEX.match(ref):
                raise ValueError(
                    f"vinculado_a contém ID inválido: {ref!r}. "
                    f"Esperado regex {THREAT_ID_REGEX.pattern}."
                )
        return v


class ThreatModelSchema(TimestampedModel):
    """Output do `#02-Threat-Model-Agent`."""

    slug: str
    escopo_resumo: str = Field(min_length=100, max_length=2000)
    assets_protegidos: list[str] = Field(default_factory=list)
    atores: list[str] = Field(default_factory=list)
    threats: list[ThreatEntry] = Field(default_factory=list)
    requisitos_seguranca: list[RSDetailEntry] = Field(default_factory=list)
    aprovado: bool = False

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)
