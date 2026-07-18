# ADR-027 — Decomposição do `#10-Sentinel-Agent` em orquestrador + 4 sub-agentes

**Status:** Aceito | **Data:** 2026-05-27 | **Pipeline:** A+ v4.4.0
**Canonizado em:** v4.4.0 (Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0)
**Refina / Replica:** [[ADR-009]] (decomposição #01-Brainstorm — padrão precedente)
**Esboço original:** `History/drafts/ADR-025-draft.md` (2026-05-26) — renumerado em Bloco 13 (colisão ADR-025 v4.2.1)

---

## Contexto

O agente `#10-Sentinel` (v1.0.3 — Audit #6 = 9.10 Dim 2.7) tornou-se monolítico
(~41 KB / 926 linhas) reunindo 9 fases (F01..F09): gate Modo Agente, verificação
de integridade, leitura de `sentinel-memory/`, recepção do alvo, descoberta de
artefatos (inventário), busca web (3-5 queries Tavily SERIAIS), gap analysis,
Score Dim 2.7 (6 subdimensões + pesos canônicos), geração + save do relatório,
atualização de `sentinel-memory/`.

Problemas observados em produção:

- **Wall-time alto:** Audit completo ~30 min (baseline Audit #6 sobre Pipeline A+ v4.0.0).
- **Cobertura Tavily limitada:** ~5 queries seriais. Crescer para 12+ seria
  custoso em wall-time mantendo serial.
- **Subscore 2.7.1 (Prompt Engineering) estagnado em 9.0** desde Audit #5 —
  meta-harness reporta dificuldade de iteração focada em prompt-craft com
  agente monolítico.
- **Context window pressure:** orquestrador + system prompt do v1.0.3 consome
  ~12k tokens, deixando margem reduzida para fixtures de eval ([[ADR-010]]).

Métrica de oportunidade (F44-01 / escopo §5.2):

- **M44-A** — wall-time-alvo ≤18min (target ~15min).
- **M44-B** — cobertura ≥12 queries Tavily (de ~5 paralelas).
- **M44-E** — subscore 2.7.1 ≥9.5 no próximo Audit #9.

Padrão precedente: [[ADR-009]] (Pipeline A+ v4.0.0) decompôs `#01-Brainstorm-Agent`
(~62 KB) em orquestrador 179 linhas + 5 sub-agentes (`01a..01e`) `<5KB` cada,
com handoff intra-cadeia via `BrainstormStateSchema` (≤1500 tokens). Resultado:
score qualidade do escopo preservado ou ampliado em 3 projetos consecutivos
pós-split (Projeto-A API+PII+DB + Projeto-B agente local + Pipeline self-test).

---

## Decisão

Decompor `#10-Sentinel` em:

1. **Orquestrador (`agents/10-sentinel/10-Sentinel-Agent.md` v2.0.0)** — ≤200 linhas.
   Contém Regras Invioláveis 1-12, Protocolo das 3 Zonas literal, topologia
   de execução, contrato externo, roteamento e chamada `auto_handoff.emit()` final.

2. **4 sub-agentes (`.md`, cada <5KB):**
   - `10a-inventario.md` (F04 — inventário).
   - `10b-web-search.md` (F05 — 3-12 queries Tavily PARALELAS).
   - `10c-gap-analysis.md` (F06 — 3 sub-sub-tasks paralelas: práticas / antipadrões / tech superada).
   - `10d-score-dim27.md` (F07 — Score Dim 2.7 com 6 subdimensões + pesos canônicos).

3. **Schema-bridge intra-#09 (`engine/schemas/sentinel_orchestrator_state.py`)** —
   5 classes Pydantic v2 com `ConfigDict(extra="forbid")` LITERAL:
   `SentinelInventorySchema`, `SentinelWebFindingsSchema`,
   `SentinelGapAnalysisSchema`, `SentinelScoreSchema`,
   `SentinelOrchestratorState` (cap ≤1500 tokens — réplica [[ADR-009]]).

4. **Topologia paralela via Task tool nativo ([[ADR-021]]):**
   `10a → (10b ‖ 10c) → 10d`.

5. **Backward-compat absoluto:** `HandoffSchema` externo `#08 → #10 → #12`
   cap 2500 tokens ([[ADR-014]]) **INALTERADO**; `auto_handoff.py`
   `_CANONICAL_AGENT_PREFIXES` **não modificadas** (`10-sentinel` já era
   canônico desde v3.0.0). CANONICAL_12_GATES ([[ADR-015]]) **inalterado**.

---

## Alternativas

### Manter monolítico + paralelizar SÓ web search internamente

- Reuso máximo do código atual.
- **Rejeitado** porque (a) não destrava M44-E (subscore 2.7.1) — prompt-craft
  sobre monolítico continua difícil; (b) wall-time melhora marginalmente
  (~25min), não atinge meta ≤18min; (c) não replica padrão [[ADR-009]] já validado.

### Decompor em 5 sub-agentes (split F04 + F05/F06 + F07 + F08 + F09)

- Maior granularidade.
- **Rejeitado** porque (a) F08 (relatório) e F09 (memory write) são consolidação
  determinística no orquestrador — split os tornaria sub-handoffs sem ganho
  real; (b) 5 sub-agentes excederiam capacidade típica do Task tool em uma
  sessão sem perda de paralelismo; (c) padrão [[ADR-009]] mostrou 4-5 ser ótimo.

### Decompor em 4 sub-agentes SEM schema-bridge intra-#09

- Menos código.
- **Rejeitado** porque (a) viola R-04 — handoff entre sub-agentes precisa ser
  auditável; (b) viola R-08 — schema Pydantic é a linguagem única de contratos;
  (c) impede `_validate_handoff` pre-write em sub-agentes (RS-PA-001).

---

## Invariantes

- **INV-027-01** — `engine/schemas/isolation_protocol.md` é SSOT canônico
  das 3 Zonas. Orquestrador e 4 sub-agentes citam **literalmente** o trecho
  linhas 76-87 (cláusula §13.4 do escopo).
- **INV-027-02** — Backward-compat: `HandoffSchema` externo ([[ADR-014]]),
  CANONICAL_12_GATES ([[ADR-015]]), `auto_handoff._CANONICAL_AGENT_PREFIXES`
  **inalterados**. Pipeline v4.4.0 executa projetos da era v4.2.0 sem migração.
- **INV-027-03** — Todos os 5 schemas novos têm `ConfigDict(extra="forbid")`
  LITERAL no source (grep retorna ≥5 ocorrências).
- **INV-027-04** — `|delta Dim 2.7| ≤0.1` vs baseline canônico (Audit #6 = 9.10)
  — RS-PA-013 BLOQUEANTE.
- **INV-027-05** — Cada sub-agente `.md` < 5120 bytes; orquestrador `.md`
  ≤200 linhas; schema-bridge append-only (orquestrador é único autor de cada
  campo de `SentinelOrchestratorState` — RS-PA-014, sem write-races entre
  sub-agentes paralelos 10b‖10c).

---

## Consequências positivas

- **M44-A atingível:** paralelismo `10b ‖ 10c` corta a etapa de busca+análise
  pela metade.
- **M44-B atingível:** 12 queries paralelas em 10b sem aumentar wall-time.
- **M44-E mais provável:** sub-agentes <5KB permitem iteração focada de
  prompt-engineering em F05/F06/F07.
- **Eval suite por sub-agente** (Bloco 08) permite teste isolado por fase.

---

## Consequências negativas

- **Risco de drift entre sub-agentes** (R-01 do sub-plano §RISCOS). Mitigado
  por RS-PA-013 (eval comparativa).
- **Risco de write-race** entre 10b e 10c (RS-PA-014). Mitigado por
  append-only no schema-bridge (sub-agentes retornam ao orquestrador, não
  escrevem em disco).
- **Risco de quota Tavily exceder** se 10b spawnar 12 queries paralelas.
  Mitigado por `_quota.py` pre-call + ddgs fallback.
- 4 sub-agentes `.md` adicionais (~20 KB total) — ainda menor que monolítico
  v1.0.3 (41 KB). `+1` schema-bridge (~12 KB) — primeiro schema-bridge desde
  `BrainstormStateSchema` ([[ADR-009]]).

---

## Custo PD

- **Estimado:** 1.8-2.6 PD (sub-plano Bloco 03 / 03-decomp-sentinel.md §estimativa).
- **Real (sessão única Opus 4.7 HÍBRIDO POLISH-DRIVEN):** ~4-5 horas com
  multiplicador ~10× (replica padrão de Block 4 [[ADR-009]]).

---

## Rollback

Em caso de regressão detectada por Audit Sentinel #9:

1. **Rollback parcial (preferido):** manter 10a + 10d **seriais** ao
   orquestrador; paralelizar **SOMENTE** 10b ‖ 10c. Manter schema-bridge.
2. **Rollback total:**
   - Restaurar `agents/10-sentinel/10-Sentinel-Agent.md` do backup
     `History/archive-agents/09-Sentinel-Agent.v1.0.3.md.archive` (preservado
     em Bloco 03 / Passo 3.2).
   - Remover `agents/10-sentinel/10{a,b,c,d}-*.md` (4 sub-agentes).
   - Remover `engine/schemas/sentinel_orchestrator_state.py` (1 schema-bridge).
   - Restaurar `auto_handoff.py` se houver patch (Bloco 03 NÃO patcha — INV-027-02).
3. **Decisão fica registrada** em CHANGELOG.md + memória do operador
   (`feedback_sentinel_decomp_rollback_2026_XX.md`).

---

## Critério de revisão

O ADR-027 é re-avaliado em **Audit Sentinel #9** (pós-v4.4.0):

- **Aprovado canonicamente** se:
  - `score_dim_2_7 ≥ 9.10` (não regressão vs Audit #6 baseline).
  - `subscore_2_7_1 ≥ 9.5` (meta M44-E).
  - Wall-time `≤ 18 min` (meta M44-A).
  - Cobertura Tavily `≥ 12 queries` (meta M44-B).
  - Zero write-races detectados em smoke (RS-PA-014).
- **Rollback parcial** se ≥1 das 4 metas falhar mas `|delta| ≤0.1`.
- **Rollback total** se `|delta Dim 2.7| > 0.1` vs baseline (regressão funcional
  — RS-PA-013 BLOQUEANTE).

---

*ADR canonizado por: `04-Executor-Agent` em Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação textual operador: 2026-05-27 (cohort 5 ADRs via AskUserQuestion — Caminho B → A).*
