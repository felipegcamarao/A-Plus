"""
ThreatOrchestratorState + 3 sub-schemas — schema-bridge intra-orquestrador
do `#02-Threat-Agent` decomposto em Modo Completo (ADR-026 / F44-02 / v4.4.0).

CONTEXTO CANÔNICO
-----------------
- ADR-009 — pattern de decomposição (referência: `BrainstormStateSchema`).
- ADR-026 (PROPOSTO neste bloco) — Modo Simplificado fica MONOLÍTICO no
  orquestrador (cláusula §13.11 OPT-IN POR ROTEAMENTO); Modo Completo
  dispara 4 sub-agentes (02a-stride ‖ 02b-owasp → 02c-dread → 02d-rs-consolidation).
- ADR-014 — HandoffSchema TOP-LEVEL (cap 2500 tokens) **INALTERADO**.
  Este schema é intra-orquestrador (cap ≤1500 tokens via heurística len/4).
- ADR-018 — `validate_artifact` pre-write em cada sub-agente.
- ThreatModelSchema canônico v4.2.0 em `threat_model_schema.py` permanece
  INALTERADO (cláusula §13.2). O sub-agente terminal 02d-rs-consolidation
  consome este state e emite `ThreatModelSchema` bit-a-bit compatível.

RS RELEVANTES
-------------
- RS-PA-012 — zero perda de achados na consolidação 02d (campo
  `zero_perda_check: bool` sinaliza eval verde).
- RS-PA-014 — sub-agentes paralelos sem escrita concorrente em mesmo campo
  (append-only por design: 02a→stride_result; 02b→owasp_result;
  02c→dread_result; 02d→consolidated_*).
- RS-PA-001 — `validate_artifact` gate pre-write contra estes schemas.

NOTAS DE DESIGN
---------------
- `extra="forbid"` LITERAL em todas as 7 classes (4 principais + 3 sub-classes).
- Reuso de `StrideCategory` e `THREAT_ID_REGEX` do `threat_model_schema`
  para coerência (sub-agentes emitem IDs `AT-NN-pre` antes da
  renumeração canônica em 02d — regex aplicado pós-renumeração).
- `dread_3_legacy` em `DreadScore` mantém compat ThreatEntry.dread_3 v4.2.0.
- Cap intra-orquestrador 1500 tokens validado via heurística
  `len(model_dump_json()) // 4` em `model_post_init`.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, Field, field_validator, model_validator

from ._base import StrictModel
from .threat_model_schema import StrideCategory

# ----------------------------------------------------------------------------
# Regex auxiliares
# ----------------------------------------------------------------------------

# IDs preliminares dos sub-agentes 02a/02b (antes da renumeração canônica em 02d).
# Aceita: AT-01, AT-12, AT-01-pre, AT-99-pre (regex tolerante para fase intermediária).
_AT_PRELIMINARY_RE = re.compile(r"^AT-\d{2}(-pre)?$")

# IDs canônicos pós-renumeração — usados em DreadScore (que consome 02d-side).
_AT_CANONICAL_RE = re.compile(r"^AT-\d{2}$")

# Regex OWASP Top-10 + ASI LLM Top-10 (categorias literais).
_OWASP_CATEGORIA_RE = re.compile(r"^(A(0[1-9]|10)|ASI(0[1-9]|10))$")

# Cap intra-orquestrador (RS-PA-014 + cláusula §13.11 do escopo).
_INTRA_STATE_TOKEN_CAP = 1500

# Heurística canônica de contagem de tokens (4 chars/token — padrão helpers).
_CHARS_PER_TOKEN = 4


# ----------------------------------------------------------------------------
# Sub-classes — itens individuais por sub-agente
# ----------------------------------------------------------------------------


class StrideFinding(StrictModel):
    """Achado individual de `02a-stride` (preliminar — confirmado em 02d).

    `id` aceita `AT-NN` ou `AT-NN-pre`. Renumeração canônica AT-01..AT-NN
    acontece em 02d-rs-consolidation antes de emitir ThreatModelSchema.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str
    nome: str = Field(min_length=3, max_length=120)
    stride: StrideCategory
    descricao: str = Field(min_length=10, max_length=2000)
    assets_afetados: list[str] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not _AT_PRELIMINARY_RE.match(v):
            raise ValueError(
                f"StrideFinding.id inválido: {v!r}. "
                f"Esperado regex {_AT_PRELIMINARY_RE.pattern} "
                "(ex: AT-01 ou AT-01-pre)."
            )
        return v


class OwaspFinding(StrictModel):
    """Achado individual de `02b-owasp` (preliminar — confirmado em 02d).

    `owasp_categoria` ∈ {A01..A10} (Top-10 2021) ∪ {ASI01..ASI10} (LLM Top-10).
    `id` aceita `AT-NN` ou `AT-NN-pre` (regra idêntica à `StrideFinding.id`).
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str
    nome: str = Field(min_length=3, max_length=120)
    owasp_categoria: str
    descricao: str = Field(min_length=10, max_length=2000)
    assets_afetados: list[str] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not _AT_PRELIMINARY_RE.match(v):
            raise ValueError(
                f"OwaspFinding.id inválido: {v!r}. "
                f"Esperado regex {_AT_PRELIMINARY_RE.pattern}."
            )
        return v

    @field_validator("owasp_categoria")
    @classmethod
    def _validate_owasp_categoria(cls, v: str) -> str:
        if not _OWASP_CATEGORIA_RE.match(v):
            raise ValueError(
                f"owasp_categoria inválida: {v!r}. "
                f"Esperado regex {_OWASP_CATEGORIA_RE.pattern} "
                "(A01..A10 ou ASI01..ASI10)."
            )
        return v


class DreadScore(StrictModel):
    """Score DREAD 5 dimensões por threat (output de `02c-dread`).

    Campo `dread_3_legacy` mantém compat com `ThreatEntry.dread_3` v4.2.0
    (média D+R+E arredondada em [1..10]). 02d serializa
    `dread_3_legacy` no campo canônico `dread_3` ao montar ThreatEntry.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    at_id: str
    damage: int = Field(ge=1, le=10)
    reproducibility: int = Field(ge=1, le=10)
    exploitability: int = Field(ge=1, le=10)
    affected_users: int = Field(ge=1, le=10)
    discoverability: int = Field(ge=1, le=10)
    dread_total: int = Field(ge=5, le=50)
    dread_3_legacy: int = Field(ge=1, le=10)

    @field_validator("at_id")
    @classmethod
    def _validate_at_id(cls, v: str) -> str:
        if not _AT_CANONICAL_RE.match(v):
            raise ValueError(
                f"DreadScore.at_id inválido: {v!r}. "
                f"Esperado regex {_AT_CANONICAL_RE.pattern} (AT-NN canônico)."
            )
        return v

    @model_validator(mode="after")
    def _validate_dread_total_soma(self) -> "DreadScore":
        soma = (
            self.damage
            + self.reproducibility
            + self.exploitability
            + self.affected_users
            + self.discoverability
        )
        if self.dread_total != soma:
            raise ValueError(
                f"dread_total ({self.dread_total}) deve ser igual a "
                f"D+R+E+A+D ({soma}). Recalcule antes de serializar."
            )
        return self


# ----------------------------------------------------------------------------
# Schemas principais — outputs por sub-agente
# ----------------------------------------------------------------------------


class StrideFindingsSchema(StrictModel):
    """Output canônico de `02a-stride.md` (Modo Completo, paralelo a 02b).

    Cobertura: S/T/R/I/D/E (6 categorias, todas obrigatórias na lista
    `categorias_cobertas` — mesmo que findings concretos em uma categoria
    sejam zero, a categoria DEVE constar na lista para auditoria).
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sub_agent_id: Literal["02a-stride"] = "02a-stride"
    categorias_cobertas: list[StrideCategory] = Field(min_length=6, max_length=6)
    findings: list[StrideFinding] = Field(default_factory=list, max_length=120)
    tempo_execucao_s: float = Field(ge=0)
    completed_at: datetime

    @field_validator("categorias_cobertas")
    @classmethod
    def _validate_categorias_cobertas(
        cls, v: list[StrideCategory]
    ) -> list[StrideCategory]:
        esperado = {"S", "T", "R", "I", "D", "E"}
        recebido = set(v)
        if recebido != esperado:
            faltando = esperado - recebido
            extra = recebido - esperado
            raise ValueError(
                "categorias_cobertas deve conter exatamente S/T/R/I/D/E. "
                f"Faltando: {sorted(faltando)} | Extra: {sorted(extra)}"
            )
        return v


class OwaspFindingsSchema(StrictModel):
    """Output canônico de `02b-owasp.md` (Modo Completo, paralelo a 02a).

    `categorias_owasp_top10` lista as 10 categorias A01..A10 cobertas.
    `inclui_asi_llm=True` indica que findings ASI01..ASI10 estão presentes
    (ou ao menos foram verificados — projetos sem componente LLM podem
    ter findings vazios mas devem manter `inclui_asi_llm=True` como
    afirmação de cobertura auditável).
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sub_agent_id: Literal["02b-owasp"] = "02b-owasp"
    categorias_owasp_top10: list[str] = Field(min_length=10, max_length=10)
    inclui_asi_llm: bool = True
    findings: list[OwaspFinding] = Field(default_factory=list, max_length=120)
    tempo_execucao_s: float = Field(ge=0)
    completed_at: datetime

    @field_validator("categorias_owasp_top10")
    @classmethod
    def _validate_top10(cls, v: list[str]) -> list[str]:
        esperado = {f"A0{i}" for i in range(1, 10)} | {"A10"}
        recebido = set(v)
        if recebido != esperado:
            faltando = esperado - recebido
            extra = recebido - esperado
            raise ValueError(
                "categorias_owasp_top10 deve conter exatamente A01..A10. "
                f"Faltando: {sorted(faltando)} | Extra: {sorted(extra)}"
            )
        return v


class DreadScoringSchema(StrictModel):
    """Output canônico de `02c-dread.md` (consome 02a + 02b → produz scores).

    Invariante orquestrador: `len(scores) == len(stride_result.findings)
    + len(owasp_result.findings) - N_dedup_legitimo` (validado em 02d,
    não aqui — este schema apenas garante que cada entry é DreadScore válido).
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sub_agent_id: Literal["02c-dread"] = "02c-dread"
    scores: list[DreadScore] = Field(default_factory=list, max_length=240)
    tempo_execucao_s: float = Field(ge=0)
    completed_at: datetime


# ----------------------------------------------------------------------------
# State-bridge intra-orquestrador
# ----------------------------------------------------------------------------


class ThreatOrchestratorState(StrictModel):
    """Estado canônico compartilhado entre 02-Threat-Agent e os 4 sub-agentes
    02a..02d em Modo Completo (intra-orquestrador, não top-level).

    Fases:
      - `routing`               — orquestrador detecta Simplificado/Completo.
      - `stride_owasp_parallel` — 02a ‖ 02b em execução.
      - `dread`                 — 02c consome 02a+02b.
      - `consolidation`         — 02d consome state completo.
      - `done`                  — pronto para `auto_handoff.emit()` externo.

    Cap intra ≤1500 tokens (validado em `model_post_init` via heurística
    `len(model_dump_json()) // 4`). Cap externo HandoffSchema TOP-LEVEL
    cap 2500 tokens INALTERADO (ADR-014 / cláusula §13.2 do escopo).
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    orchestrator_id: UUID
    mode: Literal["simplificado", "completo"]
    phase: Literal[
        "routing",
        "stride_owasp_parallel",
        "dread",
        "consolidation",
        "done",
    ]
    stride_result: StrideFindingsSchema | None = None
    owasp_result: OwaspFindingsSchema | None = None
    dread_result: DreadScoringSchema | None = None
    consolidated_threats: int = Field(default=0, ge=0)
    consolidated_rs: int = Field(default=0, ge=0)
    zero_perda_check: bool = False
    started_at: datetime
    last_update_at: datetime

    @model_validator(mode="after")
    def _validate_cap_tokens(self) -> "ThreatOrchestratorState":
        """Cap ≤1500 tokens — heurística `len(model_dump_json()) // 4`.

        Levanta `ValueError` se o state-bridge intra-orquestrador exceder
        o cap (RS-PA-014 + cláusula §13.11 do escopo).
        """
        # Serializa sem pretty-print para medir tamanho compacto.
        size_chars = len(self.model_dump_json())
        tokens = size_chars // _CHARS_PER_TOKEN
        if tokens > _INTRA_STATE_TOKEN_CAP:
            raise ValueError(
                f"ThreatOrchestratorState excede cap intra-orquestrador: "
                f"{tokens} tokens > {_INTRA_STATE_TOKEN_CAP} "
                f"(cláusula §13.11 + RS-PA-014). "
                f"Reduza findings ou serialize state em chunks."
            )
        return self


__all__ = [
    "ThreatOrchestratorState",
    "StrideFindingsSchema",
    "OwaspFindingsSchema",
    "DreadScoringSchema",
    "StrideFinding",
    "OwaspFinding",
    "DreadScore",
]
