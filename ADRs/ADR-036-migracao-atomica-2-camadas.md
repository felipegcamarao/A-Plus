# ADR-036 — Migração total atômica em duas camadas, gate zero-órfã, sem aliases — canonizado retroativamente em v5.2.1

**Status:** Aceito (canonizado retroativamente em v5.2.1) | **Data:** 2026-05-29 | **Pipeline:** A+ v5.0.0
**Refina / Replica:** [[ADR-034]] (taxonomia top-level — a camada física move para ela) · [[ADR-035]] (renumeração — a camada lógica)
**Proveniência:** decisão v5.0.0 (2026-05-29), pointer em `memory/tech-decisions.md:22`. **Backfill Nygard físico** em v5.2.1 (fecha parte de GAP-NEW-096).

---

## Contexto

A reestruturação v5.0.0 movia **simultaneamente** o layout (camada **física**:
pastas/arquivos) e a numeração (camada **lógica**: refs). Havia risco de um estado
intermediário inconsistente (refs apontando para paths já movidos, ou vice-versa). A
decisão de como sequenciar foi registrada só como pointer.

---

## Decisão

Executar a migração em **DUAS CAMADAS ATÔMICAS**:

1. **Física** — mover pastas/arquivos para a nova taxonomia ([[ADR-034]]).
2. **Lógica** — renumerar as refs ([[ADR-035]]).

Com um **GATE ZERO-ÓRFÃ** (grep ancorado) **entre** as camadas e **SEM aliases de
compat**: qualquer referência órfã fora da allowlist documentada **bloqueia** o gate.
A consistência é provada pela completude (zero órfãos), não assumida.

---

## Alternativas

### Migração incremental com aliases temporários
- **Rejeitada:** aliases viram dívida permanente; o gate zero-órfã força consistência
  total de uma vez (sem janela de inconsistência publicada).

---

## Invariantes

- **INV-036-01** — A migração é **atômica por camada** (física, depois lógica), com
  gate zero-órfã entre elas.
- **INV-036-02** — **Sem aliases de compat** — qualquer ref órfã fora da allowlist
  bloqueia o gate.
- **INV-036-03** — A completude (zero órfãos) é **provada por grep ancorado**, não
  assumida.

---

## Consequências positivas

- Sem janela de inconsistência publicada; o gate zero-órfã **prova** a completude.

---

## Consequências negativas

- Exige um gate executável de varredura (grep ancorado) por camada — custo de processo.

---

## Custo PD

- **Estimado:** parte da reestruturação v5.0.0 (migração em 2 camadas + gate por camada).
- **Real (v5.0.0):** GR-50 9/9 PASS; gate zero-órfã verde entre as camadas.
  Canonização Nygard retroativa em v5.2.1 = custo marginal. (Este princípio inspira o
  gate de canonização G-a / `test_adr_canonization.py` da v5.2.1 — "gate executável >
  prosa".)

---

## Rollback

1. Reverter exigiria re-mover as pastas (camada física) + re-renumerar (camada lógica),
   re-rodando o gate zero-órfã em cada passo — alto custo, registrado em `CHANGELOG.md`.
2. Não há rollback parcial seguro (a atomicidade é o ponto).

---

## Critério de revisão

Revisar se uma migração futura **não puder** ser atômica (exigirá estratégia de aliases
versionada — exceção explícita a INV-036-02).

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1. Decisão original: v5.0.0, 2026-05-29 (pointer em `memory/tech-decisions.md:22`).*
