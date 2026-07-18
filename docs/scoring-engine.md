# Scoring Engine — fonte canônica de TODAS as fórmulas de score da Pipeline A+

> **SSOT das fórmulas** (v5.5.0 / REL-02.2 do roadmap — fecha o achado PR-21:
> fórmulas espalhadas/divergentes; e o PR-28: dimensões A–F sem definição inline).
> Os agentes **referenciam este documento e nunca redefinem** fórmula ou peso; em
> divergência, este documento manda. Alterar QUALQUER fórmula/peso exige ADR
> (baseline comparativo entre ciclos quebra sem registro).
> Lockstep fiscalizado por `tests/test_scoring_lockstep.py` (fórmula no doc ==
> fórmula citada nos prompts).

---

## 1. `#06-Security` — Score de auditoria de segurança

```
SCORE FINAL = (0.60 × RS_score) + (0.40 × Varredura_score)
```

- **RS_score (0–10):** proporção de Requisitos de Segurança (RS-XXX do
  threat-model) CONFIRMADOS no código real, evidence-first (todo RS confirmado
  cita arquivo:linha).
- **Varredura_score (0–10):** resultado da varredura manual (6 categorias) +
  scanners (`bandit`, `pip-audit`).
- **Gate técnico inegociável:** `SCORE FINAL < 6.0` ⇒ `block_next_phase=True`.
  Este gate NÃO é destravável por GO do operador (INV-060-03 — corrige-se a
  causa, não o gate).
- Quando um item aparece nas duas origens (RS + varredura), referenciar ambas —
  nunca contar em dobro.

## 2. `#10-Sentinel` — Dim 2.7 (best practices de AgenteIA)

**6 subdimensões + pesos canônicos PRESERVADOS LITERALMENTE do Sentinel v1.0.3
(RS-PA-013):**

| Subdimensão | Nome | Peso |
|---|---|---|
| 2.7.1 | Prompt Engineering Quality | 0.20 |
| 2.7.2 | Output Validation Pipeline | 0.15 |
| 2.7.3 | Agent Memory Architecture | 0.15 |
| 2.7.4 | Meta-Harness Compliance | 0.20 |
| 2.7.5 | Agentic Risk Profile (OWASP Agentic 2026) | 0.15 |
| 2.7.6 | LLM Observability | 0.15 |

```
Dim 2.7 = Σ (subscore_i × peso_i)        # soma dos pesos = 1.00 (validador rejeita override)
```

- Cada subscore (0–10) é avaliado contra os critérios canônicos preservados do
  baseline v4.2.0 (ver `10d-score-dim27.md`).
- `SentinelScoreSchema._validate_pesos_canonicos` rejeita peso não-canônico —
  a fórmula é executável, não só prosa.
- **RS-PA-013:** `|delta Dim 2.7| ≤ 0.1` sobre input idêntico vs. monolítico
  v1.0.3 é gate BLOQUEANTE (aceito pelo operador em 2026-05-28 — gate R-03).
- Gate de projeto: `G06_sentinel_score_min_6_0` (Dim 2.7 ≥ 6.0 para passar).

## 3. `#11-Review` — Dimensões A–F + Score Global (0–100)

**Definições canônicas das dimensões (inline — não dependem de doc externo):**

| Dim | Nome | O que mede | Peso |
|---|---|---|---|
| A | Consistência Interna | Artefatos ↔ realidade: objetivo, escopo, log, decisões, ADRs, stack, fases (checklist A1–A7; sem `context.md` ⇒ A ≤ 5) | 0.20 |
| B | Harness Engineering | 5 Pilares (tool orchestration, guardrails, feedback loops, contexto, evolução) — checklists B1–B5 | 0.25 |
| C | SDD Compliance | Aderência às 4 fases do Spec-Driven Development (Specify → Plan → Tasks → Implement) | 0.20 |
| D | Pipeline Completeness | Fases da Pipeline A+ executadas com artefato válido (opcionais justificados não penalizam) | 0.15 |
| E | Dívida Técnica | TODOs, gambiarras, dependências desatualizadas, gaps de teste | 0.10 |
| F | Segurança | Postura de segurança observável no código + insumos do #06 | 0.10 |
| G | Recomendações (forward-looking) | — SEM peso; não pontua, só aciona | — |

```
Score Global (0–10) = (A × 0.20) + (B × 0.25) + (C × 0.20) + (D × 0.15) + (E × 0.10) + (F × 0.10)
Score Global (0–100) = Score Global (0–10) × 10
```

- Soma dos pesos = 1.00 (verificação obrigatória antes de publicar o score).
- **Arredondamento:** dimensões = inteiros (0–10); global = inteiro (0–100).
- **Bandas:** 🟢 Saudável 80–100 · 🟡 Atenção 50–79 · 🔴 Crítico 0–49
  (por dimensão: 🟢 8–10 · 🟡 5–7 · 🔴 0–4).
- **Ancoragem obrigatória:** todo score cita o critério da escala descritiva que
  o motivou — nunca número sem justificativa.

## 4. `#08-Staff` — Dois scores holísticos + veredicto

O `#08` NÃO usa média ponderada — são **duas avaliações holísticas independentes
(0–10)**, explicitamente "análise holística, NÃO média":

- **Score da Revisão:** severidade pré-correção, qualidade das correções,
  cobertura das análises, bloqueadores pendentes, consistência pós-correção.
- **Score do Pipeline:** qualidade dos insumos (#06/#05/impl-log), ADR
  compliance, delta vs. ciclo anterior (insumo ausente registrado com impacto).
- **Veredicto** ∈ {APROVADO, APROVADO COM RESSALVAS, REVISÃO NECESSÁRIA,
  REJEITAR} + motivo em 1 linha.
- `StaffReviewSchema.score_global` (0.0–10.0) carrega o consolidado; memória em
  `patterns.md` APENAS se Score Revisão ≥ 8.
- A recomendação STOP/GO do #08 é INSUMO consultivo — a decisão é do operador
  (semântica canônica: `[[ADR-060]]`).

## 5. `#12-Retrospective` — Score de processo: pesos por fase × tipo de projeto

**SSOT canonizada no ciclo `engine-v620` (v6.2.0, REL-06 — PROC-03/`[[ADR-077]]`).**
Canonização do EXISTENTE, não redesign: os valores abaixo são os pesos vigentes
da tabela GAP-IMPL-001 do `12-Retrospective-Agent` v5.3.0 (preservada em
`History/agents-v5.3.0/12-retrospective/`), que as retrospectives v6 (`apoio-c3`,
`memoria-v610`) já usavam como *fallback declarado*. A retrospective **referencia
esta tabela e nunca redefine peso**; alterar QUALQUER valor exige ADR novo.

Selecione a coluna pelo `tipo_projeto` do passaporte (enum `[[ADR-055]]`):
`CLI` → CLI/Script · `API` → API Backend · `SaaS` → SaaS Full-stack ·
`FerramentaInterna` e `AgenteIA` → Ferramenta Interna/Agente.

| Fase v5 (origem) | Fase v6 (`[[ADR-069]]`) | CLI/Script | API Backend | SaaS Full-stack | Ferramenta Interna/Agente |
|---|---|:---:|:---:|:---:|:---:|
| Brainstorm (01) | 1-spec | 10% | 10% | 10% | **15%** |
| Threat Model (02) | 2-threat | 10% | 15% | 20% | **5%** |
| Plano (03) | 3-plan | 18% | 18% | 13% | **22%** |
| Implementação (04) | 4-execute | 23% | 18% | 13% | **22%** |
| Testes (05) | 5-verify (test) | 13% | 13% | 13% | **8%** |
| Segurança (06) | 5-verify (security) | 8% | 8% | 13% | **8%** |
| Review Final (07) | 6-review | 8% | 8% | 8% | **8%** |
| Sentinel (10) | skill opcional na v6 | 10% | 10% | 10% | **12%** |
| **Total** | | **100%** | **100%** | **100%** | **100%** |

```
score_processo (0–10) = Σ (score_fase_i × peso_i) / 100
```

- **Fase omitida por decisão consciente** (ex.: Sentinel/skill não invocada, fase
  opcional pulada com justificativa): renormalização PROPORCIONAL — nunca invente
  peso: `peso_norm_i = (peso_i / Σ pesos_executados) × 100`, e o score usa os
  pesos renormalizados (precedente executado: `memoria-v610` renormalizou /0.90
  pela omissão do Sentinel).
- **Coerência RS** (v4.0.0, GAP-NEW-017): métrica adicional com peso de **5%**;
  quando reportada, os pesos das fases são renormalizados proporcionalmente para
  o total seguir 100%. `Coerência RS = |RS_implementados ∩ RS_previstos| / |RS_previstos|`.
- A fase 7 (retrospective) NÃO tem peso: ela é a avaliadora, não avaliada.
- O `#12` consome scores das fases SEM recalcular (mesma regra da §6).

## 6. Relação entre os scores (comparabilidade entre ciclos)

| Score | Produtor | Escala | Consumidor |
|---|---|---|---|
| Score Final de segurança | #06 | 0–10 (gate 6.0) | #08 (insumo), gate técnico |
| Dim 2.7 | #10 | 0–10 (gate 6.0; meta-baseline RS-PA-013) | #12 (consome, NÃO recalcula), CHANGELOG |
| Dimensões A–F + Global | #11 | 0–10 / 0–100 | #12, operador |
| Score Revisão / Pipeline | #08 | 0–10 ×2 + veredicto | operador (R-03), memória |
| Score de processo (pesos §5) | #12 | 0–10 (ponderado por fase × tipo) | operador, CHANGELOG, memória |

Regra de consumo: score é calculado UMA vez pelo produtor e CONSUMIDO a jusante
(precedente: retrospectives de Slides/Videos consomem Dim 2.7 sem recalcular).

---

*Doc canônico criado no ciclo `governanca-v550` (v5.5.0, REL-02.7). Fórmulas
extraídas verbatim dos prompts vivos em 2026-07-01 — zero mudança de semântica;
a novidade é a FONTE ÚNICA. Mudanças futuras: só por ADR.*
