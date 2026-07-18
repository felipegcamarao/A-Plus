"""
PlanOrchestratorState — schema-bridge intra-orquestrador do `#03-Plan-Agent`
decomposto condicionalmente (>6 sub-planos) em 3 sub-agentes (ADR-027).

ADR-027 (Pipeline A+ v4.4.0, F44-03 — sub-plano 05 da suíte v4.3-v4.5):
o agente monolítico #03-Plan-Agent.md é refatorado em orquestrador-roteador
≤200 linhas que avalia `PlanoIndexSchema.total_milestone_blocks`:
- `> 6`: decompõe em 3 sub-agentes (03a-wbs + [03b-rs-adr-matrix ‖ 03c-gate-release])
  com handoff por arquivos únicos (`wbs-draft.json`, `rs-adr-matrix.json`,
  `gate-release.json`) na raiz do projeto — RS-PA-014 (append-only, sem escritas
  concorrentes).
- `<= 6`: preserva fluxo monolítico atual (cláusula §13.11 OPT-IN POR ROTEAMENTO
  do escopo — backward-compat R-12).

ADR-009 (padrão de decomposição original, replicado aqui): orquestrador
< 200 linhas + sub-agentes < 5KB com handoff JSON validado por schema
Pydantic. `BrainstormStateSchema` é o ancestral semântico deste arquivo.

`PlanoIndexSchema` (engine/schemas/plano_index_schema.py) permanece
INALTERADO (cláusula §13.2 do escopo) — este schema-bridge NÃO o substitui,
apenas carrega o estado intermediário entre sub-agentes paralelos. Saída final
do orquestrador continua sendo o `00-INDEX.md` canônico validado por
`PlanoIndexSchema`.

Cap orçamentário: `PlanOrchestratorState.model_dump_json()` ≤ 1500 tokens
(padrão BrainstormStateSchema/ADR-009 — substancialmente abaixo do cap 2500
do `HandoffSchema` canônico ADR-014, R-11).

Cláusula §13.4 do escopo (RS-PA-002): cada sub-agente .md que produz um dos
3 outputs DEVE embutir LITERALMENTE o bloco "PROTOCOLO DAS 3 ZONAS
ESTRUTURAIS" do `isolation_protocol.md` — este schema codifica APENAS o
contrato de DADOS; a regra de embedding fica no .md.

R-08 LITERAL: `model_config = ConfigDict(extra='forbid')` em cada classe
(StrictModel base).
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import ConfigDict, Field, field_validator

from ._base import StrictModel

# ---------------------------------------------------------------------------
# Regex canônicos (locais a este schema; RS-* e ADR-* têm escopo geral aqui)
# ---------------------------------------------------------------------------

_RS_ID_REGEX = re.compile(r"^RS-[A-Z]{1,4}-\d{3}$")
_ADR_ID_REGEX = re.compile(r"^ADR-\d{3}$")
_PASSO_REGEX = re.compile(r"^\d+\.\d+$")
_GR_ID_REGEX = re.compile(r"^GR-[A-Za-z0-9]{2,8}-\d{2}$")
_UUID4_REGEX = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)

PlanOrchestratorPhase = Literal[
    "wbs",
    "rs_adr_matrix",
    "gate_release",
    "consolidado",
]

PlanTriggerReason = Literal[
    "monolitico_<=6",
    "decomposto_>6",
]


def _validate_uuid4(v: str) -> str:
    if not isinstance(v, str):
        raise ValueError(f"uuid deve ser str, recebeu {type(v).__name__}")
    if not _UUID4_REGEX.match(v):
        raise ValueError(
            f"orchestrator_id inválido: {v!r}. Esperado UUID4 canônico."
        )
    return v


# ---------------------------------------------------------------------------
# 03a — WBSDraftSchema
# ---------------------------------------------------------------------------


class MilestoneBlockDraft(StrictModel):
    """Bloco temático preliminar dentro do WBS (rascunho 03a)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    ordem: int = Field(ge=1, le=16)  # ADR-023 cap INALTERADO
    bloco_tematico: str = Field(min_length=3, max_length=200)
    versao_alvo: str = Field(min_length=1, max_length=40)
    passos_estimados: int = Field(ge=1, le=20)
    dependencias_blocos: list[int] = Field(default_factory=list, max_length=16)
    paralelizavel_com: list[int] = Field(default_factory=list, max_length=16)


class WBSDraftSchema(StrictModel):
    """Output canônico do sub-agente `03a-wbs.md` (Work Breakdown Structure)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    orchestrator_id: str
    sprint_count: int = Field(ge=1, le=8)
    milestone_blocks: list[MilestoneBlockDraft] = Field(
        min_length=1, max_length=16
    )
    generated_at: datetime

    @field_validator("orchestrator_id")
    @classmethod
    def _validate_orch_id(cls, v: str) -> str:
        return _validate_uuid4(v)


# ---------------------------------------------------------------------------
# 03b — RSADRMatrixSchema
# ---------------------------------------------------------------------------


class MatrixEntry(StrictModel):
    """Linha da matriz RS × ADR × passo (output 03b)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    rs_id: str
    adr_id: str
    sub_plano_ordem: int = Field(ge=1, le=16)
    passo: str

    @field_validator("rs_id")
    @classmethod
    def _validate_rs(cls, v: str) -> str:
        if not _RS_ID_REGEX.match(v):
            raise ValueError(
                f"rs_id inválido: {v!r}. Esperado regex {_RS_ID_REGEX.pattern}."
            )
        return v

    @field_validator("adr_id")
    @classmethod
    def _validate_adr(cls, v: str) -> str:
        if not _ADR_ID_REGEX.match(v):
            raise ValueError(
                f"adr_id inválido: {v!r}. Esperado regex {_ADR_ID_REGEX.pattern}."
            )
        return v

    @field_validator("passo")
    @classmethod
    def _validate_passo(cls, v: str) -> str:
        if not _PASSO_REGEX.match(v):
            raise ValueError(
                f"passo inválido: {v!r}. Esperado regex {_PASSO_REGEX.pattern}."
            )
        return v


class RSADRMatrixSchema(StrictModel):
    """Output canônico do sub-agente `03b-rs-adr-matrix.md`."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    orchestrator_id: str
    total_rs_mapeados: int = Field(ge=0)
    total_adrs_mapeados: int = Field(ge=0)
    matriz_entries: list[MatrixEntry] = Field(
        default_factory=list, max_length=200
    )
    cobertura_pct: float = Field(ge=0.0, le=1.0)

    @field_validator("orchestrator_id")
    @classmethod
    def _validate_orch_id(cls, v: str) -> str:
        return _validate_uuid4(v)


# ---------------------------------------------------------------------------
# 03c — GateReleaseSchema
# ---------------------------------------------------------------------------


class GateCriterion(StrictModel):
    """Critério binário de Gate Release (output 03c)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str
    descricao: str = Field(min_length=10, max_length=500)
    fiscalizado_em_passo: str
    smoke_real: bool

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not _GR_ID_REGEX.match(v):
            raise ValueError(
                f"GateCriterion id inválido: {v!r}. "
                f"Esperado regex {_GR_ID_REGEX.pattern}."
            )
        return v

    @field_validator("fiscalizado_em_passo")
    @classmethod
    def _validate_passo(cls, v: str) -> str:
        if not _PASSO_REGEX.match(v):
            raise ValueError(
                f"fiscalizado_em_passo inválido: {v!r}. "
                f"Esperado regex {_PASSO_REGEX.pattern}."
            )
        return v


class GateReleaseSchema(StrictModel):
    """Output canônico do sub-agente `03c-gate-release.md`."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    orchestrator_id: str
    versao_alvo: str = Field(min_length=1, max_length=40)
    total_criterios: int = Field(ge=1, le=50)
    criterios_binarios: list[GateCriterion] = Field(min_length=1, max_length=50)
    versao_gate_count: dict[str, int] = Field(default_factory=dict)

    @field_validator("orchestrator_id")
    @classmethod
    def _validate_orch_id(cls, v: str) -> str:
        return _validate_uuid4(v)


# ---------------------------------------------------------------------------
# PlanOrchestratorState (handoff intra-#03 decomposto, ≤1500 tokens)
# ---------------------------------------------------------------------------


class PlanOrchestratorState(StrictModel):
    """Estado canônico compartilhado entre `03a/03b/03c` durante decomposição.

    Cap orçamentário (R-11, padrão BrainstormStateSchema/ADR-009): este modelo
    serializado em JSON ≤ 1500 tokens em payload realista. NÃO substitui o
    HandoffSchema canônico (cap 2500, INALTERADO).

    RS-PA-014: sub-agentes 03b e 03c spawnam EM PARALELO via Task tool
    (ADR-021). Para evitar escritas concorrentes em mesmo arquivo:
    - Cada sub-agente persiste APENAS seu próprio output em UM arquivo único
      (wbs-draft.json / rs-adr-matrix.json / gate-release.json).
    - Este estado é montado pelo orquestrador APÓS as 3 escritas (append-only
      lógico do ponto de vista do schema-bridge).
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    orchestrator_id: str
    phase: PlanOrchestratorPhase
    trigger_reason: PlanTriggerReason
    total_milestone_blocks: int = Field(ge=1, le=16)
    wbs_result: WBSDraftSchema | None = None
    rs_adr_matrix_result: RSADRMatrixSchema | None = None
    gate_release_result: GateReleaseSchema | None = None
    token_budget_usado: int = Field(ge=0, le=1500)

    @field_validator("orchestrator_id")
    @classmethod
    def _validate_orch_id(cls, v: str) -> str:
        return _validate_uuid4(v)
