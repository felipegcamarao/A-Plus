"""cycle_state.py — estado persistido do ciclo do orquestrador /pipeline (REL-04.3 / ADR-073).

O orquestrador determinístico `/pipeline` (skill) dirige as 7 fases da Pipeline A+ v6
sem copy-paste manual. Este schema é a NOTA ESTRUTURADA EXTERNA da tríade long-horizon
(compaction + notas externas + subagents): persistido em `<slug>/pipeline-state.json`,
torna o ciclo RETOMÁVEL entre sessões (`/pipeline resume`).

Aditivo (R-01): NÃO toca `PHASE_LABELS` nem o lockstep da engine. Define seu próprio
vocabulário de 7 fases v6 (`PHASE_SEQUENCE_V6`) — a reconciliação com `PHASE_LABELS`
(consolidação 13→7) acontece no C12/REL-04.4. Até lá, o orquestrador opera sobre este
schema e a engine segue com 13 labels para compat de leitura v5.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, slug_validator

#: As 7 fases canônicas da Pipeline A+ v6, em ordem de execução (SSOT do orquestrador).
#: fase 5 (`verify`) é o ponto de fan-in test ∥ security.
PHASE_SEQUENCE_V6: tuple[str, ...] = (
    "spec",
    "threat",
    "plan",
    "execute",
    "verify",
    "review",
    "retrospective",
)

#: Os 3 pontos de gate humano (ADR-015): fim-Spec (escopo), fim-Plan (execução),
#: Retrospective (encerramento). Fora destes, os gates são verificação automática.
HUMAN_GATE_PHASES: frozenset[str] = frozenset({"spec", "plan", "retrospective"})

#: Estados possíveis do ciclo.
CycleStatus = Literal["running", "awaiting_human", "blocked", "done"]

#: Veredito de um gate de fase.
GateOutcome = Literal["pending", "passed", "blocked"]


class PhaseResult(StrictModel):
    """Resultado do gate de UMA fase (verificação automática ou humana)."""

    phase: str
    outcome: GateOutcome = "pending"
    #: Sub-resultados nomeados (ex.: verify → {"test": "passed", "security": "passed"}).
    subresults: dict[str, GateOutcome] = Field(default_factory=dict)
    #: ErrorCode canônico quando `outcome == "blocked"` (helpers._error_codes.ErrorCode).
    error_code: str | None = None
    #: Aprovação humana textual registrada (só nas fases de HUMAN_GATE_PHASES).
    human_approval: str | None = None
    detail: str = ""

    @field_validator("phase")
    @classmethod
    def _phase_known(cls, v: str) -> str:
        if v not in PHASE_SEQUENCE_V6:
            raise ValueError(
                f"fase desconhecida: {v!r}. Esperado uma de {PHASE_SEQUENCE_V6}."
            )
        return v


class CycleState(StrictModel):
    """Estado retomável do ciclo `/pipeline` — persistido em pipeline-state.json."""

    slug: str
    #: Índice 1..7 da fase corrente (1 = spec … 7 = retrospective).
    fase_atual: int = Field(ge=1, le=len(PHASE_SEQUENCE_V6))
    status: CycleStatus = "running"
    #: Histórico de resultados por fase (chave = nome da fase v6).
    results: dict[str, PhaseResult] = Field(default_factory=dict)
    schema_version: str = "6.0.0"
    created_at: datetime
    updated_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def _slug_ok(cls, v: str) -> str:
        return slug_validator(v)

    # ── navegação (puro, sem I/O) ─────────────────────────────────────────
    @property
    def current_phase_name(self) -> str:
        return PHASE_SEQUENCE_V6[self.fase_atual - 1]

    @property
    def is_human_gate(self) -> bool:
        return self.current_phase_name in HUMAN_GATE_PHASES

    @property
    def is_terminal_phase(self) -> bool:
        return self.fase_atual == len(PHASE_SEQUENCE_V6)

    def next_phase_name(self) -> str | None:
        """Nome da próxima fase, ou None se a corrente é terminal."""
        if self.is_terminal_phase:
            return None
        return PHASE_SEQUENCE_V6[self.fase_atual]
