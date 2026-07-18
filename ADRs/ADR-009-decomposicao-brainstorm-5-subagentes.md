# ADR-009 — Decomposição do `#01-Brainstorm` em orquestrador + 5 sub-agentes (01a..01e)

**Status:** Aceito (canonização retroativa) | **Decisão original:** 2026-04-26 (v4.0.0, Block 4) | **Canonizado fisicamente:** 2026-07-01 (v5.5.0, REL-02.11)
**Contrato executável:** `agents/01-brainstorm/01-Brainstorm-Agent.md` + `01a..01e` + `BrainstormStateSchema`
**Cláusula de revisão:** ATIVA na decisão original — medição e disposição no ciclo v5.5.0 (REL-02.5, gate humano R-03)

> Canonização retroativa (R-CANON, ciclo `governanca-v550`): decisão de v4.0.0 já
> implementada, citada 19+ vezes nos prompts e no CHANGELOG. Nenhum comportamento
> muda. Este arquivo também dá arquivo físico à cláusula de revisão vencida
> (achado PR-09) para que o ADR-revisão do REL-02.5 tenha fonte citável.

---

## Contexto

O `#01-Brainstorm` monolítico v2.3.0 concentrava captura, deep-dive, pesquisa,
refinamento e entregável num único prompt gigante — difícil de manter, impossível
de cachear por fase e com risco de perda de disciplina nas transições. O Block 4
da evolução v4.0.0 decidiu decompor.

## Decisão

**Decomposição em orquestrador fino + 5 sub-agentes** com handoff JSON validado:

- `01a-captura` → `01b-deep-dive` → `01c-pesquisa` → `01d-refinamento` →
  `01e-entregavel`; estado intra-fase em `brainstorm-state-[slug].json`
  (`BrainstormStateSchema`) — único caso da pipeline que não usa `auto_handoff`
  entre sub-fases (o `01e` chama `emit()` para o `#02`).
- Caps: cada sub-agente < 5 KB; orquestrador < 200 linhas (regime posteriormente
  fiscalizado pelo lint — RS-SEG-016).
- Regras Invioláveis #1–#3 (R-INV1..3) mantidas canônicas no orquestrador e
  herdadas pelos sub-agentes.
- **Modo Delta**: continuação de projeto existente pula APENAS `01a`; o gate de
  profundidade NÃO é pulado (endurecido depois por [[ADR-046]]/[[ADR-050]]).

**Cláusula de revisão (texto original da v4.0.0, preservado verbatim):**

> se em 3 projetos consecutivos pós-split o score qualidade do escopo (medido pelo
> `12-Retrospective`) for < v2.3.0 monolítico, reverter em v4.1.0.

## Invariantes (vivos hoje)

- **INV-009-01** — Handoff intra-fase validado por `BrainstormStateSchema`
  (`extra="forbid"`).
- **INV-009-02** — R-INV1..3 nunca desabilitadas por sub-agente ou modo.
- **INV-009-03** — Caps de tamanho fiscalizados (`test_caps_adr027.py`; a dívida
  pré-existente dos 01a-e está baselinada para burn-down).

## Consequências

- **Positivas:** fases de brainstorm independentes e auditáveis; a disciplina de
  profundidade ganhou gate próprio ([[ADR-050]]).
- **Negativas:** a cláusula de revisão ficou 5 versões sem medição (achado PR-09) —
  disposição formal no ADR-revisão do ciclo v5.5.0; o banco de perguntas inline
  (PR-15) segue para REL-04.1.

---

*Canonização retroativa no ciclo `governanca-v550` (v5.5.0, REL-02.11) — decisão
original preservada; arquivo novo, conteúdo antigo (RS-PA-010 respeitado).*
