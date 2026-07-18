"""
SentinelOrchestratorState — schema-bridge intra-#10 (Pipeline A+ v4.4.0).

ADR-025 (esboço — canonização Bloco 13): decompõe `#10-Sentinel-Agent` em
orquestrador <=200 linhas + 4 sub-agentes <5KB (10a..10d). Cada sub-agente
produz um sub-schema (Inventory / WebFindings / GapAnalysis / Score) que o
orquestrador consolida em `SentinelOrchestratorState`. Este state é
opaco para `auto_handoff.emit()` top-level — vive apenas dentro do
orquestrador (sub-handoff intra-agente; ADR-014 cap externo 2500 tokens
INALTERADO; este state tem cap próprio ≤1500 tokens, ADR-009 / replica
`BrainstormStateSchema`).

Cobertura:
- RS-PA-001: `_validate_handoff` invocado pre-write (responsabilidade do
  orquestrador + 4 sub-agentes; este schema é insumo).
- RS-PA-013: pesos canônicos preservados literalmente das 6 subdimensões
  Dim 2.7 do Sentinel v1.0.3 (2.7.1=0.20 / 2.7.2=0.15 / 2.7.3=0.15 /
  2.7.4=0.20 / 2.7.5=0.15 / 2.7.6=0.15; soma=1.00).
- RS-PA-014: schema-bridge append-only; cada sub-schema gravado uma vez
  pelo orquestrador, sem write-races entre sub-agentes paralelos.
- Cláusula §13.7 do escopo: campos `prompt_content`, `output_text`,
  `api_key`, `secret`, `*_token` rejeitados em TODOS os sub-schemas via
  `extra="forbid"` + `model_validator` anti-leak heurístico.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from pydantic import (
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from ._base import StrictModel

# ──────────────────────────────────────────────────────────────────────
# Constantes canônicas
# ──────────────────────────────────────────────────────────────────────

#: Pesos canônicos das 6 subdimensões Dim 2.7 do Sentinel v1.0.3.
#: NÃO alterar — `_validate_pesos_canonicos` enforça (RS-PA-013).
PESOS_DIM_27_CANONICOS: dict[str, float] = {
    "2.7.1": 0.20,  # Prompt Engineering Quality
    "2.7.2": 0.15,  # Output Validation Pipeline
    "2.7.3": 0.15,  # Agent Memory Architecture
    "2.7.4": 0.20,  # Meta-Harness Compliance
    "2.7.5": 0.15,  # Agentic Risk Profile (OWASP Agentic)
    "2.7.6": 0.15,  # LLM Observability
}

#: Heurística anti-leak: campos com estes nomes ou sufixos são rejeitados
#: em QUALQUER sub-schema (cláusula §13.7 do escopo). `extra="forbid"`
#: do Pydantic v2 já bloqueia em coleta normal; este validator adiciona
#: defense-in-depth via `model_validate` quando alguém tenta passar dict.
ANTI_LEAK_FIELD_NAMES: frozenset[str] = frozenset(
    {"prompt_content", "output_text", "api_key", "secret"}
)
ANTI_LEAK_FIELD_SUFFIXES: tuple[str, ...] = ("_token",)

#: Cap intra-handoff (sub-handoff intra-#09). ADR-009 replica BrainstormState.
#: HandoffSchema externo (ADR-014) preserva 2500 tokens — inalterado.
CAP_INTRA_HANDOFF_TOKENS: int = 1500

#: Campos canônicos esperados em cada finding Tavily (sub-agente 10b).
TAVILY_FINDING_REQUIRED_KEYS: frozenset[str] = frozenset(
    {"url", "title", "snippet", "published_date", "source_type"}
)


# ──────────────────────────────────────────────────────────────────────
# Validators auxiliares (reuso entre sub-schemas)
# ──────────────────────────────────────────────────────────────────────


def _validate_utc_datetime(v: datetime) -> datetime:
    """Datetime DEVE ter tzinfo e estar em UTC (offset 0)."""
    if v.tzinfo is None:
        raise ValueError(
            "datetime sem tzinfo é proibido — exigido tzinfo=UTC "
            "(use datetime.now(timezone.utc))."
        )
    offset = v.utcoffset()
    if offset is None or offset.total_seconds() != 0:
        raise ValueError(
            f"datetime fora de UTC: offset={offset}. Use datetime.now(timezone.utc)."
        )
    return v


def _validate_no_leak_fields(values: Any) -> Any:
    """Rejeita campos com nomes/sufixos anti-leak (cláusula §13.7)."""
    if not isinstance(values, dict):
        return values
    for key in values:
        if key in ANTI_LEAK_FIELD_NAMES:
            raise ValueError(
                f"campo proibido (anti-leak §13.7): {key!r}"
            )
        if any(key.endswith(suf) for suf in ANTI_LEAK_FIELD_SUFFIXES):
            raise ValueError(
                f"campo proibido (anti-leak §13.7 — sufixo *_token): {key!r}"
            )
    return values


# ──────────────────────────────────────────────────────────────────────
# Sub-schema 1 — SentinelInventorySchema (output de 10a-inventario)
# ──────────────────────────────────────────────────────────────────────


class SentinelInventorySchema(StrictModel):
    """Output canônico de `agents/10-sentinel/10a-inventario.md` (Fase F04).

    Contagens superficiais do projeto-alvo + lista de arquivos
    inventariados. Cap implícito via `SentinelOrchestratorState` ≤1500
    tokens (caps por campo abaixo).
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    project_slug: str = Field(min_length=1, max_length=80)
    inventory_files: list[Path] = Field(min_length=1, max_length=500)
    agent_count: int = Field(ge=0)
    helper_count: int = Field(ge=0)
    schema_count: int = Field(ge=0)
    adr_count: int = Field(ge=0)
    inventory_completed_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _no_leak(cls, values: Any) -> Any:
        return _validate_no_leak_fields(values)

    @field_validator("inventory_completed_at")
    @classmethod
    def _utc_only(cls, v: datetime) -> datetime:
        return _validate_utc_datetime(v)


# ──────────────────────────────────────────────────────────────────────
# Sub-schema 2 — SentinelWebFindingsSchema (output de 10b-web-search)
# ──────────────────────────────────────────────────────────────────────


class SentinelWebFindingsSchema(StrictModel):
    """Output canônico de `agents/10-sentinel/10b-web-search.md` (Fase F05).

    M44-B: ≥3 queries (mínimo) e ≤12 queries (target cobertura paralela).
    Cada finding deve conter as 5 chaves canônicas (url+title+snippet+
    published_date+source_type) — `_validate_findings_keys` enforça.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    queries_executed: list[str] = Field(min_length=3, max_length=12)
    tavily_findings: list[dict] = Field(default_factory=list, max_length=120)
    ddg_fallback_used: bool = False
    quota_remaining: int = Field(ge=0, default=1000)
    search_completed_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _no_leak(cls, values: Any) -> Any:
        return _validate_no_leak_fields(values)

    @field_validator("search_completed_at")
    @classmethod
    def _utc_only(cls, v: datetime) -> datetime:
        return _validate_utc_datetime(v)

    @field_validator("tavily_findings")
    @classmethod
    def _validate_findings_keys(cls, v: list[dict]) -> list[dict]:
        for idx, finding in enumerate(v):
            keys = set(finding.keys())
            missing = TAVILY_FINDING_REQUIRED_KEYS - keys
            if missing:
                raise ValueError(
                    f"finding[{idx}] faltam chaves canônicas: "
                    f"{sorted(missing)} (esperadas: "
                    f"{sorted(TAVILY_FINDING_REQUIRED_KEYS)})"
                )
        return v


# ──────────────────────────────────────────────────────────────────────
# Sub-schema 3 — SentinelGapAnalysisSchema (output de 10c-gap-analysis)
# ──────────────────────────────────────────────────────────────────────


class SentinelGapAnalysisSchema(StrictModel):
    """Output canônico de `agents/10-sentinel/10c-gap-analysis.md` (Fase F06).

    3 sub-sub-tasks paralelas: práticas novas / antipadrões / tech
    superada. Output consolidado pelo orquestrador.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    praticas_novas: list[dict] = Field(default_factory=list, max_length=100)
    antipadroes: list[dict] = Field(default_factory=list, max_length=100)
    tech_superada: list[dict] = Field(default_factory=list, max_length=100)
    gap_log_path: Path
    analysis_completed_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _no_leak(cls, values: Any) -> Any:
        return _validate_no_leak_fields(values)

    @field_validator("analysis_completed_at")
    @classmethod
    def _utc_only(cls, v: datetime) -> datetime:
        return _validate_utc_datetime(v)


# ──────────────────────────────────────────────────────────────────────
# Sub-schema 4 — SentinelScoreSchema (output de 10d-score-dim27)
# ──────────────────────────────────────────────────────────────────────


class SentinelScoreSchema(StrictModel):
    """Output canônico de `agents/10-sentinel/10d-score-dim27.md` (Fase F07).

    Score Dim 2.7 com 6 subdimensões + pesos canônicos (preservados
    literalmente do Sentinel v1.0.3 — RS-PA-013).
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    score_dim_2_7: float = Field(ge=0.0, le=10.0)
    subscore_2_7_1: float = Field(ge=0.0, le=10.0)
    subscore_2_7_2: float = Field(ge=0.0, le=10.0)
    subscore_2_7_3: float = Field(ge=0.0, le=10.0)
    subscore_2_7_4: float = Field(ge=0.0, le=10.0)
    subscore_2_7_5: float = Field(ge=0.0, le=10.0)
    subscore_2_7_6: float = Field(ge=0.0, le=10.0)
    pesos: dict[str, float] = Field(default_factory=lambda: dict(PESOS_DIM_27_CANONICOS))
    score_computed_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _no_leak(cls, values: Any) -> Any:
        return _validate_no_leak_fields(values)

    @field_validator("score_computed_at")
    @classmethod
    def _utc_only(cls, v: datetime) -> datetime:
        return _validate_utc_datetime(v)

    @field_validator("pesos")
    @classmethod
    def _validate_pesos_canonicos(cls, v: dict[str, float]) -> dict[str, float]:
        # RS-PA-013 — pesos canônicos PRESERVADOS LITERALMENTE.
        for key, expected in PESOS_DIM_27_CANONICOS.items():
            if key not in v:
                raise ValueError(
                    f"Peso canônico {key!r} ausente — RS-PA-013."
                )
            if abs(v[key] - expected) > 1e-6:
                raise ValueError(
                    f"Peso {key!r} não-canônico: {v[key]} (esperado {expected}). "
                    f"Pesos canônicos do Sentinel v1.0.3 são imutáveis (RS-PA-013)."
                )
        extras = set(v.keys()) - set(PESOS_DIM_27_CANONICOS.keys())
        if extras:
            raise ValueError(
                f"Pesos extras não-canônicos: {sorted(extras)} — RS-PA-013."
            )
        return v


# ──────────────────────────────────────────────────────────────────────
# Schema-bridge — SentinelOrchestratorState
# ──────────────────────────────────────────────────────────────────────


SentinelPhase = Literal[
    "inventario", "web_search", "gap_analysis", "score", "done"
]


class SentinelOrchestratorState(StrictModel):
    """State intra-#09 que o orquestrador consolida das 4 fases.

    Cap ≤1500 tokens (CAP_INTRA_HANDOFF_TOKENS) — sub-handoff opaco para
    `auto_handoff.emit()` externo. ADR-009 replica `BrainstormStateSchema`.

    Workflow:
      1. Orquestrador cria com `phase="inventario"` + UUID4 + started_at.
      2. Spawn 10a (Task tool) → preenche `inventario_result` + avança
         para `phase="web_search"`.
      3. Spawn 10b ‖ 10c (Task tool paralelo) → preenchem `web_findings`
         e `gap_analysis` (append-only — RS-PA-014).
      4. Spawn 10d → preenche `score` + avança para `phase="done"`.
      5. Orquestrador consome state.score + state.gap_analysis para
         gerar `sentinel-report-[slug]-[YYYY-MM-DD].md`.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    orchestrator_id: UUID
    project_slug: str = Field(min_length=1, max_length=80)
    phase: SentinelPhase
    schema_version: Literal["1.0.0"] = "1.0.0"
    inventario_result: SentinelInventorySchema | None = None
    web_findings: SentinelWebFindingsSchema | None = None
    gap_analysis: SentinelGapAnalysisSchema | None = None
    score: SentinelScoreSchema | None = None
    started_at: datetime
    last_phase_completed_at: datetime | None = None

    @model_validator(mode="before")
    @classmethod
    def _no_leak(cls, values: Any) -> Any:
        return _validate_no_leak_fields(values)

    @field_validator("orchestrator_id")
    @classmethod
    def _validate_uuid4(cls, v: UUID) -> UUID:
        if v.version != 4:
            raise ValueError(
                f"orchestrator_id DEVE ser UUID4 (version=4), recebeu "
                f"version={v.version}."
            )
        return v

    @field_validator("started_at")
    @classmethod
    def _started_utc(cls, v: datetime) -> datetime:
        return _validate_utc_datetime(v)

    @field_validator("last_phase_completed_at")
    @classmethod
    def _completed_utc(cls, v: datetime | None) -> datetime | None:
        if v is None:
            return v
        return _validate_utc_datetime(v)

    @model_validator(mode="after")
    def _enforce_token_cap(self) -> "SentinelOrchestratorState":
        # Cap intra-handoff: ≤1500 tokens (heurística 4 chars/token).
        payload = self.model_dump_json()
        token_estimate = len(payload) // 4
        if token_estimate > CAP_INTRA_HANDOFF_TOKENS:
            raise ValueError(
                f"SentinelOrchestratorState excedeu cap intra-handoff: "
                f"~{token_estimate} tokens (limite {CAP_INTRA_HANDOFF_TOKENS}). "
                f"Sub-agente 10a/10b/10c precisa truncar/comprimir output."
            )
        return self


__all__ = [
    "PESOS_DIM_27_CANONICOS",
    "CAP_INTRA_HANDOFF_TOKENS",
    "TAVILY_FINDING_REQUIRED_KEYS",
    "SentinelPhase",
    "SentinelInventorySchema",
    "SentinelWebFindingsSchema",
    "SentinelGapAnalysisSchema",
    "SentinelScoreSchema",
    "SentinelOrchestratorState",
]
