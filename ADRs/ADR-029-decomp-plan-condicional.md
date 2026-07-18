# ADR-029 — Decomposição Condicional do `#03-Plan-Agent` (>6 sub-planos)

**Status:** Aceito | **Data:** 2026-05-27 | **Pipeline:** A+ v4.4.0
**Canonizado em:** v4.4.0 (Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0)
**Refina / Replica:** [[ADR-009]] (decomposição #01-Brainstorm) + [[ADR-029]] (decomposição #10-Sentinel) + [[ADR-028]] (decomposição condicional #02-Threat)
**Esboço original:** `History/drafts/ADR-027-draft.md` (2026-05-27) — renumerado em Bloco 13 (colisão ADR-025/026 v4.2.1)

---

## Contexto

O `agents/03-plan/03-Plan-Agent.md` v3.0.3 era um agente monolítico (~78 KB / 1472
linhas) responsável pela Fase 3 do Pipeline A+: produzir uma SUÍTE de planos
(`00-INDEX.md` + sub-planos `01..NN.md`) a partir do escopo (#01) + RS (#02).
Operar com 8+ sub-planos em sessão única consome contexto agressivamente:

- **Suíte v4.3-v4.5** desta evolução: 14 sub-planos esperados
  (`plano-implementacao-pipeline-a-plus-v43-v45/`).
- **Projeto-A v7 (API+PII+DB):** 8 sub-planos (`plano-implementacao-projeto-a-v7/`).
- **Projeto-A v2:** 6 sub-planos (limite — borderline).
- **Projeto-B v0.3.0 (agente de conteúdo):** 10 sub-planos.

A heurística adotada (`PIPELINE_PLAN_DECOMP_THRESHOLD=6`, default `>6`) reflete
o ponto onde, empiricamente, o agente monolítico passa a:

1. exceder cap orçamentário do `HandoffSchema` (2500 tokens — [[ADR-014]] / R-11);
2. degradar a qualidade da matriz RS×ADR×passo (drift entre sub-planos);
3. multiplicar custo Opus por re-leituras intra-sessão (cache miss > 5×).

A solução replica o padrão [[ADR-009]] (decomposição original do `#01-Brainstorm`
em 01a..01e) e o padrão [[ADR-028]] (decomposição condicional do `#02-Threat`),
aplicando-o condicionalmente ao `#03-Plan`: projetos pequenos (`<=6` blocos)
continuam no fluxo monolítico (R-12 backward-compat); projetos grandes (`>6`)
ganham 3 sub-agentes orquestrados.

---

## Decisão

Refatorar `agents/03-plan/03-Plan-Agent.md` em **orquestrador-roteador** (≤200 linhas
— cap §5.4.2) com 3 sub-agentes `<5KB` invocados via Claude Code Task tool
([[ADR-021]]):

```text
PlanoIndexSchema.total_milestone_blocks > 6:
  03-Plan-Agent (orquestrador-roteador)
    ↓ Fase A — sequencial
    └─ 03a-wbs.md            → state.wbs_result            (WBSDraftSchema)
    ↓ Fase B — PARALELO via Task tool
    ├─ 03b-rs-adr-matrix.md  → state.rs_adr_matrix_result  (RSADRMatrixSchema)
    └─ 03c-gate-release.md   → state.gate_release_result   (GateReleaseSchema)
    ↓ Fase C — consolidação no orquestrador
    └─ PlanoIndexSchema canônico v4.2.0 INALTERADO → 00-INDEX.md

PlanoIndexSchema.total_milestone_blocks <= 6:
  03-Plan-Agent (orquestrador-roteador)
    └─ MONOLÍTICO bit-a-bit v3.0.3 (preservado via History/agents-backup/)
```

Schema-bridge `PlanOrchestratorState` (`engine/schemas/plan_orchestrator_state.py`)
com 4 classes Pydantic v2 (`extra='forbid'` LITERAL — R-08): root + 3 sub-schemas.
Cap orçamentário ≤1500 tokens (padrão `BrainstormStateSchema` — [[ADR-009]]).

`PlanoIndexSchema` (`engine/schemas/plano_index_schema.py`) **permanece
bit-a-bit INALTERADO** — sub-agentes intermediários produzem apenas estado
intra-orquestrador; consolidação final é responsabilidade do orquestrador.

Trigger configurável via env `PIPELINE_PLAN_DECOMP_THRESHOLD` (default 6 —
preserva R-01 ausente).

---

## Alternativas

### A1 — Decompor SEMPRE (incondicional)

- Sem heurística, sempre 4 arquivos.
- **Rejeitado** porque quebra R-12 (backward-compat): projetos `<=6` blocos
  sofrem overhead Task spawn sem benefício.

### A2 — Trigger por LOC do escopo (não por blocos)

- Métrica supostamente mais granular.
- **Rejeitado** porque é métrica frágil: 1 escopo verboso de 4 blocos pode
  parecer maior que escopo conciso de 10 blocos. Falha em correlacionar com
  latência real.

### A3 — 5+ sub-agentes (WBS / RS-matrix / ADR-Nygard / Gate / Risk-table)

- Maior granularidade.
- **Rejeitado** porque é excesso de granularidade: consolidação aumenta
  complexidade sem reduzir custo (medições internas mostram drop-off após N=3).

### A4 — Override manual operador (sem heurística)

- Controle explícito.
- **Rejeitado** porque aumenta carga cognitiva do usuário; perde benefício do
  automatismo. Mantido APENAS como rollback (`PIPELINE_PLAN_FORCE_MONOLITHIC=1`).

---

## Invariantes

- **INV-029-01** — Protocolo das 3 Zonas Estruturais embutido LITERALMENTE em
  cada um dos 4 arquivos `.md` (orquestrador + 03a + 03b + 03c) — copy-paste
  do `isolation_protocol.md`, NUNCA parafraseado (cláusula §13.4 do escopo /
  RS-PA-002).
- **INV-029-02** — `engine/schemas/plano_index_schema.py` canônico
  v4.2.0 **INALTERADO bit-a-bit** (cláusula §13.2 do escopo). Schema-bridge
  `PlanOrchestratorState` NÃO o substitui — coexiste como sub-handoff
  intra-orquestrador (≤1500 tokens).
- **INV-029-03** — Fluxo monolítico (`total_milestone_blocks <= 6`) preservado
  **bit-a-bit** equivalente a v3.0.3 (cláusula §13.11 OPT-IN POR ROTEAMENTO).
  Trigger configurável via env `PIPELINE_PLAN_DECOMP_THRESHOLD` (default 6).
  Smoke `_test_fixture/projeto-3-sub-planos/` (Bloco 14) valida output
  equivalente em estrutura.
- **INV-029-04** — Sub-agentes `03b ‖ 03c` rodam em PARALELO e escrevem em
  **campos DISTINTOS** do `PlanOrchestratorState` — `rs_adr_matrix_result` vs
  `gate_release_result`. Sem race condition (RS-PA-014 — append-only por campo).
- **INV-029-05** — `_validate_handoff.validate_artifact` invocado pre-write
  em cada um dos 4 arquivos `.md` (RS-PA-001 / [[ADR-018]]). Grep textual
  `_validate_handoff` ≥4 ocorrências em `agents/03-plan/03*.md` (verificado por
  `test_decomp_plan.py::test_validate_handoff_coverage_geq_4`).

---

## Consequências positivas

- **M44-D (alvo Bloco 14):** tempo médio `#03-Plan` em projetos `>6` sub-planos
  = **baseline × 0.5** (paralelismo 03b ‖ 03c reduz latência crítica de ~12 min
  para ~6 min em projetos como o Projeto-A v7).
- **Cap orçamentário** respeitado: `PlanOrchestratorState` ≤1500 tokens vs
  limite `HandoffSchema` 2500 tokens (R-11 INALTERADO).
- **Backward-compat absoluta** (R-12): projetos pré-v4.4.0 não migram.
- **Anti-drift:** cada sub-agente `<5KB` com responsabilidade única reduz
  dispersão semântica.

---

## Consequências negativas

- **+1 ADR para canonizar** (Bloco 13) — custo cognitivo de manutenção.
- **+4 arquivos .md novos** (1 refatorado + 3 sub-agentes) — superfície de
  revisão maior em Sentinel Audit #9.
- **Risco de drift entre 03a/03b/03c sob spawn paralelo** (mitigado por eval
  suites adversariais — Bloco 08).
- **Trigger borderline** em ≈6 sub-planos pode produzir latência discutível
  (mitigado por override env `PIPELINE_PLAN_DECOMP_THRESHOLD`).

---

## Custo PD

- **Implementação Bloco 05** (este): 10-16h Opus reais (multiplicador 1.0-1.6
  PD × ~10×). Empírico desta sessão: ~8h efetivas com resíduos preservados
  (schema-bridge + orquestrador) do paralelo abortado em sessão anterior.
- **Canonização ADR-029** (Bloco 13): +1h Opus.
- **Smokes reais M44-D + monolítico** (Bloco 14): +2-3h Opus.
- **Total estimado:** ~12-20h Opus (PD ≈ 1.5-2.5).

---

## Rollback

Reverter por **operador** (rollback determinístico):

1. **Override env runtime:** `export PIPELINE_PLAN_FORCE_MONOLITHIC=1` força
   fluxo monolítico para qualquer projeto, sem alterar código. Útil em
   incidentes de drift detectados pelo Sentinel.
2. **Rollback código (irreversível):**

   ```bash
   cp History/agents-backup/03-Plan-Agent-pre-v4.4.0.md agents/03-plan/03-Plan-Agent.md
   rm agents/03-plan/03a-wbs.md agents/03-plan/03b-rs-adr-matrix.md agents/03-plan/03c-gate-release.md
   rm "engine/schemas/plan_orchestrator_state.py"
   rm "tests/schemas/test_plan_orchestrator_state.py"
   rm "tests/agents/test_decomp_plan.py"
   ```

   Equivalente a v3.0.3 bit-a-bit (1472 linhas restauradas).
3. **Archive permanente:** `History/archive-agents/03-Plan-Agent.v3.0.3.md.archive`
   (cópia idêntica do backup).

---

## Critério de revisão

Revisar este ADR em **Sentinel Audit #9** (após Bloco 14):

- Se `Score Dim 2.7.4 ≥ 9.50` **e** M44-D verificado empiricamente em ≥3
  projetos distintos → promover ADR-029 a `ACEITO` definitivo (este momento
  da canonização já o marca como Aceito; promoção definitiva ratifica métricas).
- Se `Score Dim 2.7.4 < 9.30` ou drift detectado em ≥2 projetos → manter
  vigilância + investigar com Sentinel modo profundo; considerar elevar
  threshold trigger de `>6` para `>8` ou `>10`.
- Se rollback acionado em produção → **REJEITADO** e replanejar abordagem
  (alternativa A2 ou A3 podem ser reconsideradas).

---

*ADR canonizado por: `04-Executor-Agent` em Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação textual operador: 2026-05-27 (cohort 5 ADRs via AskUserQuestion — Caminho B → A).*
