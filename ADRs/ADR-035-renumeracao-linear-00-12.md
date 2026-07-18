# ADR-035 — Renumeração linear 00→12 dos agentes (12-retrospective TERMINAL; `CANONICAL_12_GATES` position-agnostic) — canonizado retroativamente em v5.2.1

**Status:** Aceito (canonizado retroativamente em v5.2.1) | **Data:** 2026-05-29 | **Pipeline:** A+ v5.0.0
**Refina / Replica:** [[ADR-034]] (taxonomia top-level — a cauda renumerada vive em `agents/<NN-nome>/`)
**Proveniência:** decisão v5.0.0 (2026-05-29), registrada como pointer em `memory/tech-decisions.md:22`. **Backfill Nygard físico** em v5.2.1 (fecha parte de GAP-NEW-096).

---

## Contexto

Pré-v5, a cauda de agentes tinha numeração **não-linear** (07-staff, 08-retrospective,
09-sentinel, 10-review, 11-observability, 12-docs) — o número **não** comunicava a
posição de execução. A decisão de linearizar foi registrada só como pointer
(`tech-decisions.md:22`).

---

## Decisão

**Renumerar os agentes de forma LINEAR** (número = posição de execução):
`07-observability`, `08-staff`, `09-docs`, `10-sentinel`, `11-review`,
`12-retrospective` (**TERMINAL** — maior número).

`AGENT_NAMES` (em `SafeLogEntry`) e `_CANONICAL_AGENT_PREFIXES` (em `auto_handoff`)
migram em **lockstep** — qualquer drift entre eles quebra `emit_terminal` e todo
handoff/emit da cauda (o schema rejeita nome não-canônico). `CANONICAL_12_GATES`
(G01..G12) permanecem **position-agnostic** (os gates não dependem do número do agente).

Identidade preservada (o número muda, o agente não): `07-observability` (era 11),
`08-staff` (era 07), `09-docs` (era 12), `10-sentinel` (era 09), `11-review` (era 10),
`12-retrospective` (era 08).

---

## Alternativas

### Manter numeração legada + aliases
- **Rejeitada:** aliases mascaram drift e quebram a invariante número==posição; a
  renumeração total é mais honesta (ver [[ADR-036]] — migração sem aliases).

---

## Invariantes

- **INV-035-01** — Número do agente = posição de execução na cadeia (00..12);
  `12-retrospective` é TERMINAL (maior número).
- **INV-035-02** — `AGENT_NAMES` (`SafeLogEntry`) ↔ `_CANONICAL_AGENT_PREFIXES`
  (`auto_handoff`) migram **em lockstep**; nome não-canônico ⇒ `ValidationError`.
- **INV-035-03** — `CANONICAL_12_GATES` (G01..G12) são **position-agnostic** — não
  dependem do número do agente.

---

## Consequências positivas

- Número do agente comunica sua posição na cadeia; handoffs e safelog ficam
  **auto-explicativos**.

---

## Consequências negativas

- `SafeLogEntry` rejeita nomes legados (ex.: `08-retrospective`) — **OBS-07-B** (alias
  de leitura) diferido a v5.3.0+.

---

## Custo PD

- **Estimado:** parte da reestruturação v5.0.0 (renumeração + lockstep + testes).
- **Real (v5.0.0):** validado por GR-50 9/9 PASS; lockstep `AGENT_NAMES` ↔
  `_CANONICAL_AGENT_PREFIXES` confirmado em suíte. Canonização Nygard retroativa em
  v5.2.1 = custo marginal.

---

## Rollback

1. Reintroduzir a numeração legada + aliases de leitura (resolve OBS-07-B mas reabre
   o drift — desencorajado).
2. Reverter exigiria re-renumerar `agents/` + `AGENT_NAMES` + `_CANONICAL_AGENT_PREFIXES`
   em lockstep; registrado em `CHANGELOG.md`.

---

## Critério de revisão

Revisar se um agente novo entrar **no meio** da cadeia (exigirá renumeração ou sufixo);
confirmar o lockstep `AGENT_NAMES` ↔ `_CANONICAL_AGENT_PREFIXES` a cada mudança da cauda.

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1. Decisão original: v5.0.0, 2026-05-29 (pointer em `memory/tech-decisions.md:22`).*
