# ADR-028 — Decomposição CONDICIONAL do `#02-Threat-Agent` em orquestrador-roteador + 4 sub-agentes (Modo Completo)

**Status:** Aceito | **Data:** 2026-05-27 | **Pipeline:** A+ v4.4.0
**Canonizado em:** v4.4.0 (Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0)
**Refina / Replica:** [[ADR-009]] (decomposição #01-Brainstorm) + [[ADR-027]] (decomposição #10-Sentinel)
**Esboço original:** `History/drafts/ADR-026-draft.md` (2026-05-26) — renumerado em Bloco 13 (colisão ADR-025/026 v4.2.1)

---

## Contexto

O agente `#02-Threat-Agent` (v1.0.1 — Audit #6) é hoje monolítico (~600 linhas)
e suporta DOIS modos operacionais distintos:

- **Modo Simplificado** — fluxo enxuto para projetos sem PII / sem auth externa
  / sem DB persistido (CLI scripts, agentes locais, ferramentas internas).
  Wall-time observado em fixtures como o Projeto-B (agente local) reduzido: ~30-40 min.
- **Modo Completo** — STRIDE + OWASP Top-10 + ASI (LLM-specific) + DREAD
  5 dimensões + matriz threat→RS + consolidação. Wall-time observado em projetos
  API+PII+DB como o Projeto-A: **~6 horas** (baseline registrado no #02 HÍBRIDO
  AGRAVADO).

Problemas observados:

- **Modo Completo é o gargalo (M44-C):** ~6h de wall-time no Projeto-A, com a
  etapa STRIDE+OWASP sendo serial (poderia ser paralela porque os dois
  frameworks são **ortogonais**).
- **Modo Simplificado funciona bem em monolítico:** projetos pequenos são
  auditáveis em uma única passada do agente. Decompor o Modo Simplificado
  **adicionaria overhead sem ganho** (paralelizar 5 sub-tasks triviais sobre
  CLI 200-linhas piora a relação custo/benefício).
- **Subscore 2.7.1 (Prompt Engineering) estagnado em 9.0** desde Audit #5 —
  meta-harness reporta dificuldade em iterar prompt-craft focado por framework
  dentro do monolítico.

Métrica de oportunidade (F44-02 / escopo §5.4):

- **M44-C:** Modo Completo wall-time **× 0.6** baseline (Projeto-A 6h → **≤3.6h**;
  alvo ~3-3.5h).
- **M44-E:** subscore 2.7.1 ≥9.5 no próximo Audit #9.

Padrão precedente: [[ADR-009]] (Pipeline A+ v4.0.0) decompôs `#01-Brainstorm-Agent`
em orquestrador + 5 sub-agentes; [[ADR-027]] (Pipeline A+ v4.4.0) decompôs
`#10-Sentinel-Agent` em orquestrador + 4 sub-agentes. Em ambos os casos o
resultado foi: |delta score| ≤ 0.1 vs monolítico + wall-time reduzido + caps
<5KB por sub-agente.

Cláusula §13.11 do escopo (OPT-IN POR ROTEAMENTO — INVIOLÁVEL): *"Decomposição
NÃO é universal: apenas projetos que historicamente acionam Modo Completo
(PII ∧ auth_externa ∧ DB_persistido) recebem a decomposição. Modo Simplificado
fica monolítico para preservar ergonomia em projetos pequenos."*

---

## Decisão

Refatorar `#02-Threat-Agent` em **orquestrador-roteador**:

1. **Orquestrador (`agents/02-threat/02-Threat-Agent.md` v2.0.0)** — ≤200 linhas. Detecta
   Modo Simplificado vs Completo via heurística canônica:
   `(PII detectada) AND (auth_externa ≠ none) AND (DB_persistido ≠ none)`
   OR flag explícita `modo_threat_override: completo` no `context.md`.
2. **Modo Simplificado — PRESERVADO MONOLÍTICO** (cláusula §13.11). Orquestrador
   executa STRIDE+OWASP+DREAD+RS em sequência única, sem spawn de sub-agentes.
   Output bit-a-bit equivalente ao v4.2.0.
3. **Modo Completo — DECOMPOSTO em 4 sub-agentes (`.md`, cada <5KB):**
   - `02a-stride.md` (STRIDE 6 categorias: S/T/R/I/D/E).
   - `02b-owasp.md` (OWASP Top-10 + ASI LLM-specific Top-10).
   - `02c-dread.md` (DREAD scoring 5 dimensões D-R-E-A-D + `dread_3_legacy`).
   - `02d-rs-consolidation.md` (dedup determinístico + `ThreatModelSchema`
     canônico v4.2.0 INALTERADO).
4. **Topologia paralela via Task tool nativo ([[ADR-021]]):**
   `02a ‖ 02b → 02c → 02d`.
5. **Schema-bridge intra-#02 (`engine/schemas/threat_orchestrator_state.py`)** —
   4 classes principais + 3 sub-classes Pydantic v2 com `ConfigDict(extra="forbid")`
   LITERAL (8 ocorrências grep): `ThreatOrchestratorState` (cap ≤1500 tokens),
   `StrideFindingsSchema`, `OwaspFindingsSchema`, `DreadScoringSchema`,
   sub-classes `StrideFinding`, `OwaspFinding`, `DreadScore`.
6. **Backward-compat absoluto:** `ThreatModelSchema` canônico v4.2.0 **INALTERADO
   bit-a-bit** (cláusula §13.2); `HandoffSchema` externo ([[ADR-014]])
   **inalterado**; `auto_handoff._CANONICAL_AGENT_PREFIXES` **inalterado**
   (sub-agentes 02a..02d são intra-orquestrador, não top-level).

---

## Alternativas

### Decompor TAMBÉM o Modo Simplificado em sub-agentes mínimos

- Uniformidade do design.
- **Rejeitado** porque (a) viola cláusula §13.11 (OPT-IN POR ROTEAMENTO);
  (b) overhead de spawn paralelo Task tool para fluxo trivial (CLI 200-linhas)
  piora wall-time; (c) usuário com projeto pequeno paga custo de complexidade
  sem ganho mensurável.

### Granularizar STRIDE em 6 sub-sub-agentes (um por categoria S/T/R/I/D/E)

- Paralelismo extremo.
- **Rejeitado** porque (a) 6 sub-agentes <5KB por categoria fica redundante
  (cada um é só "aplique categoria X ao context.md"); (b) Task tool spawn
  overhead supera ganho marginal; (c) padrão [[ADR-009]] mostrou 4-5 sub-agentes
  ser ótimo; (d) consolidação de 6 outputs distintos aumenta complexidade do
  02d sem benefício.

### Manter monolítico mas paralelizar SÓ STRIDE+OWASP internamente

- Reuso máximo do código atual.
- **Rejeitado** porque (a) não destrava M44-E (subscore 2.7.1 — prompt-craft
  focado por framework continua difícil em monolítico); (b) wall-time melhora
  marginalmente (~4.5h, não atinge meta ≤3.6h); (c) não replica padrão
  [[ADR-009]] / [[ADR-027]] já validados.

---

## Invariantes

- **INV-028-01** — **Modo Simplificado monolítico preservado** (cláusula §13.11
  OPT-IN POR ROTEAMENTO INVIOLÁVEL): Projetos sem PII∧auth∧DB acionam fluxo
  monolítico v4.2.0 idêntico. ZERO spawn Task tool. Output bit-a-bit equivalente.
  RS-PA-014 preservação.
- **INV-028-02** — `ThreatModelSchema` canônico v4.2.0 **INALTERADO bit-a-bit**
  (cláusula §13.2): `02d-rs-consolidation` produz output validável contra o
  schema canônico sem campos novos / sem renames / sem mudança de tipos. Testes
  `test_b_threat_model_schema_inalterado` + `test_j_threat_model_schema_validate_continua_canonico`.
- **INV-028-03** — Cada sub-agente `.md` < 5120 bytes (cap §5.4.4 do escopo).
  Orquestrador `.md` ≤200 linhas (cap §5.4.2).
- **INV-028-04** — Schema-bridge `ThreatOrchestratorState` ≤1500 tokens
  (heurística `len(model_dump_json())//4` enforçada via `model_validator`).
- **INV-028-05** — RS-PA-012 ZERO PERDA: consolidação 02d preserva 100% dos
  achados (`len(output.threats) ≥ len(stride.findings) + len(owasp.findings) − N_dedup_legitimo`).
  Eval `test_rs_pa_012_zero_perda.py` BLOQUEIA release v4.4.0 se vermelho.

---

## Consequências positivas

- **M44-C atingível:** paralelismo `02a ‖ 02b` corta a etapa STRIDE+OWASP
  pela metade (~50% wall-time da fase).
- **M44-E mais provável:** sub-agentes <5KB permitem iteração focada de
  prompt-engineering por framework (STRIDE-específico, OWASP-específico,
  DREAD-específico).
- **Modo Simplificado intacto** — projetos pequenos não pagam custo de
  complexidade.
- **Eval por sub-agente** (Bloco 08) permite teste isolado por fase.

---

## Consequências negativas

- **Risco de drift entre sub-agentes** (R-01 do sub-plano §RISCOS). Mitigado
  por RS-PA-012 (zero perda) + dedup determinístico.
- **Risco de double-counting** se STRIDE e OWASP cobrirem mesmo asset com
  descrições próximas. Mitigado por dedup determinístico em 02d (chave:
  `asset_normalizado + descricao_normalizada`).
- **Risco de RS-PA-014 violação** (write-race entre 02a‖02b). Mitigado por
  design append-only no schema-bridge (cada sub-agente escreve em campo
  distinto do state: `stride_result` vs `owasp_result`).
- 4 sub-agentes `.md` adicionais (~18 KB total) + 1 schema-bridge (~12 KB) —
  ainda menor que monolítico v1.0.1 do `#02-Threat-Agent`.

---

## Custo PD

- **Estimado:** 1.8-2.6 PD (sub-plano Bloco 04 / 04-decomp-threat.md §estimativa).
- **Real:** ~3-4 horas com multiplicador ~10× polish-driven (replica padrão
  [[ADR-027]]).

---

## Rollback

Em caso de regressão detectada por Sentinel Audit #9:

1. **Rollback parcial via env flag:** definir `PIPELINE_THREAT_DECOMP_DISABLE=1`
   no `.env` do workspace. Orquestrador detecta a flag e força Modo Simplificado
   (monolítico) em TODOS os casos, ignorando o roteador (PII∧auth∧DB).
   Decomposição fica disponível mas inativa.
2. **Rollback total:**
   - Restaurar `agents/02-threat/02-Threat-Agent.md` do baseline v4.2.0-2026-05-15
     (`02-Threat-Agent.md.bak`, snapshot preservado da release v4.2.0; arquivado
     em History/ no MB-07).
   - Remover `agents/02-threat/02{a,b,c,d}-*.md` (4 sub-agentes).
   - Remover `engine/schemas/threat_orchestrator_state.py`.
   - `auto_handoff.py` NÃO sofre alteração (cláusula §13.8 — INV-028-02).
3. **Decisão fica registrada** em CHANGELOG.md + memória do operador
   (`feedback_threat_decomp_rollback_2026_XX.md`).

---

## Critério de revisão

O ADR-028 é re-avaliado em **Sentinel Audit #9** (pós-v4.4.0):

- **Aprovado canonicamente** se:
  - `wall-time Modo Completo ≤ 4 horas` em fixture API-derivada (alvo M44-C
    ≤3.6h relaxado +10% para Audit; meta ideal ~3-3.5h).
  - `wall-time Modo Simplificado` inalterado (idêntico a v4.2.0 ± 5%).
  - `RS-PA-012` verde (`delta_perda == 0` em fixture 10 STRIDE + 8 OWASP).
  - `subscore_2_7_1 ≥ 9.5` (meta M44-E).
- **Rollback parcial via env flag** se ≥1 das 4 metas falhar mas outras 3
  forem verdes (mantém código, desativa runtime).
- **Rollback total** se `ThreatModelSchema` output divergir bit-a-bit do
  v4.2.0 (regressão INV-028-02 — INVIOLÁVEL).

---

*ADR canonizado por: `04-Executor-Agent` em Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação textual operador: 2026-05-27 (cohort 5 ADRs via AskUserQuestion — Caminho B → A).*
