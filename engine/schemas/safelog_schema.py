"""
SafeLogEntry — Schema canônico para observabilidade da Pipeline A+ (ADR-006).

Cada entrada de `<project>/safelog.jsonl` é uma instância serializada deste
schema. Append-only, JSON Lines, parseável por `jq`/Python sem deps adicionais.

Princípios (ADR-006):
- Type-checking PROÍBE campos sensíveis (`prompt_content`, `output_text`,
  `api_key`, `secret`, `token`, `password`) — tentativa de logar é rejeitada
  com `ValidationError`. LLM esquece de logar = entrada zerada (best-effort).
- Latência, tokens e error_code ficam no schema; conteúdo de prompt/output NÃO.
- `error_code` enumera failure modes (TIMEOUT, VALIDATION_FAIL, LOOP_DETECTED,
  TOOL_UNAVAILABLE, QUOTA_EXCEEDED) → habilita análise causal pelo
  `12-Retrospective-Agent` sem narrativa LLM (RS-016).
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from ._base import StrictModel

AGENT_NAMES = Literal[
    "00-brief",
    "01-brainstorm",
    "02-threat",
    "03-plan",
    "04-executor",
    "05-test",
    "06-security",
    # Pipeline A+ v5.0.0 — MB-05 (ADR-035): cauda renumerada LINEAR (número =
    # posição de execução). SSOT acoplada a _CANONICAL_AGENT_PREFIXES em
    # auto_handoff.py — migrar SEMPRE em lockstep, senão emit_terminal e todo
    # handoff/emit da cauda quebram (SafeLogEntry rejeita nome não-canônico).
    # Identidade preservada (número muda, agente não): 07-observability (era 11),
    # 08-staff (era 07), 09-docs (era 12), 10-sentinel (era 09), 11-review
    # (era 10), 12-retrospective (era 08, TERMINAL — maior número).
    "07-observability",
    "08-staff",
    "09-docs",
    "10-sentinel",
    "11-review",
    "12-retrospective",
    # REL-04.5 (ADR-070) — trilha de auditoria do security-hook do harness.
    # NÃO é agente de fase: fica FORA do lockstep com _CANONICAL_AGENT_PREFIXES
    # (auto_handoff cobre só os 13 agentes de ciclo). Extensão ADITIVA
    # (precedente: campo `deselected` do TestReportSchema, engine-v620) — sem
    # ela toda escrita de trilha do hook falhava validação e degradava em
    # RuntimeWarning best-effort (R-01), deixando o ADR-070 sem rastro.
    "security-hook",
]

# _LEGACY_AGENT_NAME_ALIASES — aliases de LEITURA para nomes históricos de agente
# (MB-G / ADR-054). A renumeração linear ADR-035 (v5.0.0) trocou os NÚMEROS da
# cauda preservando a IDENTIDADE de cada agente; entradas de `safelog.jsonl`
# gravadas ANTES da renumeração carregam os literais antigos, que não pertencem
# mais a `AGENT_NAMES` → `read_safelog` as rejeitaria como linhas corruptas
# (sumindo da agregação). Este mapa OLD→NEW é normalizado na LEITURA, ANTES de
# validar, SEM jamais reescrever o JSONL append-only (mesmo idioma do
# `_LEGACY_ERRORCODE_ALIASES`/ADR-051). SSOT co-localizada com `AGENT_NAMES`:
# todo VALOR ∈ `AGENT_NAMES` e nenhuma CHAVE colide com um nome canônico atual
# (travado por `test_read_safelog_alias`). A faixa estável 00-06 NÃO mudou.
_LEGACY_AGENT_NAME_ALIASES: dict[str, str] = {
    "07-staff": "08-staff",                  # staff era #07
    "08-retrospective": "12-retrospective",  # retrospective era #08 (TERMINAL)
    "09-sentinel": "10-sentinel",            # sentinel era #09
    "10-review": "11-review",                # review era #10
    "11-observability": "07-observability",  # observability era #11
    "12-docs": "09-docs",                    # docs era #12
}

# ERROR_CODES — ESPELHO do enum canônico `helpers._error_codes.ErrorCode`
# (taxonomia ÚNICA — MB-F / ADR-051). Antes eram 5 modos de runtime divergentes
# do `ErrorCode` de handoff (4); agora os dois conjuntos são UM só. Mantido como
# `Literal[str]` (não `ErrorCode` direto) para PRESERVAR o wire-format append-only
# do SafeLog (sem coerção/serialização de enum — R-01/ADR-006). A igualdade
# `set(ERROR_CODES.__args__) == {e.value for e in ErrorCode}` é travada por
# `test_errorcode_taxonomy_unified` — migre SEMPRE os dois em lockstep.
ERROR_CODES = Literal[
    # Modos de falha de runtime (legados — grandfathered):
    "TIMEOUT",
    "VALIDATION_FAIL",
    "LOOP_DETECTED",
    "TOOL_UNAVAILABLE",
    "QUOTA_EXCEEDED",
    # Diagnósticos de fluxo de handoff (F10) absorvidos pela unificação;
    # `BLOCKED_NEXT_PHASE` é o código de BLOQUEIO auditável (AT-05/RS-SEG-012):
    "GATE_NOT_SATISFIED",
    "BLOCKED_NEXT_PHASE",
    "PERMISSION_ERROR",
]

PHASE_REGEX = re.compile(r"^F\d{2}(\.\d+)?$|^Setup$|^Closing$")

FORBIDDEN_FIELD_PATTERNS = (
    # Match exato OU em composições "prefix_word_suffix" — sem bater em tokens_in/tokens_out.
    re.compile(r"(?i)(^|[_-])prompt[_-]?content([_-]|$)"),
    re.compile(r"(?i)(^|[_-])output[_-]?text([_-]|$)"),
    re.compile(r"(?i)(^|[_-])api[_-]?key([_-]|$)"),
    re.compile(r"(?i)(^|[_-])secret([_-]|$)"),
    re.compile(r"(?i)(^|[_-])password([_-]|$)"),
    re.compile(r"(?i)(^|[_-])credential([_-]|$)"),
    re.compile(r"(?i)(^|[_-])bearer[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])auth[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])access[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])refresh[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])session[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])private[_-]?key([_-]|$)"),
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Telemetria de uso da memória (REL-05.4 / RS-TEL-003 / ADR-041) ──────────
# Eventos `memory_surfaced` (reader) e `memory_applied` (retrospective, via
# trilho do gate — decisão D-09: quem sabe DECLARA) entram no safelog
# cross-projeto confinados POR CONSTRUÇÃO a ids/contadores/score: cada id é um
# token curto sem espaço/quebra de linha (uuid/slug), contadores são inteiros
# nomeados e score é float por id. Body/trecho de entrada de memória NÃO CABE
# no tipo — vazamento viraria replicação de payload numa superfície lida por
# todos os projetos (AT-05).

#: Token de id de entrada de memória: uuid/slug curto — sem espaço, sem quebra
#: de linha, sem pontuação de prosa. É o que impede smuggling de texto no campo.
MEMORY_ID_TOKEN_REGEX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")

#: Nome de contador (ex.: surfaced, skipped_hash_mismatch, applied).
MEMORY_COUNTER_NAME_REGEX = re.compile(r"^[a-z][a-z0-9_]{0,39}$")

MEMORY_EVENT_KINDS = Literal["memory_surfaced", "memory_applied"]


class MemoryTelemetry(StrictModel):
    """Payload confinado de UM evento de telemetria de memória (RS-TEL-003).

    `extra="forbid"` (StrictModel) + validadores de token garantem por
    CONSTRUÇÃO que só ids/contadores/score entram no safelog cross-projeto —
    nunca body, trecho ou context_tags com payload (ADR-041/AT-05).
    """

    event: MEMORY_EVENT_KINDS
    ids: list[str] = Field(default_factory=list, max_length=256)
    contadores: dict[str, int] = Field(default_factory=dict)
    score: dict[str, float] = Field(default_factory=dict)

    @field_validator("ids")
    @classmethod
    def _ids_are_tokens(cls, v: list[str]) -> list[str]:
        for item in v:
            if not MEMORY_ID_TOKEN_REGEX.match(item):
                raise ValueError(
                    f"id de memória inválido para telemetria: {item[:80]!r} — "
                    f"esperado token {MEMORY_ID_TOKEN_REGEX.pattern} "
                    "(APENAS ids; nunca conteúdo — RS-TEL-003)"
                )
        return v

    @field_validator("contadores")
    @classmethod
    def _contadores_confinados(cls, v: dict[str, int]) -> dict[str, int]:
        for k, count in v.items():
            if not MEMORY_COUNTER_NAME_REGEX.match(k):
                raise ValueError(
                    f"nome de contador inválido: {k[:80]!r} — esperado "
                    f"{MEMORY_COUNTER_NAME_REGEX.pattern}"
                )
            if count < 0:
                raise ValueError(f"contador {k!r} negativo: {count}")
        return v

    @field_validator("score")
    @classmethod
    def _score_confinado(cls, v: dict[str, float]) -> dict[str, float]:
        for k, s in v.items():
            if not MEMORY_ID_TOKEN_REGEX.match(k):
                raise ValueError(
                    f"chave de score inválida: {k[:80]!r} — esperado token "
                    f"{MEMORY_ID_TOKEN_REGEX.pattern} (APENAS ids)"
                )
            if not (s >= 0.0):  # rejeita negativo e NaN numa só comparação
                raise ValueError(f"score de {k!r} inválido: {s}")
        return v


class SafeLogEntry(StrictModel):
    """Entrada estruturada de uma fase de execução de agente.

    Cada agente, ao iniciar/concluir uma fase declarada (F00..F09), invoca
    `helpers.safelog.log_execution(...)` que valida via este schema antes
    do append em `<project>/safelog.jsonl`.

    Campos sensíveis NÃO PERTENCEM aqui — `extra="forbid"` (StrictModel)
    rejeita qualquer kwarg não declarado, e o validador `_reject_forbidden_keys`
    bloqueia tentativas de smuggle por aliasing/dict.
    """

    run_id: UUID
    agent_name: AGENT_NAMES
    phase: str = Field(min_length=1, max_length=20)
    step: str = Field(min_length=1, max_length=100)
    status: Literal["start", "success", "failure", "skip"]
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
    artifact_paths: list[Path] = Field(default_factory=list)
    error_code: ERROR_CODES | None = None
    timestamp: datetime = Field(default_factory=_utcnow)
    # ADR-016 (Sentinel v1.2.0): observabilidade econômica correlacionada por run.
    # Opcional; ausente == None (legados continuam válidos).
    # Quando presente, custo > 0.0 em USD (precisão padrão da indústria).
    cost_usd: float | None = Field(default=None, ge=0.0)
    # REL-05.4 (RS-TEL-003/ADR-041): telemetria de uso da memória — eventos
    # memory_surfaced/memory_applied confinados a ids/contadores/score.
    # Opcional; ausente == None (entradas legadas continuam válidas).
    memory_telemetry: MemoryTelemetry | None = None

    @field_validator("phase")
    @classmethod
    def _phase_format(cls, v: str) -> str:
        if not PHASE_REGEX.match(v):
            raise ValueError(
                f"phase {v!r} inválido — esperado regex {PHASE_REGEX.pattern} "
                "(ex: F00, F03, F03.2, Setup, Closing)"
            )
        return v

    @field_validator("step")
    @classmethod
    def _step_no_newlines(cls, v: str) -> str:
        if "\n" in v or "\r" in v:
            raise ValueError("step não pode conter quebra de linha")
        return v

    @field_validator("timestamp")
    @classmethod
    def _timestamp_not_future(cls, v: datetime) -> datetime:
        # Tolerância de 60s para clock skew entre processos / máquinas.
        now = _utcnow()
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        skew = (v - now).total_seconds()
        if skew > 60:
            raise ValueError(
                f"timestamp no futuro além da tolerância: {v.isoformat()} (agora={now.isoformat()})"
            )
        return v

    @model_validator(mode="before")
    @classmethod
    def _reject_forbidden_keys(cls, data):  # type: ignore[override]
        """Bloqueia tentativas de logar campos sensíveis via dict input.

        Mesmo com `extra="forbid"`, esta camada explícita serve de defesa em
        profundidade: se um caller passar `prompt_content="..."`, falha com
        mensagem específica em vez do erro genérico do Pydantic.
        """
        if not isinstance(data, dict):
            return data
        offenders: list[str] = []
        for key in data.keys():
            k = str(key)
            if any(p.search(k) for p in FORBIDDEN_FIELD_PATTERNS):
                offenders.append(k)
        if offenders:
            raise ValueError(
                f"Campo proibido em SafeLog: {offenders}. Não logue prompt_content, "
                "output_text, api_key, secret, password, credential ou *_token — "
                "veja ADR-006 (anti-leak por type-checking)."
            )
        return data
