"""HandoffSchema — primitiva canônica de delegação tipada entre agentes
da Pipeline A+ (v4.2.0+).

ADR-011 (Pydantic gate inviolável): nenhum artefato inter-agente trafega
sem validação Pydantic v2; este schema é a contraparte do helper
`_auto_handoff.emit_handoff()` (Block 06).

ADR-014 (caps literais máximos — enforçados aqui):
  - artifact_paths: max_length=10
  - context_summary: max_length=2000 chars
  - decision_log: max_length=20
  - DecisionEntry.decision: max_length=500
  - DecisionEntry.reasoning: max_length=1000

ADR-015 (12 gates humanos INEGOCIÁVEIS — checklist canônico que TODO
agente da Pipeline DEVE verificar ANTES de emitir handoff):

  G01. #00 Greenfield — 10 perguntas obrigatórias respondidas
  G02. #00 Modo Retro — gate de detecção de codebase pré-existente OK
  G03. #00 Modo Collision — gate de duplicidade de slug/projeto OK
  G04. #01a Captura — 5 perguntas obrigatórias respondidas
  G05. #01b Deep Dive — gate por dimensão (publico/produto/tecnico/
       negocio/risco/ux) OK
  G06. #01d Refinamento — gate `gate_satisfacao_extrema=True`
  G07. #01e EscopoSchema — validação Pydantic do escopo OK
  G08. #02 Threat — ratificação Modo Simplificado vs Completo
  G09. #03 Plan — ratificação dos ADRs propostos pelo usuário
  G10. #04 Executor — ✅ em CADA passo (não-batch)
  G11. #06 Sentinel — ratificação do escopo da auditoria pelo usuário
  G12. #08 Retrospective — ratificação dos antipadrões/padrões a canonizar

Token budget canônico (Audit #4 §13.3 — total 2500 tokens):
  - context_summary: ≤500 tokens (~2000 chars)
  - decision_log (20 entries × ~75 tokens/entry): ≤1500 tokens
  - artifact_paths: ≤100 tokens
  - expected_artifacts: ≤200 tokens
  - metadata (UUIDs/datetimes/flags): ≤200 tokens
  Breakdown literal: 500/1500/100/200/200 = total 2500 tokens.

R-01 (aditividade): este módulo é puramente novo; zero mudança em
schemas existentes. R-08 (extra=forbid): aplicado nos 3 schemas.
R-07 (PT-BR): docstrings e mensagens em português.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .context_budget_schema import ContextHealthSummary


class DecisionEntry(BaseModel):
    """Entrada única do `decision_log` de um HandoffSchema.

    Caps literais (ADR-014):
      - decision: ≤500 chars
      - reasoning: ≤1000 chars

    Cada DecisionEntry registra uma decisão tomada pelo agente origem
    durante a fase, com timestamp ISO-8601, identidade do agente e os
    dois campos textuais cap-bounded. Aplicação de `extra="forbid"`
    impede campos não declarados (R-08).
    """

    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    agent_name: str
    decision: str = Field(max_length=500)
    reasoning: str = Field(max_length=1000)


class HandoffSchema(BaseModel):
    """Auto-handoff entre agentes da Pipeline A+ — primitiva canônica v4.2.0+.

    Produzido por `_auto_handoff.emit_handoff()` (Block 06) ao final de
    cada agente da Pipeline; consumido pelo próximo agente como contexto
    mínimo de entrada (substitui o handoff textual livre legado).

    Modos de invocação (ADR-013 REVISADO):
      - "auto": harness Claude Code detecta e dispatcha automaticamente
      - "copilable": gera `copilable_prompt` para copy/paste manual
      - "hybrid": tenta auto; se falhar, cai para copilable

    Default é "auto" porque a Pipeline roda em Claude Code (ADR-021); o
    runtime detecta o harness via `_auto_handoff` (Block 06).

    Os 12 gates humanos INEGOCIÁVEIS estão enumerados na docstring do
    módulo (G01..G12) — leitura obrigatória antes de instanciar. Cada
    gate aplicável à fase deve estar refletido em `decision_log` (com
    rastreabilidade de ratificação humana) antes de `is_terminal=True`
    ou de qualquer invocação `mode="auto"` (ADR-015).

    Campos:
      - run_id: UUID do run global da Pipeline (passaporte do projeto)
      - schema_version: versão literal "1.0.0" (canônica v4.2.0+)
      - handoff_id: UUID único deste handoff
      - created_at: timestamp ISO-8601 de criação
      - previous_agent / next_agent: identidades canônicas (#00..#10)
      - is_terminal: True quando este é o último handoff da Pipeline
      - artifact_paths: caminhos absolutos dos artefatos canônicos
        produzidos (cap 10)
      - context_summary: resumo curto da fase (cap 2000 chars / ~500 tk)
      - decision_log: lista de DecisionEntry (cap 20)
      - expected_artifacts: tuplas (caminho, nome_schema) que o próximo
        agente DEVE validar via `validate_artifact`
      - block_next_phase: True quando handoff bloqueia próxima fase
      - block_reason: motivo textual do bloqueio (None quando free)
      - safe_to_skip: lista de gates que o próximo agente pode pular
      - invocation_mode: "auto"|"copilable"|"hybrid" (default "auto")
      - copilable_prompt: prompt copy-paste manual (modo copilable)
    """

    model_config = ConfigDict(extra="forbid")

    run_id: UUID
    schema_version: Literal["1.0.0"] = "1.0.0"
    handoff_id: UUID
    created_at: datetime
    previous_agent: str
    next_agent: str
    is_terminal: bool = False
    artifact_paths: list[Path] = Field(max_length=10)
    context_summary: str = Field(max_length=2000)
    decision_log: list[DecisionEntry] = Field(default_factory=list, max_length=20)
    expected_artifacts: list[tuple[Path, str]] = Field(default_factory=list)
    block_next_phase: bool = False
    block_reason: str | None = None
    safe_to_skip: list[str] = Field(default_factory=list)
    invocation_mode: Literal["auto", "copilable", "hybrid"] = "auto"
    copilable_prompt: str | None = None
    # ADR-025 (v4.2.1) — Fast-Track mode metadata
    skip_brainstorm: bool = Field(
        default=False,
        description="ADR-025 — True quando handoff vem do #00-Brief em modo "
        "Fast-Track, pulando #01-Brainstorm-Agent. Próximo agente trata "
        "context.md como input completo + escopo sintético.",
    )


class EmitResult(BaseModel):
    """Retorno tipado de `_auto_handoff.emit_handoff()` (Block 06).

    Modos do campo `mode` (Literal de 4 valores):
      - "auto": helper invocou o próximo agente nativamente em runtime
      - "copilable": helper gerou apenas `prompt` para copy/paste manual
      - "hybrid": helper tentou auto e fez fallback para copilable
      - "terminal": handoff é o último da Pipeline; nenhum agente
        seguinte foi/será invocado

    Campos:
      - mode: modo efetivo escolhido em runtime
      - invoked: True se o próximo agente foi de fato disparado
      - handoff_path: caminho absoluto do `.handoff.json` persistido
      - prompt: prompt copilable (quando mode in {"copilable","hybrid"})
      - terminal: True quando is_terminal=True no HandoffSchema fonte
      - error: mensagem de erro em runtime (None em caminho feliz)
      - context_health: snapshot opcional de saúde do contexto LLM (ADR-024) —
        populado quando ambos PIPELINE_RUNTIME_TELEMETRY=1 AND
        PIPELINE_CONTEXT_BUDGET=1; default None preserva backward-compat
        absoluta com v4.2.0 (R-01 / RS-PA-004)

    Aplicação de `extra="forbid"` impede campos não declarados (R-08).
    """

    model_config = ConfigDict(extra="forbid")

    mode: Literal["auto", "copilable", "hybrid", "terminal"]
    invoked: bool
    handoff_path: Path | None = None
    prompt: str | None = None
    copilable_section: str | None = Field(
        default=None,
        description=(
            "R-INV#4 generalizada (ADR-047 / MB-J 9.6): seção markdown pronta para "
            "o agente COLAR no chat — '## PROMPT COPILÁVEL PARA #NN' + o prompt "
            "VERBATIM em bloco cercado. Populada em mode copilable/hybrid; None em "
            "auto/terminal. SSOT do texto = render_copilable_template (R-04)."
        ),
    )
    terminal: bool = False
    error: str | None = None
    context_health: ContextHealthSummary | None = Field(
        default=None,
        description=(
            "Snapshot opcional de saúde do contexto LLM — populado quando "
            "PIPELINE_RUNTIME_TELEMETRY=1 AND PIPELINE_CONTEXT_BUDGET=1; "
            "default None preserva backward-compat v4.2.0 (ADR-024)."
        ),
    )
