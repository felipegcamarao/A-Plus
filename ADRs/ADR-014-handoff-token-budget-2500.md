# ADR-014 — Token budget canônico do handoff = 2500 tokens

**Status**: Aceito em 2026-05-15 (canonização v4.1.1-validate-handoff-coverage)
**Bloco de origem**: Pipeline A+ Pós-v4 / Block 03 (`plano-implementacao-pipeline-a-plus-pos-v4/03-validate-handoff-coverage-v4-1-1.md`)
**Manifesto-fonte**: `plano-implementacao-pipeline-a-plus-pos-v4/00-INDEX.md` §13 (ADR-014)
**Consumido por**: Block 05 (HandoffSchema canônico — V01 TOP-01) + Block 06 (auto_handoff helper).

---

## Contexto

Cenário pré-v4.1.x: cada agente da Pipeline A+ lia o passaporte do projeto (5-15 KB) + relatórios anteriores (10-50 KB cada) ao iniciar a sua fase. Em projetos LARGE com 7-10 agentes encadeados, o consumo médio por sessão ficava em **20.000-50.000 tokens** — boa parte redundante (mesmas seções relidas várias vezes por fases distintas).

O Sentinel Audit #4 §13.3 (2026-04-27) mediu que **selective field handoff** (apenas os campos efetivamente necessários para a fase seguinte) consegue reduzir a janela de contexto repassada para ~**2.500 tokens** sem perda de informação operacional, desde que os artefatos volumosos sejam mantidos referenciados por caminho (`artifact_paths`) e não inseridos textualmente.

Sem cap numérico explícito no `HandoffSchema` (Block 05), há risco de:

1. `context_summary` virar dump não-estruturado de toda a saída do agente anterior;
2. `decision_log` crescer ilimitadamente (LLMs tendem a "tudo é importante");
3. Surface area de prompt injection crescer proporcional ao volume copiado;
4. Métrica `token_per_handoff` no dashboard Sentinel não ter baseline confiável.

---

## Decisão

**Aplicar caps numéricos literais via Pydantic `Field(max_length=...)` no `HandoffSchema`** (Block 05), totalizando **2.500 tokens de orçamento canônico por handoff**:

| Campo                 | Cap                          | Tokens estimados | Justificativa                          |
|-----------------------|------------------------------|------------------|----------------------------------------|
| `context_summary`     | `max_length=2000` chars      | ~500 tokens      | Google Developers Blog: 200-500 tk recomendado |
| `decision_log`        | `max_length=20` entries      | ~1500 tokens     | 75 tk/entry (decision 500 chr + reasoning 1000 chr) |
| `artifact_paths`      | `max_length=10` paths        | ~100 tokens      | Caminhos absolutos médios 10 tokens   |
| `expected_artifacts`  | `len(list) ≤ 10`             | ~200 tokens      | Tipo+caminho por artefato esperado    |
| `metadata`            | run_id+handoff_id+previous+next+timestamps+invocation_mode | ~200 tokens | Campos fixos                          |
| **Total**             |                              | **~2500 tokens** | Redução 88-95% vs baseline            |

Sub-caps em `decision_log` entries (DecisionEntry — formalizado no Block 05):

- `decision`: `max_length=500` chars (~125 tokens)
- `reasoning`: `max_length=1000` chars (~250 tokens)
- `gate_humano`: bool (rastreabilidade ADR-015)
- `timestamp`: ISO-8601 string

---

## Alternativas consideradas

| ID | Alternativa | Vantagem | Rejeição |
|---|---|---|---|
| A1 | Budget 5000 tokens (mais folga) | Menos truncamento | Dobra surface area de injection + custo; Google Developers Blog recomenda 200-500 tokens para `context_summary` em multi-agent handoffs |
| A2 | Budget dinâmico por agente | Otimização caso-a-caso | Complexidade desnecessária para volume atual; manter uniforme facilita SafeLog + dashboard `token_per_handoff` |
| A3 | Sem cap (Pydantic só valida tipo) | Flexibilidade | Risco de `context_summary` explodir; viola disciplina §13.2 do Audit #4 |
| **A4** | **Caps numéricos literais Pydantic (2500 tk total)** | **Redução 88-95% + previsibilidade + baseline dashboard** | **✅ ACEITO** |

---

## Consequências

### Positivas

- **Redução 88-95% de tokens** vs baseline (20K-50K → ~2.5K por handoff).
- **Surface area injection reduzida proporcionalmente** (RS-017 mais defensável).
- **Dashboard Sentinel** ganha métrica `token_per_handoff` com baseline estável e teto literal.
- Pipeline pode escalar para 10+ agentes encadeados sem explodir custo total.

### Negativas

- Truncamento de `decision_log` obriga disciplina nos agentes (cap 20 entries) — agentes verbosos podem precisar refatorar saída para usar `artifact_paths` em vez de `decision_log`.
- `context_summary` 500 tokens pode ser apertado em projetos LARGE — operador deve preferir referência a artefatos via `artifact_paths` sobre inlining textual.
- Pydantic `extra=forbid` (R-09) bloqueia campos novos sem ADR — exige planning quando o budget se mostrar insuficiente.

---

## Referências cruzadas

- **ADR-011** (HandoffSchema canônico) — base estrutural a que ADR-014 acopla.
- **ADR-015** (12 gates humanos inegociáveis) — `decision_log.entries[i].gate_humano` reflete decisões ratificadas.
- **ADR-018** (template canônico vs alternativo) — agentes que produzem artefato canônico aplicam o cap.
- **Audit #4 §13.2** (origem dos caps numéricos literais).
- **Google Developers Blog — Designing context-aware multi-agent systems** (referência externa para faixa 200-500 tokens em `context_summary`).
- **OWASP Agentic Top 10 — ASI06 (Excessive Agency)** — caps reduzem agência implícita.
- **R-09** (rastreabilidade de cada delta) — caps tornam delta auditável.

---

## Critério de revisão

Reavaliar esta ADR quando:

1. **Audit #5** (≥ 30 dias após canonização) medir distribuição real de tamanhos via SafeLog e mostrar >5% das transições ficando exatamente no limite (indicando que o budget está apertado);
2. **Pipeline ultrapassar 15 agentes encadeados** — ao ponto que mesmo 2.500 tk × 15 = 37.500 tk começa a pesar em token spend total;
3. **Nova capability MCP** (v5.x) suportar streaming de contexto referenciado, viabilizando reduzir ainda mais o budget;
4. **Modelo Claude futuro** mudar pricing per-token a ponto de tornar irrelevante o orçamento atual.

---

## Evidências de canonização (Block 03 — 2026-05-15)

- **Manifesto-fonte**: `plano-implementacao-pipeline-a-plus-pos-v4/00-INDEX.md` §13 (ADR-014 linhas 186-218) com os 5 caps numéricos literais.
- **Bloco de aplicação real**: Block 05 (`05-handoff-schema-v4-2-0.md`) implementa Pydantic `Field(max_length=...)` em `HandoffSchema` e `DecisionEntry`.
- **Gate G6** do Block 03 marcou ADR-014 + ADR-015 como **canonizados em `ADRs/`** antes da implementação real do schema em Block 05 (separação preparação ↔ implementação).
