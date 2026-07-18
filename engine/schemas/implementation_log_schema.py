"""
ImplementationLogSchema — output canônico do `#04-Executor-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift), GAP-NEW-021 (gate
automático para próximo bloco — Block 3 consumirá), GAP-NEW-016 (RS rastreados).

Importante: o log é APPEND-friendly por sessão. `blocos` é dict[str, list[StepLogEntry]]
chaveado pela `ordem` do bloco — facilita merge entre sessões isoladas.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator

SHA256_REGEX = re.compile(r"^[a-fA-F0-9]{64}$")
PASSO_ID_REGEX = re.compile(r"^\d+\.\d+$")

PassoStatus = Literal["pendente", "em_andamento", "concluido", "bloqueado", "skip"]
LogStatus = Literal["em_andamento", "concluido", "abortado"]


class StepLogEntry(StrictModel):
    """Estado de execução de um passo individual no log."""

    passo_id: str
    status: PassoStatus
    data_inicio: datetime | None = None
    data_conclusao: datetime | None = None
    hash_arquivos: dict[str, str] = Field(default_factory=dict)
    desvios: str | None = None
    notas: str | None = None

    @field_validator("passo_id")
    @classmethod
    def _validate_passo_id(cls, v: str) -> str:
        if not PASSO_ID_REGEX.match(v):
            raise ValueError(
                f"passo_id inválido: {v!r}. Esperado regex {PASSO_ID_REGEX.pattern}."
            )
        return v

    @field_validator("hash_arquivos")
    @classmethod
    def _validate_sha256_values(cls, v: dict[str, str]) -> dict[str, str]:
        for path, h in v.items():
            if not SHA256_REGEX.match(h):
                raise ValueError(
                    f"hash inválido para {path!r}: esperado sha256 hex (64 chars), "
                    f"recebeu {h!r}"
                )
        return v


class ImplementationLogSchema(TimestampedModel):
    """Log de implementação consolidado pelo `#04-Executor-Agent`."""

    slug: str
    run_id: UUID
    blocos: dict[str, list[StepLogEntry]] = Field(default_factory=dict)
    bloco_atual: int = Field(ge=1, le=16)  # ADR-023: cap ampliado 8→16 (alinhado com SubPlanoSchema/PlanoIndexSchema)
    desvios_globais: list[str] = Field(default_factory=list)
    status_geral: LogStatus

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("blocos")
    @classmethod
    def _validate_block_keys_are_int_str(
        cls, v: dict[str, list[StepLogEntry]]
    ) -> dict[str, list[StepLogEntry]]:
        # v5.0.0/MB-08 (DESC-02): cap das chaves ampliado 8→16, alinhado com
        # `bloco_atual` Field(le=16) (ADR-023 / SubPlanoSchema / PlanoIndexSchema).
        # Antes, logar blocos "9".."16" (MB-09+) falhava em validate_artifact.
        for k in v.keys():
            try:
                ki = int(k)
            except (TypeError, ValueError):
                raise ValueError(
                    f"chave de bloco inválida: {k!r} — deve ser int convertível para str."
                )
            if ki < 1 or ki > 16:
                raise ValueError(f"chave de bloco fora do range 1-16: {k}")
        return v
