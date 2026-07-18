"""ContextBudgetSnapshot + ContextHealthSummary — schemas canônicos de
telemetria runtime de janela LLM (ADR-024, Pipeline A+ v4.3.0).

`ContextBudgetSnapshot` é o output de `helpers._context_budget.ContextBudget.snapshot()`.
`ContextHealthSummary` é o campo opcional `EmitResult.context_health` populado
por `helpers.auto_handoff.emit()` quando `PIPELINE_RUNTIME_TELEMETRY=1` AND
`PIPELINE_CONTEXT_BUDGET=1` estão ambos ativos.

R-08 (extra=forbid): ConfigDict(extra="forbid") LITERAL em ambos schemas.
Defesa anti-leak (RS-PA-008 / R-06): nenhum campo ad-hoc (`prompt_content`,
`output_text`, `api_key`, etc.) pode trafegar via estes schemas — extra=forbid
levanta ValidationError em qualquer tentativa.

R-01 (aditividade): schemas puramente novos; zero mudança em schemas v4.2.0.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ContextBudgetSnapshot(BaseModel):
    """Snapshot imutável de saúde da janela LLM de um agente.

    Produzido por `ContextBudget.snapshot()` (helpers/_context_budget.py).
    Campos obrigatórios validados a cada construção; campo `files_read`
    re-validado por `field_validator` para garantir estrutura interna
    (path/tokens/recorded_at em cada dict).
    """

    model_config = ConfigDict(extra="forbid")

    agent_name: str = Field(min_length=1, max_length=80)
    max_tokens: int = Field(ge=1000)
    tokens_used: int = Field(ge=0)
    files_read: list[dict] = Field(default_factory=list)
    warnings_count: int = Field(ge=0)
    threshold_pct_warned: float = Field(ge=0.0, le=1.0)
    snapshot_at: datetime

    @field_validator("files_read")
    @classmethod
    def _validate_files_read(cls, v: list[dict]) -> list[dict]:
        required_keys = {"path", "tokens", "recorded_at"}
        for i, entry in enumerate(v):
            if not isinstance(entry, dict):
                raise ValueError(
                    f"files_read[{i}] não é dict (tipo={type(entry).__name__})"
                )
            missing = required_keys - set(entry.keys())
            if missing:
                raise ValueError(
                    f"files_read[{i}] não contém chaves obrigatórias: {sorted(missing)}"
                )
            if not isinstance(entry["tokens"], int) or entry["tokens"] < 0:
                raise ValueError(
                    f"files_read[{i}].tokens deve ser int ≥ 0 (recebido {entry['tokens']!r})"
                )
            if not isinstance(entry["path"], str) or not entry["path"]:
                raise ValueError(
                    f"files_read[{i}].path deve ser str não-vazio"
                )
            if not isinstance(entry["recorded_at"], str) or not entry["recorded_at"]:
                raise ValueError(
                    f"files_read[{i}].recorded_at deve ser str ISO-8601 não-vazio"
                )
        return v


class ContextHealthSummary(BaseModel):
    """Sumário enxuto de saúde do contexto LLM — campo opcional em EmitResult.

    Populado por `auto_handoff._compute_context_health()` quando ambos
    `PIPELINE_RUNTIME_TELEMETRY=1` e `PIPELINE_CONTEXT_BUDGET=1` estão ativos
    (ADR-024 + F43-03 do escopo §4.2). Quando flags ausentes, EmitResult
    mantém `context_health=None` (R-01 absoluto).

    Campo `next_agent_estimated_load` é Optional[int] — None quando não
    estimável (default), int ≥ 0 quando o agente atual conhece o cap
    do próximo (carregado de `_context_budget_caps.json`).
    """

    model_config = ConfigDict(extra="forbid")

    tokens_used_pct: float = Field(ge=0.0, le=1.0)
    tokens_remaining_estimate: int = Field(ge=0)
    warnings_count: int = Field(ge=0)
    next_agent_estimated_load: int | None = Field(default=None, ge=0)
