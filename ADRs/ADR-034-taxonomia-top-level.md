# ADR-034 — Taxonomia top-level do repo (`engine/` `agents/` `memory/` `tests/`) — canonizado retroativamente em v5.2.1

**Status:** Aceito (canonizado retroativamente em v5.2.1) | **Data:** 2026-05-29 | **Pipeline:** A+ v5.0.0
**Refina / Replica:** [[ADR-037]] (`_paths.py` SSOT — os resolvers materializam esta taxonomia) · fundamenta [[ADR-035]] (renumeração linear) e [[ADR-040]]/[[ADR-041]]/[[ADR-042]] (roteamento dentro da taxonomia)
**Atualizada por:** [[ADR-043]] (v5.3.0 — workspace self-contained: a taxonomia passa a resolver a partir do `.workspace-marker.json` na RAIZ de `A+ AGENTS`, não mais da pasta-pai; os domínios top-level são inalterados)
**Proveniência:** decisão tomada na v5.0.0 (2026-05-29), registrada apenas como pointer em `memory/tech-decisions.md:22` + retrospective v5.0.0. **Backfill Nygard físico** em v5.2.1 (honestidade de proveniência — fecha parte de GAP-NEW-096).

---

## Contexto

A Pipeline A+ v5.0.0 reestruturou o repo a partir do husk pré-v5 (`Pipeline/` +
`Agents Memory/`). Faltava um **registro-de-decisão Nygard físico** da taxonomia
top-level. O conteúdo vivia só como pointer em `memory/tech-decisions.md` (L22) e na
retrospective v5.0.0 — um **gap de canonização** (GAP-NEW-096 / antipadrão F9 de
governança: decisão real atrás de uma SSOT secundária, sem ADR físico).

---

## Decisão

Adotar a **taxonomia top-level estável**:

- `engine/` — runtime: `helpers/` + `schemas/` + `safelog.jsonl` (cross-projeto).
- `agents/<NN-nome>/` — prompts dos 13 agentes (00..12), sub-agentes dentro.
- `memory/` — conhecimento **cross-projeto** (patterns / antipatterns / tech-decisions).
- `tests/` — suíte.
- `Templates/` · `ADRs/` · `History/`.

A **SSOT real das decisões** é a pasta `ADRs/`. Os husks `Pipeline/` e `Agents Memory/`
**não existem** no layout v5 (sem aliases — ver [[ADR-036]]).

---

## Alternativas

### Manter husk `Pipeline/` + `Agents Memory/`
- **Rejeitada:** dois esquemas concorrentes de layout geram drift e ambiguidade de
  import; a taxonomia única é auditável.

---

## Invariantes

- **INV-034-01** — A pasta `ADRs/` é a SSOT real das decisões; `memory/tech-decisions.md`
  hospeda só pointers leves.
- **INV-034-02** — Os husks `Pipeline/` e `Agents Memory/` NÃO existem no layout v5
  (sem aliases de compat).
- **INV-034-03** — `memory/` e `engine/safelog.jsonl` são cross-projeto; artefatos-de-fase
  vivem sob `<slug>/History-<slug>/` ([[ADR-040]]).
- **INV-034-04** — (v5.3.0 / [[ADR-043]]) A raiz da taxonomia é resolvida a partir do
  `.workspace-marker.json` na RAIZ de `A+ AGENTS` (workspace self-contained), não mais
  pela composição com o literal `"A+ AGENTS"` ancorada na pasta-pai.

---

## Consequências positivas

- Layout previsível; imports e `_paths` resolvem de uma raiz única.
- GR-50 9/9 PASS na v5.0.0 — a taxonomia **resistiu à implementação sem revisão
  estrutural**.

---

## Consequências negativas

- Canonização tardia (retroativa em v5.2.1) — proveniência marcada explicitamente
  neste ADR para honestidade histórica.

---

## Custo PD

- **Estimado:** parte do esforço de reestruturação v5.0.0 (não isolável — taxonomia é
  transversal).
- **Real (v5.0.0):** validado por GR-50 9/9 PASS. Canonização Nygard retroativa em
  v5.2.1 = custo marginal (escrita do ADR a partir do pointer + retrospective).

---

## Rollback

1. Reintroduzir os husks `Pipeline/` + `Agents Memory/` como aliases (desencorajado —
   reabre o drift que [[ADR-036]] eliminou).
2. Reverter a taxonomia exigiria mover pastas + repointar `_paths.py` + imports —
   alto custo, registrado em `CHANGELOG.md`.

---

## Critério de revisão

Revisar se um novo top-level domain for necessário (sinal de fronteira nova) ou se a
taxonomia exigir aliases de compat (sinal de migração não-atômica — ver [[ADR-036]]).

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1 (Higiene & Canonização de ADR). Decisão original: v5.0.0, 2026-05-29 (pointer em `memory/tech-decisions.md:22`).*
