# ADR-051 — Taxonomia unificada de ErrorCode + código de bloqueio auditável (MB-F)

**Status:** Aceito | **Data:** 2026-06-16 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Refina:** ADR-006 (SafeLog anti-leak — `ERROR_CODES`) · **Migração:** [[ADR-036]] (atômica 2 camadas)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> (faixa ADR-048..055) e materializado pelo #04-Executor ao implementar o MB-F.
> Texto ratificado; `status=Aceito`.

---

## Contexto

Existiam **duas** taxonomias de código de erro divergentes no engine:

1. **SafeLog `ERROR_CODES`** (`engine/schemas/safelog_schema.py`) — 5 modos de falha
   de runtime consumidos pelo `12-Retrospective` para análise causal:
   `TIMEOUT`, `VALIDATION_FAIL`, `LOOP_DETECTED`, `TOOL_UNAVAILABLE`, `QUOTA_EXCEEDED`.
2. **`auto_handoff.ErrorCode`** (`engine/helpers/_error_codes.py`) — 4 diagnósticos do
   fluxo de handoff (F10): `GATE_NOT_SATISFIED`, `VALIDATION_FAIL`,
   `BLOCKED_NEXT_PHASE`, `PERMISSION_ERROR`.

As duas só compartilhavam `VALIDATION_FAIL`. Pior, o **bloqueio do pipeline** — o
evento de auditoria mais importante — ficava **SEM trilha** (AT-05 / RS-SEG-012):

- `emit()` levantava `BlockedNextPhaseError` no passo 3, **ANTES** do `log_execution`
  do passo 8 — logo nenhuma entrada SafeLog era escrita no bloqueio.
- O prompt do `#06-Security` afirmava que o helper "gravou SafeLog `pipeline_blocked`",
  mas `pipeline_blocked` **não existia** em `ERROR_CODES` — se alguém tentasse gravá-lo,
  `SafeLogEntry` rejeitaria (cai no `except`, vira `RuntimeWarning`, entrada perdida).

## Decisão

**1. Taxonomia única (SSOT = `ErrorCode` enum em `_error_codes.py`).** A enum-folha
ganha os 4 modos de runtime do SafeLog, ficando com **8 códigos** (`VALIDATION_FAIL`
é compartilhado): os 4 de handoff + `TIMEOUT`/`LOOP_DETECTED`/`TOOL_UNAVAILABLE`/`QUOTA_EXCEEDED`.
O `ERROR_CODES` Literal do SafeLog passa a espelhar **exatamente** esse conjunto, em
lockstep (mesmo idioma de `AGENT_NAMES` ↔ `_CANONICAL_AGENT_PREFIXES`), travado por
`test_errorcode_taxonomy_unified`.

**2. Código de bloqueio canônico.** `BLOCKED_NEXT_PHASE` (já existente no lado handoff)
passa a ser válido também no SafeLog — é o substituto canônico do `pipeline_blocked`
fantasma.

**3. Bloqueio auditável.** O branch `block_next_phase` de `emit()` grava uma entrada
SafeLog (`status="failure"`, `error_code="BLOCKED_NEXT_PHASE"`, step fixo) **ANTES** de
levantar `BlockedNextPhaseError`. Anti-leak preservado: nenhum `block_reason`/conteúdo
de runtime é logado — só o rótulo fixo (ADR-006 / R-06). O path de **gate** (`GateNotSatisfiedError`)
permanece **sem** log (comportamento inalterado — `test_emit_gate_failure_does_not_write_safelog`).

**Migração atômica 2 camadas ([[ADR-036]]):**
- **Camada 1 (este bloco):** a taxonomia é **alargada** (união dos dois conjuntos) — todos
  os 5 valores SafeLog legados continuam válidos (grandfathered), zero quebra de leitura.
  Adiciona-se um **alias de leitura** (`_LEGACY_ERRORCODE_ALIASES`) que normaliza
  `pipeline_blocked → BLOCKED_NEXT_PHASE` em `read_safelog`, **sem nunca reescrever** o
  JSONL append-only.
- **Camada 2 (este bloco, parte segura):** os emissores passam a gravar o código canônico
  (`emit()` no bloqueio; prompt do #06 corrigido). O JSONL legado permanece legível para
  sempre via alias. Nenhum *default flip* arriscado a deferir — diferente do ADR-050,
  a união de enum é aditiva e segura de aplicar inteira agora.

Operacionaliza **RS-SEG-012** (AT-05).

## Alternativas

### Manter as duas taxonomias separadas
- **Rejeitada:** o bloqueio continua sem código válido no SafeLog; #06 segue mentindo
  sobre `pipeline_blocked`; retrospectiva não correlaciona bloqueio com causa.

### Tipar `SafeLogEntry.error_code` como `ErrorCode` (enum) em vez de `Literal[str]`
- **Rejeitada (nesta release):** mudaria a coerção/serialização do campo num schema
  append-only de auditoria. O par Literal-espelhado-da-enum + teste de sincronia entrega
  a mesma unificação com **zero** mudança de wire-format (R-01). Promover o campo a enum
  é candidato a camada-2 v6.x, se desejado.

### Reescrever entradas legadas `pipeline_blocked` no disco
- **Rejeitada:** viola a invariante append-only do SafeLog (ADR-006). Alias de **leitura**
  resolve sem mutar histórico.

## Invariantes

- **INV-051-01** — `set(ERROR_CODES.__args__) == {e.value for e in ErrorCode}` (taxonomia única).
- **INV-051-02** — `BLOCKED_NEXT_PHASE` é válido tanto em `SafeLogEntry.error_code` quanto em handoff.
- **INV-051-03** — bloqueio em `emit()` grava ≥1 entrada SafeLog `failure`/`BLOCKED_NEXT_PHASE` ANTES de levantar.
- **INV-051-04** — `read_safelog` normaliza `pipeline_blocked → BLOCKED_NEXT_PHASE` sem reescrever o arquivo.
- **INV-051-05** — os 5 códigos SafeLog legados permanecem válidos (grandfathered); anti-leak intacto.
- **INV-051-06** — gate-failure (`GateNotSatisfiedError`) continua **sem** escrever SafeLog.

## Consequências positivas

- O bloqueio do pipeline deixa trilha auditável (corrige AT-05/RS-SEG-012).
- Uma só taxonomia → retrospectiva e diagnóstico de handoff falam a mesma língua.
- Leitura de JSONL legado nunca quebra; histórico append-only intocado.

## Consequências negativas

- Breaking conceitual na taxonomia → exige ADR + migração + alias de leitura.
- Duplicação enum↔Literal mantida (travada por teste) em vez de fonte única tipada — o
  upgrade para campo-enum fica como carry-over v6.x.

## Critério de revisão

Reavaliar ao promover `error_code` a campo-enum (camada-2 v6.x) ou se novos modos de
falha exigirem expandir a taxonomia — sempre mantendo enum e Literal em lockstep.

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-F (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
