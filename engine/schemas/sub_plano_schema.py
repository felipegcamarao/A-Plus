"""
SubPlanoSchema — sub-plano individual da suíte do `#03-Plan-Agent v3.0.0+`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift), GAP-NEW-021 (gate
automático "Bloco N+1 só inicia após Bloco N marcado ✅" — Block 3 usa).

RS-013 (defesa contra path traversal): campos `dependencias` e
`pre_requisitos` são strings opacas (não paths) — não permitem traversal.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel

PASSO_ID_REGEX = re.compile(r"^\d+\.\d+$")

ExecutorTipo = Literal[
    "implementation-executor (#04)",
    "usuário (manual)",
    "test-generator (#05) ou usuário (manual)",
    "security-agent (#06)",
    "staff-agent (#07)",
    "sentinel-agent (#09)",
]


class PassoEntry(StrictModel):
    """Um passo executável do sub-plano."""

    numero: str
    titulo: str = Field(min_length=3, max_length=200)
    executado_por: ExecutorTipo
    tempo_estimado: str = Field(min_length=1, max_length=40)
    dependencias: list[str] = Field(default_factory=list)
    objetivo: str = Field(min_length=10, max_length=4000)
    modo_execucao: str = Field(min_length=1, max_length=400)
    tarefas: list[str] = Field(default_factory=list)
    arquivos: list[str] = Field(default_factory=list)
    criterio_conclusao: list[str] = Field(min_length=1)
    testes_necessarios: list[str] = Field(default_factory=list)

    @field_validator("numero")
    @classmethod
    def _validate_numero(cls, v: str) -> str:
        if not PASSO_ID_REGEX.match(v):
            raise ValueError(
                f"numero do passo inválido: {v!r}. Esperado regex {PASSO_ID_REGEX.pattern}."
            )
        return v

    @field_validator("dependencias")
    @classmethod
    def _validate_dependencias(cls, v: list[str]) -> list[str]:
        for d in v:
            if d in {"", "None", "—"}:
                continue
            if not PASSO_ID_REGEX.match(d):
                raise ValueError(
                    f"dependencia inválida: {d!r}. Esperado regex {PASSO_ID_REGEX.pattern} "
                    "(ex: 1.3, 2.1)."
                )
        return v


class SubPlanoSchema(StrictModel):
    """Sub-plano individual `NN-[bloco].md` da suíte."""

    ordem: int = Field(ge=1, le=16)  # ADR-023: cap ampliado 8→16 (suítes LARGE, Pipeline A+ Pós-v4)
    bloco_tematico: str = Field(min_length=3, max_length=200)
    manifesto_path: Path
    pre_requisitos: list[str] = Field(default_factory=list)
    passos_cobertos: str = Field(min_length=1, max_length=40)
    estimativa: str = Field(min_length=1, max_length=80)
    versao_alvo: str
    objetivo_bloco: str = Field(min_length=50, max_length=2000)
    contexto_minimo: dict = Field(default_factory=dict)
    passos: list[PassoEntry] = Field(min_length=1)
    criterio_conclusao_bloco: list[str] = Field(min_length=1)
    handoff_proximo: str = Field(min_length=1)
