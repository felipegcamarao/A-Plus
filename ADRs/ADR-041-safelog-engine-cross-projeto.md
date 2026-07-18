# ADR-041 — Safelog cross-projeto em `engine/safelog.jsonl`, desacoplado do `project_path` do handoff (gap #3)

**Status:** Aceito | **Data:** 2026-05-31 | **Pipeline:** A+ v5.2.0 | **Canonizado em:** v5.2.1 (Bloco MB-01 — backfill Nygard físico; fonte = `implementation-log` do #04-Executor v5.2.0, MB-03)
**Refina / Replica:** [[ADR-040]] (roteamento por projeto/fase — este ADR fixa a EXCEÇÃO cross-projeto do safelog) · herda a observabilidade append-only/anti-leak de ADR-006 (SafeLog — legado, sem arquivo físico)

---

## Contexto

`auto_handoff.emit` resolvia **UM** `resolved_project_path` (`auto_handoff.py:667`) e o
usava TANTO para o handoff JSON (`:671`) QUANTO para o auto-safelog (`:757`);
`emit_terminal` repetia (`:813`). Rotear o handoff para a pasta do projeto
**arrastava o safelog junto** — o **gap #3** reproduzido na Fase 0: debris de safelog
vazaram sob `History-<slug>/{00-Brief,01-Brainstorm,03-Plan}-<slug>/safelog.jsonl`.

O safelog é **telemetria CROSS-PROJETO** (observabilidade do runtime, não do projeto
individual). O <operador> ratificou movê-lo para `engine/safelog.jsonl`.

---

## Decisão

**Desacoplar** o destino do safelog do `project_path` do handoff:

1. Novo resolver `safelog_dir()` retorna `engine_dir()` (um **DIRETÓRIO**;
   `log_execution(project_path=...)` recebe um diretório e apende `safelog.jsonl`).
2. `safelog.log_execution` deriva o **default** de `project_path` de `safelog_dir()`
   (precedência: argumento → env `PIPELINE_PROJECT_PATH` → `safelog_dir()`), matando
   o `Path.cwd()` implícito.
3. `auto_handoff.emit` (`:757`) e `emit_terminal` (`:813`) passam
   `project_path=safelog_dir()` ao log, mantendo `resolved_project_path` **APENAS**
   para o handoff JSON.
4. `git mv A+ AGENTS/safelog.jsonl → engine/safelog.jsonl` preservando **append-only**
   (ADR-006).

Anti-leak (`extra='forbid'` + `_reject_forbidden_keys`) preservado por construção.

---

## Alternativas

### Manter o safelog na raiz do repo e só desacoplar do handoff
- **Rejeitada:** deixaria a observabilidade do runtime fora do runtime e perpetuaria
  um output de execução na raiz.

### Mover o safelog para a pasta do projeto
- **Rejeitada:** viola a distinção inviolável — o safelog é CROSS-PROJETO; é
  exatamente o gap #3.

### `safelog_path()` (arquivo) em vez de `safelog_dir()` (diretório)
- **Rejeitada:** `log_execution(project_path=...)` recebe um DIRETÓRIO e apende
  `SAFELOG_FILENAME`; `safelog_dir()` encaixa no contrato existente sem reescrever a API.

---

## Invariantes

- **INV-041-01** — Existe **um único** `safelog.jsonl` canônico, em `engine/`
  (cross-projeto); NUNCA sob a pasta de um projeto. Qualquer `safelog.jsonl` sob
  `History-<slug>/` é um **leak** (ver [[ADR-040]] / INFO-002).
- **INV-041-02** — O safelog é **append-only** (ADR-006): nenhuma linha existente é
  reescrita ou deletada; só se apende ao fim.
- **INV-041-03** — O destino do **handoff JSON** (por-projeto) e o do **safelog**
  (cross-projeto) são **independentes** — `emit`/`emit_terminal` resolvem dois alvos
  distintos.
- **INV-041-04** — Anti-leak preservado: campos sensíveis (`prompt_content`,
  `api_key`, `*_token`, …) continuam rejeitados por `SafeLogEntry`.

---

## Consequências positivas

- **Gap #3 eliminado:** handoff (por-projeto) e safelog (cross-projeto) têm destinos
  independentes.
- Observabilidade coesa com o runtime em `engine/safelog.jsonl`; append-only preservado.
- Comportamento de log **inalterado** (R-01): muda só o destino, não o conteúdo.

---

## Consequências negativas

- Testes que assumiam o safelog na raiz/cwd precisam ser repointados para `engine/`
  (auditado; fixture autouse `crossproject_safelog_dir` isola o engine real em testes).
- Callers que dependiam de `Path.cwd()` implícito passam a depender do resolver
  (intencional — R-07).

---

## Custo PD

- **Estimado:** ~0.8 PD (resolver + repoint emit/emit_terminal + `git mv` + repoint de
  testes).
- **Real (v5.2.0):** MB-03; `safelog_dir()` + repoint dos 2 call-sites + `git mv`
  preservando append-only; fixture de isolamento adicionada (DESV-02). Canonização
  Nygard retroativa em v5.2.1 = custo marginal.

---

## Rollback

1. **Repointar `emit`/`emit_terminal`** de volta a `resolved_project_path` para o
   safelog (reintroduz o gap #3 — desencorajado).
2. **Reverter o resolver** `safelog_dir()` e o default de `log_execution` para
   `Path.cwd()` + `git mv engine/safelog.jsonl → A+ AGENTS/safelog.jsonl`. Decisão
   registrada em `CHANGELOG.md`.

---

## Critério de revisão

Revisar se algum fluxo legítimo precisar de safelog **por-projeto** (hoje inexistente)
ou se a rotação preguiçosa (ADR-017) interagir mal com `engine/`. Confirmação canônica
pelo gate `find_leaked_safelogs` (INFO-002 / GR-V521-04) que prova **0 safelog sob
`History-<slug>/`** na árvore real.

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1. Decisão original tomada e implementada na v5.2.0 (MB-03, gap #3); fonte de precedência = `implementation-log-roteamento-outputs-higiene.md` (SSOT). Fecha parte de GAP-NEW-096.*
