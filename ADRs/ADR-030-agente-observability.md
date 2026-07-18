# ADR-030 — `#07-Observability-Agent` canonizado (top-level OPCIONAL, F44-04)

**Status:** Aceito | **Data:** 2026-05-27 | **Pipeline:** A+ v4.4.0
**Canonizado em:** v4.4.0 (Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0)
**Refina / Relaciona:** [[ADR-018]] (`_validate_handoff` cobertura 100%); [[ADR-006]] (`SafeLogEntry` campos PROIBIDOS); [[ADR-014]] (HandoffSchema cap 2500 tokens — INALTERADO)
**Esboço original:** `History/drafts/ADR-028-draft.md` (2026-05-27) — renumerado em Bloco 13 (colisão ADR-025/026 v4.2.1)

---

## Contexto

A Pipeline A+ até v4.3.0 não tinha agente canônico dedicado a **instrumentação
de observabilidade do produto entregue** (não da Pipeline em si). Cobertura
ad-hoc espalhada:

- `#06-Security-Agent` cobre CVEs e RS-XXX mas NÃO toca em SLI/SLO/traces.
- `#08-Staff-Agent` recomenda observabilidade "de raspão" no parecer sênior —
  sem checklist canônico, sem skeleton, sem dashboard.
- Hook `PostToolUse` (Bloco 02, [[ADR-026]]) coleta telemetria **da Pipeline**,
  não do produto-alvo.

Gap canônico **G-AGT-01** identificado em Sentinel Audit #5/6/7: produtos
entregues por projetos da era v4.2.0 saem sem nenhum dashboard pronto-para-customizar,
runbook canônico ou inventário de instrumentação. Quando o operador decide
instrumentar, parte do zero — perdendo 1-3 PD em pesquisa boilerplate por
projeto.

Cláusula F44-04 do escopo `escopo-pipeline-a-plus-evolucao-v43-v45.md` mandata
criação do agente como **prescritivo + checklist + scan** (NÃO invoca LLM
externo) com geração de 3 artefatos esqueleto OSS (`otel_config.yaml`,
`prometheus.yml`, `grafana-dashboard.json`).

---

## Decisão

Criar `agents/07-observability/07-Observability-Agent.md` como **agente top-level OPCIONAL**
posicionado canônicamente **após `#06-Security` e antes de `#08-Staff`**.
Características invariantes:

1. **NÃO invoca LLM externo** — agente é prescritivo + checklist (10 itens
   canônicos: Traces, Métricas, Logs, Health endpoints, SLI, SLO, Dashboards,
   Alerts, Runbooks, Post-mortems) + scan de instrumentação existente via `Grep`.
2. **Produz `ObservabilityReportSchema`** (Pydantic v2, `extra="forbid"` LITERAL
   — R-08) com 7 campos canônicos: `project_slug`, `instrumentation_inventory`,
   `otel_config`, `prometheus_skeleton`, `grafana_dashboard`, `recommendations`,
   `generated_at`.
3. **Gera 3 artefatos esqueleto OSS** via helper canônico `_observability_skeleton.py`
   (stdlib + PyYAML — R-02 custo zero) — sem dependências adicionadas; helper
   é puramente template-based.
4. **OPCIONAL no fluxo Greenfield** — skip justificado no `context.md`
   (cláusula §13.11 OPT-IN POR ROTEAMENTO) preserva backward-compat (R-12).
   Não bloqueia avanço para `#08-Staff`.
5. **Defesa-em-profundidade RS-PA-008 CRÍTICO** em 5 camadas: (1) `extra="forbid"`
   LITERAL no schema; (2) validator `_no_secret_leak` em `recommendations`;
   (3) validator `_no_leak_in_inventory` em chaves de inventário; (4) SafeLog
   campos PROIBIDOS INALTERADOS (R-06 / §13.7 — sentinel da defesa); (5) eval
   suite adversarial com ≥10 patterns leak rejeitados.
6. **`_validate_handoff.validate_artifact` pre-write** ([[ADR-018]] cobertura
   100%) antes de gravar `observability-report.md` ou emitir `HandoffSchema`
   para `#08-Staff`.
7. **Entry `"07-observability"`** em `auto_handoff._CANONICAL_AGENT_PREFIXES`
   (RS-PA-015) — permite que SafeLog aceite o nome canônico do agente.

---

## Alternativas

### Estender `#08-Staff-Agent` com observabilidade

- Reuso máximo do agente existente.
- **Rejeitado** porque dilui foco do Staff Reviewer (revisão sênior generalista);
  quebra single-responsibility; aumenta cap orçamentário do Staff handoff
  acima de 2500 tokens.

### Integrar Honeycomb / Datadog / New Relic como SaaS canônicos

- Tooling pronto e maduro.
- **Rejeitado** porque quebra **R-02 custo zero** (planos pagos); fora-do-escopo
  `§5.5` e `§14`; cria vendor lock-in que opera fora do controle do projeto-alvo.

### Hook `PostToolUse` no harness Claude Code com escopo expandido

- Reaproveitamento do hook do Bloco 02.
- **Rejeitado** porque é escopo errado: hooks instrumentam a **Pipeline**, não
  o **produto entregue**; [[ADR-026]] mantém esse escopo deliberadamente fechado.

### Sub-tarefa interna do `#06-Security-Agent`

- Posicionamento adjacente.
- **Rejeitado** porque dilui foco de auditoria de segurança; risco de confundir
  `bandit`-level findings com SLO breaches; aumenta payload do
  `SecurityAuditReportSchema` desnecessariamente.

---

## Invariantes

- **INV-030-01** — `#07-Observability` NÃO invoca LLM externo (F44-04).
  Verificável: `grep -c 'import anthropic\|import openai\|requests.post' "engine/helpers/_observability_skeleton.py"` → **0**.
- **INV-030-02** — `#07-Observability` NÃO integra APIs externas pagas
  (§5.5 / §14). Code review manual — nenhuma string `honeycomb.io`, `datadoghq.com`,
  `newrelic.com` no helper ou agente `.md`.
- **INV-030-03** — `#07-Observability` é OPCIONAL no fluxo (cláusula §13.11
  + R-OBS-02). Verificável: `grep -c 'OPCIONAL' agents/07-observability/07-Observability-Agent.md` → **≥1**
  + `MANUAL §4` documenta skip justificado.
- **INV-030-04** — SafeLog campos PROIBIDOS INALTERADOS (R-06 / §13.7).
  Verificável: `git diff "engine/helpers/safelog.py" "engine/schemas/safelog_schema.py"`
  (entre v4.3.0 e v4.4.0-alpha.4) → 0 linhas tocadas.
- **INV-030-05** — `_CANONICAL_AGENT_PREFIXES` em `auto_handoff.py` inclui
  `"07-observability"` (RS-PA-015). Verificável:
  `grep -c "07-observability" "engine/helpers/auto_handoff.py"` → **≥1**.

---

## Consequências positivas

- **Gap G-AGT-01 fechado** — produtos entregues por projetos v4.4.0+ ganham
  canônico pronto-para-customizar (3 artefatos OSS + 10 itens checklist +
  `ObservabilityReportSchema` validado).
- **Time-to-instrument reduzido** — operador parte de skeleton OSS canônico
  (OpenTelemetry / Prometheus / Grafana) em vez de boilerplate-zero; economia
  empírica 1-3 PD por projeto produto-com-deploy.
- **Defesa-em-profundidade RS-PA-008** reforçada — 5 camadas distintas
  garantem que `prompt_content`/`api_key`/`secret`/`*_token` JAMAIS são
  logados, recomendados ou inventariados.
- **Backward-compat absoluta** (R-12) — projetos Greenfield que skiparem `#07`
  justificadamente no `context.md` seguem fluxo idêntico ao v4.3.0; nenhuma
  quebra retroativa.
- **Cobertura canônica observability** rastreável via 10 itens checklist
  (vs. ad-hoc anterior) — Sentinel Audit pode quantificar gaps por projeto.

---

## Consequências negativas

- **Risco de skip sistemático** (`#07` morre por desuso): MITIGADO — critério
  de revisão (6 meses ou 3 projetos invocarem `#07`; se ≥2/3 skiparem,
  reposicionar como sub-fase de `#08-Staff`).
- **Skeleton incompatível com stack-alvo específica** (R-07 herdado escopo §9):
  MITIGADO — agente documenta explicitamente "skeleton sugere customização,
  NÃO promete deploy automático"; `recommendations` no schema enumera gaps
  a customizar por stack detectada (.NET → `OpenTelemetry.Instrumentation.AspNetCore`;
  Go → `otelhttp`; Java Spring → OpenTelemetry agent attach).
- **Entropy adicional na pipeline** (mais um agente → mais surface area para
  Sentinel auditar): MITIGADO — agente é OPCIONAL, helper é stdlib+PyYAML
  (zero deps novas), eval suite com cobertura ≥90% dá baseline numérico para
  Sentinel Audit #9.

---

## Custo PD

- **Plano original:** 14-20 horas reais estimadas no sub-plano
  `06-agente-observability.md`.
- **Real entregue (Bloco 06):** ~3-4h reais — auditoria binária preservou
  ~80% via resíduos do paralelo abortado + complementação 2 testes separados +
  ADR-030 draft.
- **Breakdown:** schema (~2-3h) + agente `.md` (~3-4h) + helper (~3-4h) +
  3 suítes de teste (~3.5-5h) + extensão auto_handoff (~0.25h) + ADR draft (~1h).
- **Canonização final ADR-030** (este Bloco 13): +1h Opus.

---

## Rollback

Se Sentinel Audit #9 retornar Score Dim 2.7.4 < 9.20 OU GR-44-07 falhar em
produção:

1. **Deletar agente top-level:** `rm agents/07-observability/07-Observability-Agent.md`. Não
   há agente downstream que importe `#07-Observability` como pré-requisito
   hard (apenas referência opcional no `MANUAL §5.11`).
2. **Reverter extensão** em `engine/helpers/auto_handoff.py`: remover
   linha `"07-observability"` do tuple `_CANONICAL_AGENT_PREFIXES`. Diff
   cirúrgico (~5 linhas). Re-rodar `pytest tests/agents/test_handoff_e2e.py`
   para confirmar zero regressão.
3. **Deletar artefatos auxiliares:** `_observability_skeleton.py`,
   `observability_report_schema.py`, e 3 suítes de teste correspondentes.
   Re-rodar `pytest` completo para confirmar baseline pré-Bloco 06 (298 passed)
   restaurada.

Tempo total rollback: ≤ 30 minutos (cirúrgico, sem refactor downstream).

---

## Critério de revisão

**Janela:** 6 meses após release v4.4.0 OU após 3 projetos invocarem
`#07-Observability` — o que ocorrer primeiro.

Métricas de avaliação:

| Métrica | Threshold ✅ | Threshold ❌ (reposicionar) |
|---|---|---|
| Taxa de invocação `#07` em projetos com deploy de produção | ≥ 2/3 | < 2/3 |
| Sentinel Audit #9 Score Dim 2.7.4 | ≥ 9.20 | < 8.50 |
| Smoke GR-44-07 verde em ≥1 projeto real | sim | não (após 3 tentativas) |
| Time-to-instrument por projeto invocador | ≤ 50% baseline pré-`#07` | ≥ 90% baseline |

**Decisão de reposicionamento (se thresholds ❌):**

- Deletar `agents/07-observability/07-Observability-Agent.md` top-level.
- Migrar 10 itens canônicos como **Fase 7.5 do `#08-Staff-Agent`** (sub-fase
  opcional).
- Atualizar `MANUAL §4` removendo `#07` da sequência.
- Marcar ADR-030 como `SUPERSEDED BY ADR-NNN` (a definir).
- Helper `_observability_skeleton.py` é mantido (utilidade prática) mas
  migrado para `engine/helpers/staff/` (escopo Staff).

**Decisão de promoção definitiva (se thresholds ✅):**

- `#07-Observability` removido da lista de agentes OPCIONAIS — passa a default
  OBRIGATÓRIO em projetos com flag `produto-com-deploy=true` no `context.md`.
- Cláusula §13.11 OPT-IN POR ROTEAMENTO mantém-se válida para projetos
  Greenfield local-only.

---

*ADR canonizado por: `04-Executor-Agent` em Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação textual operador: 2026-05-27 (cohort 5 ADRs via AskUserQuestion — Caminho B → A).*
