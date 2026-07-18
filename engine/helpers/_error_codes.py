"""_error_codes.py — Registro canônico de ErrorCode (F10 — Pipeline A+).

Módulo-FOLHA: ZERO dependências internas (só `enum.Enum` da stdlib). Existe para
desacoplar o enum `ErrorCode` de `auto_handoff.py` (que importa `schemas.*` e
`helpers.*` package-qualificados). Assim, consumidores que reusam apenas a cadeia
leve do engine (ex.: `_validate_handoff` via alias `sentinel_helpers`) não puxam
`auto_handoff → schemas.*`, evitando a colisão de nome `helpers`/`schemas` com
pacotes locais de projetos-consumidores (delta v1.1 / A1).

`auto_handoff.py` re-importa `ErrorCode` deste módulo (dual-mode) e o re-exporta,
preservando `from helpers.auto_handoff import ErrorCode` (identidade do enum
preservada — mesmo objeto cacheado em sys.modules).
"""
from __future__ import annotations

from enum import Enum


class ErrorCode(str, Enum):
    """Taxonomia ÚNICA de códigos de erro da Pipeline A+ (F10 + SafeLog — ADR-051).

    SSOT unificada (MB-F / ADR-051): antes existiam DUAS taxonomias divergentes —
    esta enum de handoff (F10) e o `ERROR_CODES` Literal do `SafeLogEntry` (ADR-006),
    que só compartilhavam `VALIDATION_FAIL`. Agora a enum é a fonte única; o
    `ERROR_CODES` do SafeLog ESPELHA exatamente `{e.value for e in ErrorCode}` em
    lockstep (travado por `test_errorcode_taxonomy_unified`) — mesmo idioma de
    `AGENT_NAMES` ↔ `_CANONICAL_AGENT_PREFIXES`: migre SEMPRE os dois juntos.

    Padroniza o DIAGNÓSTICO em pt-BR (R-07). Herda de `str` → cada membro É a
    própria string do código (ex.: `ErrorCode.GATE_NOT_SATISFIED == "GATE_NOT_SATISFIED"`),
    logo é serializável e comparável diretamente, sem `.value`.

    SEG-MIG-04 / R-06 / ADR-006: os códigos são rótulos fixos (sem dados de
    runtime), portanto NUNCA carregam prompt_content/api_key/segredos.

    Códigos de fluxo de handoff (F10):
      - GATE_NOT_SATISFIED: gates humanos obrigatórios faltando (R-03/ADR-015).
      - VALIDATION_FAIL: falha de validação de schema/handoff (Pydantic/artefato).
      - BLOCKED_NEXT_PHASE: handoff.block_next_phase=True (ex.: Sentinel score<6.0).
        É o CÓDIGO DE BLOQUEIO canônico — substitui o `pipeline_blocked` fantasma
        que o #06 citava mas NUNCA existiu em ERROR_CODES (AT-05/RS-SEG-012).
      - PERMISSION_ERROR: erro de permissão do S.O. ao gravar handoff/log (R-06:
        diagnóstico NÃO inclui path de segredo nem conteúdo de credencial).
    Modos de falha de runtime (SafeLog — ADR-006; consumidos por #12-Retrospective):
      - TIMEOUT: estouro de tempo de uma fase.
      - LOOP_DETECTED: repetição sem progresso (loop-guard).
      - TOOL_UNAVAILABLE: ferramenta/harness indisponível.
      - QUOTA_EXCEEDED: cota (tokens/chamadas) excedida.
    """

    GATE_NOT_SATISFIED = "GATE_NOT_SATISFIED"
    VALIDATION_FAIL = "VALIDATION_FAIL"
    BLOCKED_NEXT_PHASE = "BLOCKED_NEXT_PHASE"
    PERMISSION_ERROR = "PERMISSION_ERROR"
    # MB-F (ADR-051): modos de runtime do SafeLog absorvidos na taxonomia única.
    TIMEOUT = "TIMEOUT"
    LOOP_DETECTED = "LOOP_DETECTED"
    TOOL_UNAVAILABLE = "TOOL_UNAVAILABLE"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"


# Aliases de LEITURA para códigos legados/free-form em JSONL append-only (ADR-051).
# `read_safelog` normaliza estes ANTES de validar — NUNCA reescreve o arquivo
# append-only (ADR-006). Mapeia o fantasma `pipeline_blocked` (que o #06 citava e
# que jamais foi um ERROR_CODES válido) para o código de bloqueio canônico.
_LEGACY_ERRORCODE_ALIASES: dict[str, str] = {
    "pipeline_blocked": ErrorCode.BLOCKED_NEXT_PHASE.value,
}
