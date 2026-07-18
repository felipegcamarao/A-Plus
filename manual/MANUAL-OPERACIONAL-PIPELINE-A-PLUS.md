# MANUAL OPERACIONAL — Pipeline A+ v5.4.0

> ⚠️ **SUPERADO (2026-07-12).** Este manual descreve a superfície **v5** (13 agentes em `agents/`),
> que foi **arquivada** em `History/agents-v5.3.0/` no redesign v6.0.0. Vários comandos aqui
> não existem mais como descritos (ex.: `python -m helpers._integrity --verify` — a CLI real usa
> subcomando `verify` com `--integrity-md`/`--project-root`) e os números de suíte estão 2 majors
> defasados. **Use o manual atual:** [MANUAL-DE-USO-A-PLUS-v6.2.0.md](./MANUAL-DE-USO-A-PLUS-v6.2.0.md).
> Mantido apenas como referência histórica da operação v5.

## Catálogo Completo de Funcionalidades + Guia Pragmático de Uso Eficiente

> **Audiência:** operadores que vão **invocar** a Pipeline A+ para entregar projetos novos ou evoluir projetos existentes em **modo Excelência**.
> **Workspace de origem:** `<raiz>/A+ AGENTS/` — **self-contained** (raiz autocontida via marker único; `[[ADR-043]]`). Independe da pasta-pai.
> **Versão coberta:** v5.3.0 (Higiene, Distribuição & Workspace Self-Contained — 2026-06-02).
> **Harness primário:** Claude Code CLI/IDE (`[[ADR-021]]`). Fallbacks: Copilot Agent Mode, Claude Desktop+MCP, Anthropic Agent SDK.
> **Data deste manual:** 2026-06-02.
> **Convenção:** wikilinks de ADR aparecem em inline-code (`[[ADR-NNN]]`) — o gate `_validate_wikilinks` ignora backticks, então não bitem o `--scope=new` (lição crônica wikilink-em-prosa).

---

## 0. SUMÁRIO

1. [Visão de 90 segundos](#1-visão-de-90-segundos)
2. [Topologia do workspace self-contained](#2-topologia-do-workspace-self-contained)
3. [Pré-requisitos operacionais (checklist 1 vez)](#3-pré-requisitos-operacionais)
4. [Sequência canônica dos 13 agentes (00-12)](#4-sequência-canônica-dos-13-agentes)
5. [Catálogo agente-a-agente](#5-catálogo-agente-a-agente)
6. [Helpers Python compartilhados](#6-helpers-python-compartilhados)
7. [Schemas Pydantic v2](#7-schemas-pydantic-v2)
8. [Memória da Pipeline](#8-memória-da-pipeline)
9. [ADRs canônicos](#9-adrs-canônicos)
10. [Protocolo de Finalização + auto-handoff encoding-safe](#10-protocolo-de-finalização)
11. [Roteamento de outputs por fase + workspace self-contained](#11-roteamento-de-outputs-por-fase)
12. [Gates de governança: G-a (canonização ADR) + G-b (wikilink)](#12-gates-de-governança)
13. [Lente Obsidian](#13-lente-obsidian)
14. [Modos operacionais + playbooks pragmáticos](#14-modos-operacionais)
15. [Anti-padrões a evitar](#15-anti-padrões-a-evitar)
16. [Troubleshooting + degradação graciosa](#16-troubleshooting)
17. [Glossário canônico](#17-glossário-canônico)

---

## 1. VISÃO DE 90 SEGUNDOS

A **Pipeline A+** é um *meta-framework de engenharia* que decompõe a entrega de software em **13 agentes especializados** (00..12) — cada um com responsabilidade única, contrato Pydantic v2 validável (`extra='forbid'`), gate humano explícito e handoff JSON tipado. Substitui prompts ad-hoc por uma esteira determinística onde:

- **#00 → #12** é o ciclo principal (Brief → Brainstorm → ThreatModel → Plan → Executor → Test → SecurityAudit → Observability → StaffReview → Docs → Sentinel-MetaAudit → Review → Retrospective).
- **#10 Sentinel** é o **meta-auditor arquitetural** que mede a qualidade da própria Pipeline (Dimensão 2.7 — AI Agent Architecture Quality).
- **#11 Review** é a revisão holística complementar (dimensões próprias A–F/G).
- **Handoff inter-agente** é mediado pelo helper canônico `engine/helpers/auto_handoff.py` — com entrega **encoding-safe** (`deliver_prompt`) que nunca crasha em console Windows cp1252 (v5.3.0).
- **Roteamento por fase** (v5.2.0+): todo artefato-de-fase vai para `History-<slug>/NN-Nome-<slug>/` (`phase_dir`); o SafeLog é CROSS-PROJETO em `engine/`.
- **Workspace self-contained** (v5.3.0): a raiz `A+ AGENTS/` resolve paths via marker único, sem hardcode e sem depender da pasta-pai.
- **Memória multi-categoria** (`patterns.md`, `antipatterns.md`, `tech-decisions.md`, `workflows.md`, `projetos.md`) cruzada read-time/write-time pelos helpers, com 5 filtros adaptativos + 12 patterns anti-injection (INJ-01..INJ-12).
- **Validação executável pre-write** via `_validate_handoff.validate_artifact` substitui *"valide antes de gravar"* (LLM) por código determinístico (16/16 agentes — `[[ADR-018]]`).
- **Governança por fitness-function** (v5.2.1+): o gate `G-a` (`test_adr_canonization.py`) impede ADRs citados-como-implementados mas ausentes do disco; o gate `G-b` (`_validate_wikilinks --scope=new`) mantém wikilinks de artefatos novos resolvíveis.

### Quando usar a Pipeline completa
- Projeto novo (Greenfield), MVP em ≥ 3 sprints.
- Reescrita arquitetural de produto existente (Retro).
- Adição de feature crítica com superfície de ataque relevante (Modo Delta).

### Quando NÃO usar a Pipeline completa (skip parcial)
- One-shot operations (commit, rename, hotfix < 50 LoC) → vá direto ao código.
- Spike exploratório (proof-of-concept descartável) → invoque apenas `#01-Brainstorm`.
- Projeto fora de Excelência (time-to-market < 1 semana) → use SOMENTE `#00-Brief` + `#03-Plan` + `#06-Security`, com justificativa explícita no `context-[slug].md`.

---

## 2. TOPOLOGIA DO WORKSPACE SELF-CONTAINED

> v5.3.0: `A+ AGENTS/` é a **raiz autocontida**. Os husks `Pipeline/` e `Agents Memory/` (v4.x) NÃO existem mais — o layout consolidou em `engine/` + `agents/` na reestruturação v5.0.0 (`[[ADR-034]]`).

```
A+ AGENTS/                                   # raiz self-contained — .workspace-marker.json ÚNICO ([[ADR-037]]/[[ADR-043]])
├── .env                                     # [[ADR-022]] — TAVILY_API_KEY (obrigatório), ANTHROPIC_API_KEY (opcional)
├── .env.example                             # nomes das chaves, sem valores (R-06)
├── README.md                                # entrada — sequência canônica + harness target
├── CHANGELOG.md                             # Keep-a-Changelog (v3.0.0 → v5.3.0)
├── manual/MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md  # ESTE arquivo
├── docs/architecture.mmd                    # diagramas Mermaid canônicos
│
├── agents/                                  # 13 agentes top-level (pasta-por-agente NN-<nome>/)
│   ├── 00-brief/00-Brief-Agent.md
│   ├── 01-brainstorm/01-Brainstorm-Agent.md + 01a..01e
│   ├── 02-threat/  03-plan/  04-executor/  05-test/  06-security/
│   ├── 07-observability/  08-staff/  09-docs/
│   ├── 10-sentinel/  11-review/  12-retrospective/   # 12-retrospective é TERMINAL
│   └── CONTRIBUTING.md
│
├── engine/                                  # coração técnico (SafeLog vive aqui — CROSS-PROJETO)
│   ├── safelog.jsonl                        # [[ADR-041]] — observabilidade append-only, cross-projeto
│   ├── helpers/                             # módulos Python
│   │   ├── auto_handoff.py                  # 🔑 emit/emit_terminal/render_copilable_template/deliver_prompt
│   │   ├── memory_reader.py / memory_writer.py
│   │   ├── web_search.py / safelog.py / _validate_handoff.py
│   │   ├── _paths.py                        # 🔑 workspace discovery self-contained (_aplus_root, WORKSPACE_SUBDIR)
│   │   ├── _validate_wikilinks.py           # gate G-b (--scope=new)
│   │   ├── _zero_poluicao.py                # gate de órfãos/leaks (find_phase_artifact_orphans + find_leaked_safelogs)
│   │   ├── _context_loader.py / _audit.py / _integrity.py / _quota.py / _domains.py
│   │   ├── _sanitize.py / _yaml_codec.py / _search_engines.py / _smoke_subplanos.py
│   │   └── pytest.ini / requirements.txt / requirements-dev.txt
│   ├── schemas/                             # 16 schemas Pydantic v2 + 3 contratos (extra='forbid' literal)
│   └── audit/ + sentinel-memory/
│
├── memory/                                  # 4 categorias canônicas (CROSS-PROJETO) + backlog
│   ├── patterns.md / antipatterns.md / tech-decisions.md / workflows.md / projetos.md
│   └── agent-improvement-backlog.md
│
├── tests/                                   # suites unitárias + tests/agents/ (eval por agente)
│   ├── test_adr_canonization.py             # gate G-a
│   └── helpers/test_paths.py / test_zero_poluicao.py / test_auto_handoff_cp1252.py
│
├── ADRs/                                    # ADRs Nygard físicos (ADR-014..045)
├── Templates/                               # 5 templates Templater (Obsidian)
├── History/                                 # arquivo histórico (releases, contexts, sentinel-reports)
└── History-<slug>/                          # artefatos roteados por fase do ciclo ([[ADR-040]])
    └── NN-Nome-<slug>/                       # 1 subpasta por fase (impl-log, reports, handoff JSON)
```

---

## 3. PRÉ-REQUISITOS OPERACIONAIS

Faça este checklist UMA vez por workstation antes de invocar o primeiro agente.

### 3.1 Harness
- [ ] **Claude Code CLI ou IDE instalado** (primário oficial — `[[ADR-021]]`). Copilot Agent Mode é fallback documentado (perde paralelismo do `#03-Plan`; handoff copilável agora é encoding-safe).
- [ ] Capabilities ativas: `Read`, `Edit`, `Write`, `Glob`, `Bash`, `Grep`, **`Task`/`Agent` (spawn nativo)**.
- [ ] (Opcional) `settings.json` hooks pós-execução para automatizar `auto_handoff.emit`.

### 3.2 Python + dependências
- [ ] Python **3.12+** no PATH (`.venv` 3.12.10 validado).
- [ ] `pip install -r "<raiz>/A+ AGENTS/requirements.txt"` (SSOT de instalação top-level a partir da v5.3.0 — deps fixadas; o `engine/helpers/requirements.txt` permanece como espelho histórico).
- [ ] (Dev) `pip install -r "<raiz>/A+ AGENTS/requirements-dev.txt"` (pytest, pytest-asyncio, pytest-cov, anthropic eval).

### 3.3 `.env` canônico (`[[ADR-022]]`)
- [ ] Arquivo em `<raiz de A+ AGENTS>/.env` (resolvido via `_aplus_root()`, sem hardcode).
- [ ] `TAVILY_<REDACTED-CONFIG_KEY_GENERIC> — **OBRIGATÓRIO** (1000 queries/mês free; usado por `#10-Sentinel` e `#01c-pesquisa`).
- [ ] `ANTHROPIC_<REDACTED-CONFIG_KEY_GENERIC> — **OPCIONAL**; sem ela, eval suites rodam em `claude-code-local` ($0).
- [ ] R-06: nenhum agente loga conteúdo do `.env`.

### 3.4 Verificação de integridade + baseline R-01
```bash
# A partir de A+ AGENTS/engine — suíte completa (gate de regressão zero R-01)
python -m pytest -c pytest.ini ../tests -q
# Esperado v5.4.0: 1146 passed, 31 skipped, 1 deselected (perf) — cov >= 89%
# CI local (v5.4.0): powershell -ExecutionPolicy Bypass -File tools/ci-local.ps1

# Gate de canonização de ADR (G-a) + zero-poluição
python -m pytest ../tests/test_adr_canonization.py ../tests/helpers/test_zero_poluicao.py -q

# Gate de wikilinks (G-b) — artefatos NOVOS
python -m helpers._validate_wikilinks --scope=new       # esperado EXIT 0

# SHA-256 dos helpers críticos
python -m helpers._integrity --verify
```

### 3.5 Workspace marker (self-contained — `[[ADR-037]]`/`[[ADR-043]]`)
- [ ] `.workspace-marker.json` **único** na raiz de `A+ AGENTS` → `find_workspace_root()` resolve paths.
- [ ] Não devem existir markers ambíguos em pastas ancestrais (pai/inerte) — a v5.3.0 removeu os duplicados; markers em repos-irmãos (FORA de `A+ AGENTS`) são irrelevantes (não-ancestrais de `engine/`).

---

## 4. SEQUÊNCIA CANÔNICA DOS 13 AGENTES (#07/#09/#11 OPCIONAIS)

> **SSOT da tabela de sequência: [README.md — "Sequencia canonica dos 13 agentes (00-12)"](../README.md).**
> A tabela era duplicada aqui palavra-por-palavra e driftava (antipadrão F9 / achado GV-07);
> desde a v5.4.0 (REL-01.5) este manual REFERENCIA a tabela canônica em vez de copiá-la
> (preparação para a SSOT única do REL-02.8).
> O `#12-Retrospective` é o ÚNICO a usar `emit_terminal()` (`[[ADR-018]]`).

**Fluxo (#06 → opcionais → #12 TERMINAL):**
```
#06-Security → [#07-Observability] → #08-Staff → [#09-Docs] → #10-Sentinel → [#11-Review] → #12-Retrospective
```

---

## 5. CATÁLOGO AGENTE-A-AGENTE

> Cada bloco: **Propósito · Inputs · Outputs · Gates · Particularidades · Como invocar.** Todo artefato-de-fase é roteado para `phase_dir(slug, "NN-nome")` (`[[ADR-040]]`); o SafeLog vai para `engine/` (`[[ADR-041]]`).

### 5.1 #00 — Brief (`agents/00-brief/00-Brief-Agent.md`)
- **Propósito:** criar o `context-[slug].md` — passaporte estruturado (YAML frontmatter) que todos os agentes leem/atualizam. Estabelece restrições imutáveis (budget, timeline, compliance, stack).
- **Outputs:** `context-[slug].md` — schema `ContextSchema`.
- **Modos:** Greenfield (10 perguntas em 1 mensagem), Retro (inferência), Collision (preenche apenas vazios), Fast-Track (`[[ADR-025]]` — pula `#01`, gera escopo sintético).
- **Gates:** Modo Agente obrigatório; R-06 (não logar `.env`); lista negra de leitura (`.env*`, `*.pem`, `*.key`, `credentials.json`, `secrets.*`).
- **Como invocar:** *"Use `00-Brief-Agent` para criar o passaporte do projeto em `<caminho>`"*.

### 5.2 #01 — Brainstorm (`agents/01-brainstorm/01-Brainstorm-Agent.md`) + 01a..01e
- **Propósito:** decompor a ideia bruta em escopo profundo, validado e dimensionado por versão.
- **Arquitetura (`[[ADR-009]]`):** orquestrador 179 linhas roteia 5 sub-agentes < 5KB (01a captura → 01b deep dive → 01c pesquisa → 01d refinamento → 01e entregável).
- **Regras Invioláveis (R-INV):** #1 perguntas exaustivas; #2 sem teto de perguntas (só 10/mensagem); #3 escopo detalhado por versão (Template H) — `EscopoSchema` bloqueia se faltar.
- **Handoff intra-agente:** via `brainstorm-state-[slug].json` (`BrainstormStateSchema`) — único caso na Pipeline que NÃO usa `auto_handoff.emit()`. 01e então chama `emit()` para #02.
- **Modo Delta:** pula 01a; entregável é **adendo** ao escopo existente.

### 5.3 #02 — Threat Model (`agents/02-threat/02-Threat-Agent.md`)
- **Propósito:** *shift-left security* — modelar ameaças ANTES da arquitetura.
- **Outputs:** `threat-model-report.md`; atualiza `context.md` com `requisitos_seguranca[]` (RS-XXX com id/descrição/prioridade/controle/criterio_verificacao). Schema `ThreatModelSchema`.
- **Modos:** Simplificado (STRIDE light) / Completo (STRIDE full + OWASP Top-10 + DREAD; decompõe em 02a-stride/02b-owasp/02c-dread/02d-rs-consolidation — `[[ADR-028]]`).
- **Gate (R-02):** NUNCA escrever RS sem critério de verificação.

### 5.4 #03 — Plan (`agents/03-plan/03-Plan-Agent.md`)
- **Propósito:** transformar escopo + RS-XXX em **suíte multi-documento**: `plano-implementacao-[slug]/00-INDEX.md` + N×`NN-[bloco].md`.
- **Outputs:** `00-INDEX.md` (`PlanoIndexSchema`) + sub-planos (`SubPlanoSchema`, frontmatter YAML obrigatório — `[[ADR-020]]`).
- **Modos:** SUÍTE PARALELO default (spawn nativo Task); COPILABLE (fallback); decomposição condicional `total_milestone_blocks > 6` (`[[ADR-029]]`).
- **Gates:** Bloco N+1 não inicia até Bloco N `✅ Concluído` (`_context_loader.is_block_complete()`); cap MilestoneBlock = 16 (`[[ADR-023]]`); cada sub-plano declara `expected_artifacts`.

### 5.5 #04 — Executor (`agents/04-executor/04-Executor-Agent.md`)
- **Propósito:** executar a suíte do Plan **bloco a bloco**, mantendo o `implementation-log-[slug].md` como **fonte de verdade única** (não a sessão do chat).
- **Outputs:** `implementation-log-[slug].md` (ÚNICO por projeto — `ImplementationLogSchema`); atualiza `context.md` + condicionalmente `memory/` (eventos concretos).
- **Gates:** **GATE G10** (log atualizado por passo, NÃO-BATCH) — cada passo concluído gera UMA `StepLogEntry` própria ANTES de gerar código do passo seguinte (gap-fix F9). Checklist Pré-Avanço (Código/Segurança/Estrutura/Funcionalidade); desvio com impacto 2+ passos = PAUSA.
- **Particularidades:** modo HÍBRIDO POLISH-DRIVEN; roteamento `phase_dir(slug, "04-executor")` (`[[ADR-040]]`); SafeLog em `engine/` (`[[ADR-041]]`).

### 5.6 #05 — Test (`agents/05-test/05-Test-Agent.md`)
- **Propósito:** cobertura determinística com factories LLM mock + fixtures realistas (AAA obrigatório).
- **Outputs:** `conftest.py` (factories canônicas), `pytest.ini`, `tests/test_[modulo].py`, `test-report-[slug].md` (`TestReportSchema`).
- **Gate:** não bloqueia avanço (documenta lacunas com ⚠️). NUNCA `MagicMock()` inline — sempre factory do `conftest.py`. Mock na fronteira (boundary mocking).

### 5.7 #06 — Security (`agents/06-security/06-Security-Agent.md`)
- **Propósito:** auditoria evidência-primeiro — verifica RS-XXX no código real + varredura manual (6 categorias) + scanners (`bandit`, `pip-audit`).
- **Outputs:** `security-report-[slug].md` (`SecurityReportSchema`).
- **Gate inegociável:** **Score < 6.0 BLOQUEIA AVANÇO** (`block_next_phase=True`). Modo Agente obrigatório (roda os scanners). Evidence-first: todo RS confirmado cita arquivo:linha.
- **Fórmula:** `score = 0.60×RS_score + 0.40×Varredura_score`.

### 5.8 #07 — Observability (`agents/07-observability/07-Observability-Agent.md`) — OPCIONAL
- **Propósito:** telemetria do PRODUTO (esqueletos OTel/Prometheus/Grafana) + checklist de observabilidade. `[[ADR-030]]`
- **Outputs:** `observability-report-[slug].md` (`ObservabilityReportSchema`). Custo zero (R-02); opt-in por roteamento.

### 5.9 #08 — Staff (`agents/08-staff/08-Staff-Agent.md`)
- **Propósito:** parecer consultivo sênior generalista (qualidade, padrões, performance, arquitetura, UX).
- **Outputs:** `relatorio-staff-[slug].md` (`StaffReviewSchema`) roteado em `phase_dir(slug, "08-staff")` — **não** mais HARDCODED-REPO (`[[ADR-042]]`).
- **Gate:** não bloqueia (consultivo). Confia em #06 (não re-audita) e #05 (não re-roda). Veredito `APPROVED | APPROVED_WITH_FAST_FOLLOW | BLOCKED`. `next_agent='09-docs'`.

### 5.10 #09 — Docs (`agents/09-docs/09-Docs-Agent.md`) — OPCIONAL
- **Propósito:** documentação polida do **PRODUTO ENTREGUE** — README + CHANGELOG (Keep-a-Changelog) + release-notes + ≥1 diagrama Mermaid em `docs/architecture.mmd`. `[[ADR-031]]`
- **Outputs:** docs de produto (em STAGING dentro de `09-Docs-[slug]/` até a release fechar) + `docs-report.md` (`DocsReportSchema`, pre-emit).
- **Cláusulas invioláveis:**
  - **RS-PA-010 — READ-ONLY ESTRITO sobre `ADRs/`.** Wikilinks `[[ADR-XXX]]` só como referência textual (em inline-code). Tentativa de Write/Edit em path com segmento `ADRs` é abortada.
  - **SSOT INVERTIDA:** LÊ `implementation-log.md`, NUNCA escreve. Drift resolve sempre em favor do impl-log.
- **Promoção staging → repo-core:** só pós-ratificação do `#10-Sentinel` (release fechada).

### 5.11 #10 — Sentinel (`agents/10-sentinel/10-Sentinel-Agent.md`) ⭐
- **Propósito:** **meta-auditor arquitetural** — Dimensão 2.7 (AI Agent Architecture Quality). Roda após #08-Staff/#09-Docs e antes de #12.
- **Outputs:** `sentinel-report-[slug]-YYYY-MM-DD.md` (`SentinelReportSchema`) + atualiza `engine/helpers/sentinel-memory/`.
- **Dimensão 2.7 — 6 subdimensões:** 2.7.1 Prompt Engineering (0.20) · 2.7.2 Output Validation (0.15) · 2.7.3 Memory Architecture (0.15) · 2.7.4 Meta-Harness (0.20) · 2.7.5 Agentic Risk (0.15) · 2.7.6 LLM Observability (0.15). Score total = Σ(subscore × peso).
- **Particularidade:** NUNCA recalcula dimensões A–F do `#11-Review` (complementar, não substituto). Busca web 3-12 queries (Tavily verificado + DDG fallback).

### 5.12 #11 — Review (`agents/11-review/11-Review-Agent.md`) — OPCIONAL
- **Propósito:** revisão holística independente (dimensões próprias). Complementar ao Sentinel (Sentinel = Dim 2.7; Review = visão 360°).
- **Outputs:** `review-report-[slug]-YYYY-MM-DD.md` (`ReviewReportSchema`). Dimensões A (Consistência) · B (Harness Engineering) · C (SDD Compliance) · D (Pipeline Completeness) · E (Dívida — invertido) · F (Segurança) · G (Oportunidades, não pontuada).
- **Regra:** NÃO recalcula Dim 2.7 (exclusiva do #10). Não escreve em `memory/` (é do #12).

### 5.13 #12 — Retrospective (`agents/12-retrospective/12-Retrospective-Agent.md`) — TERMINAL
- **Propósito:** consolidar lições do ciclo, propor entradas de memória, gerar `retrospective-[slug].md`.
- **Outputs:** `retrospective-[slug].md` (`RetrospectiveSchema`) + entradas de memória via `memory_writer.write_entry` (PRs que humano revisa).
- **Gates:** ÚNICO a usar `emit_terminal()` (`[[ADR-018]]`); **SSOT de escritas** em `patterns.md`/`antipatterns.md`/`tech-decisions.md` (agentes intermediários propõem; humano aprova; #12 grava). Lê `safelog.jsonl` (`aggregate_run`) antes do scoring.

---

## 6. HELPERS PYTHON COMPARTILHADOS

> Localização: `<raiz>/A+ AGENTS/engine/helpers/`. Importáveis com CWD em `engine/` ou via `_paths.find_workspace_root()`. **NUNCA hardcode paths absolutos** (RS-013/014/015 + RS-RT-001/002).

### 6.1 `auto_handoff.py` — Protocolo de Finalização (CRÍTICO)
```python
emit(handoff, *, gates_passed, gates_required, project_path, carry_overs=[], deliver=False) -> EmitResult
emit_terminal(run_id, summary, artifact_paths, project_path, gates_passed=set()) -> EmitResult
render_copilable_template(handoff, handoff_path, ...) -> str
deliver_prompt(prompt, *, stream=None) -> None   # v5.3.0 — entrega encoding-safe (nunca crasha)
detect_harness_capabilities() -> HarnessCapabilities
CANONICAL_12_GATES: frozenset[str]               # G01..G12 (intacto — NÃO inclui o G10 do #04)
```
- **`deliver_prompt` (v5.3.0):** consome o prompt JÁ renderizado por `render_copilable_template` (fonte única — R-04) e o escreve robusto: stream UTF-8 → integral; `reconfigure("utf-8")` best-effort; qualquer `UnicodeEncodeError` → fallback ASCII determinístico (moldura `═─━│` → `=/-/|`, resto via NFKD). **Nunca levanta.** Anti-leak (`[[ADR-006]]`): só escreve o prompt copilável.
- **`emit(deliver=True)`:** roteia o prompt copilável via `deliver_prompt`. Default `False` ⇒ comportamento bit-a-bit do path `auto` (net-zero).
- **Bloqueio:** `gates_required - gates_passed ≠ ∅` → `GateNotSatisfiedError`. `block_next_phase=True` (#06 score<6.0) → `BlockedNextPhaseError`.
- **Modos (`[[ADR-013]]`):** `auto` (spawn nativo) / `copilable` (imprime template SSOT) / `hybrid`. Override: `PIPELINE_HANDOFF_MODE=copilable`.

> **Nota sobre o gate G10 (#04-Executor):** é um gate de PROCESSO *intra-bloco* (log-por-passo) — **NÃO** pertence ao frozenset `CANONICAL_12_GATES` (gates de handoff inter-agente G01–G12), que permanece intacto.

### 6.2 `memory_reader.py` + `memory_writer.py`
- **`read_for_surfacing`** — 5 filtros em ordem: (1) quarantine → skip; (2) hash SHA-256 ≠ → quarentena in-place; (3) decay (×0.5 se >90 dias); (4) relevância <0.3 → skip; (5) budget (MAX_ENTRIES=5 + token-budget por tipo).
- **`write_entry`** — valida `body` vs 12 INJ-XX, computa `hash_content`, marca `quarantine=True` se suspeito. Cap por tipo (patterns/antipatterns 1500, tech_decisions 1000, projetos 800, workflows 700). **Editar o body de uma entrada quebra o hash (RS-012/RS-013) → quarentena**: conteúdo novo = append `write_entry`, nunca edição in-place.

### 6.3 `web_search.py` — Tavily + DuckDuckGo fallback
```python
do_search(query, max_results, run_id, engine="auto") -> dict
sanitize_query_arg(raw) -> str          # allowlist + max 512 chars (RS-010)
sanitize_report_output(text) -> tuple   # SECRET_REGEXES (RS-018)
```
Discovery do `.env` via `_aplus_root()/'.env'` (self-contained — v5.3.0). `engine="auto"` usa Tavily se chave setada; senão DDG (warning).

### 6.4 `safelog.py` — Observabilidade JSONL (`[[ADR-006]]`/`[[ADR-041]]`)
```python
log_execution(run_id, agent_name, phase, step, status, ..., project_path=_paths.safelog_dir()) -> SafeLogEntry | None
read_safelog(project_path) -> tuple[list, list]
aggregate_run(entries) -> dict   # latência/agente + P50/P95/P99, tokens, failure_rate, top-5 phases, cost_usd_total + cost_usd_by_agent, telemetry_completeness
```
- **CROSS-PROJETO:** sempre `project_path=_paths.safelog_dir()` (= `engine/`), NUNCA a pasta do projeto.
- **Campos PROIBIDOS** (rejeitados via `extra=forbid`): `prompt_content`, `output_text`, `api_key`, `secret`, `password`, `*_token`, `credential`.
- **R-01:** se falhar, emite `RuntimeWarning` e segue (não bloqueia).
- **Observabilidade econômica (v5.3.0 / GAP-099, `ADR-016`):** `cost_usd` e `latency_ms` deixaram de ser nulos — `emit()`/`emit_terminal()` populam latência real (cronômetro) + custo estimado por tokens (números puros; anti-leak preservado). Tarifas overridáveis por env `PIPELINE_COST_USD_PER_MTOK_IN`/`PIPELINE_COST_USD_PER_MTOK_OUT` (USD por 1M tokens).

#### 6.4.1 SLOs-alvo do harness (v5.3.0 — não-bloqueantes neste passe)
Alvos de saúde observáveis via `aggregate_run` (documentados, não travam release):

| SLO | Alvo | Métrica de `aggregate_run` |
|---|---|---|
| Taxa de falha por run | `failure_rate <= 0.02` (2%) | `failure_rate` |
| Completude de telemetria | `>= 0.95` (95%) das entradas com `cost_usd` + `latency_ms` populados | `telemetry_completeness` |
| Cobertura de testes | `>= 87.07%` (gate R-01) | (pytest `--cov`) |

> SLOs são **documentados** (não-bloqueantes) neste passe. Latência por agente: `latency_total_ms_by_agent` + percentis `latency_ms_p50/p95/p99`. Custo por agente: `cost_usd_by_agent`.

### 6.5 `_validate_handoff.py` — Gate Pydantic executável (`[[ADR-011]]`/`[[ADR-018]]`)
```python
validate_artifact(path, schema) -> HandoffValidationResult  # ok/artifact_path/schema_name/errors/warnings (não levanta)
```
Detecta formato (Markdown frontmatter | JSON | YAML). `[quarantined]` é tratado como erro semântico (RS-014).

### 6.6 `_paths.py` — Workspace discovery self-contained (`[[ADR-037]]`/`[[ADR-043]]`)
```python
find_workspace_root(start=None) -> Path   # marker .workspace-marker.json
WORKSPACE_SUBDIR: str                      # "" no layout self-contained (v5.3.0)
_aplus_root() -> Path                      # find_workspace_root() / WORKSPACE_SUBDIR
memory_dir() / helpers_dir() / schemas_dir() / agents_dir() / adrs_dir() / manual_dir()
safelog_dir() -> Path                      # engine/ (cross-projeto)
project_dir(slug) / project_history_dir(slug) / phase_dir(slug, fase) / ensure_project_scaffold(slug)
```
- **Slug anti-traversal (RS-RT-001):** `_slug_or_raise()` roda ANTES de toda composição de Path; slugs com `..`/`/`/`\`/vazio levantam `ValueError`.
- **Self-contained (RS-RT-002):** com `WORKSPACE_SUBDIR=''`, `_aplus_root() == find_workspace_root()`; caminhos absolutos idênticos ao layout antigo (zero duplicação de segmento).

### 6.7 `_validate_wikilinks.py` — gate G-b (`[[ADR-033]]`)
```bash
python -m helpers._validate_wikilinks --all          # full scan (CI)
python -m helpers._validate_wikilinks --staged       # pre-commit (apenas staged)
python -m helpers._validate_wikilinks --scope=new    # ignora baseline (só novos) — gate de release
```
Ignora fenced/inline code → wikilinks em backtick (`[[ADR-XXX]]`) NÃO são validados. Search-roots: `ADRs/`, `agents/`, `memory/`, `manual/`, `plano-implementacao-*`, `.md` da raiz.

### 6.8 `_zero_poluicao.py` — gate de órfãos/leaks
```python
find_phase_artifact_orphans(root) -> list   # artefato-de-fase fora de phase_dir
find_leaked_safelogs(root) -> list           # safelog.jsonl vazado sob History-<slug>/ (INFO-002)
```

### 6.9 Utilitários
| Helper | Propósito |
|---|---|
| `_audit.py` | audit trail YAML (RS-015) |
| `_integrity.py` | SHA-256 dos helpers críticos (`--verify`) (RS-011) |
| `_quota.py` | telemetria Tavily/DDG, reset mensal (RS-021) |
| `_domains.py` | allowlist de domínios (RS-004) |
| `_sanitize.py` | `SECRET_REGEXES`, `sanitize_for_output()` |
| `_yaml_codec.py` | `parse_frontmatter()` / `serialize_frontmatter()` |
| `_search_engines.py` | Tavily/DDG + subprocess hardening (RS-009) |
| `_smoke_subplanos.py` | WF-01 — frontmatter YAML de sub-planos (`[[ADR-020]]`) |
| `_context_loader.py` | `ContextSchema` + `is_block_complete()` |

---

## 7. SCHEMAS PYDANTIC v2

> `<raiz>/engine/schemas/` — todos com `ConfigDict(extra='forbid')` LITERAL (gravado no código, não inferido — `[[ADR-038]]`).

| Schema | Produzido por | Caps relevantes |
|---|---|---|
| `ContextSchema` | #00 | `slug` regex `^[a-z0-9-]+$`; `run_id` UUID4; `adrs` regex `^ADR-\d{3}$` |
| `EscopoSchema` | #01e | `versao` MAJOR.MINOR.PATCH |
| `ThreatModelSchema` | #02 | `stride_findings`/`mitigations` capped |
| `PlanoIndexSchema` / `SubPlanoSchema` | #03 | sub-planos ≤10; frontmatter YAML (`[[ADR-020]]`) |
| `ImplementationLogSchema` | #04 | `blocos` dict["1".."16"]; `bloco_atual` 1-16; `StepLogEntry.passo_id` regex `^\d+\.\d+$` |
| `TestReportSchema` | #05 | `coverage_percent` 0-100 |
| `SecurityReportSchema` | #06 | `rs_covered` regex `^RS-\d{3}$` |
| `StaffReviewSchema` | #08 | `veredito` Literal; `areas_revisadas` ≥8 |
| `ObservabilityReportSchema` | #07 | esqueletos OSS |
| `DocsReportSchema` | #09 | `mermaid_diagrams ≤5`; `docs_artifacts ≤20` |
| `SentinelReportSchema` | #10 | `audit_findings ≤100`; `recommendations ≤20` |
| `ReviewReportSchema` | #11 | dimensões próprias |
| `RetrospectiveSchema` | #12 | `lessons_learned` capped |
| `HandoffSchema` | TODOS (via `auto_handoff`) | `artifact_paths ≤10`; `context_summary ≤2000c`; token budget ≤2500 (`[[ADR-014]]`) |
| `SafeLogEntry` | `safelog.py` | campos sensíveis PROIBIDOS; `error_code` Literal |
| `MemoryEntrySchema` | `memory_writer.py` | `relevance_score` 0-1; `hash_content` SHA-256 |
| `BrainstormStateSchema` | #01a..#01e | `fase` Literal; `gate_satisfacao_extrema` bool |

Contratos não-Pydantic: `injection_patterns.json` (12 INJ-XX), `agent_invocation_contract.md` (RS-009), `isolation_protocol.md` (3 zonas).

---

## 8. MEMÓRIA DA PIPELINE

> `<raiz>/A+ AGENTS/memory/` — CROSS-PROJETO (não roteia por fase). SSOT semântica + episódica + procedural.

| Arquivo | Categoria | Quem escreve | Quem lê |
|---|---|---|---|
| `patterns.md` | Semântica | #12 (PR aprovada) | TODOS via `memory_reader` |
| `antipatterns.md` | Semântica | #12 | TODOS |
| `tech-decisions.md` | Semântica | #12 | #00, #03 |
| `workflows.md` | Procedural (`[[ADR-007]]`) | #12 | TODOS |
| `projetos.md` | Episódica | #12 | #00, #09 |
| `agent-improvement-backlog.md` | Operacional | mantenedores | mantenedores |

- **#12-Retrospective é SSOT de escrita** em patterns/antipatterns/tech-decisions/workflows/projetos. Agentes intermediários propõem; humano aprova; #12 grava via `write_entry`.
- **Editar o body de uma entrada existente quebra o hash → quarentena (RS-012/RS-013).** Reconfirmação com data-de-hoje = no-op. Conteúdo novo = append `write_entry`. Bodies sem backtick/`$(...)`/`{{...}}`.

---

## 9. ADRs CANÔNICOS

> `<raiz>/A+ AGENTS/ADRs/` — documentos Nygard físicos. A v5.2.1 canonizou `ADR-034..042` (contagem 13 → 22, fechando `GAP-NEW-096`); a v5.3.0 canonizou fisicamente `ADR-043` / `ADR-044` / `ADR-045` (contagem **22 → 25**); a v5.5.0 (REL-02) canonizou `ADR-057..062` (governança) + **7 retroativos** (`ADR-005/006/007/009/011/013/018` — regime R-CANON, `LEGACY_LOGICAL_ADRS` 16 → 9). O gate `G-a` mantém os tokens válidos (0 dangling). Catálogo executável de RS-*/R-*: `engine/schemas/_rs_catalog.py` (`[[ADR-058]]`); fórmulas de score: `docs/scoring-engine.md`; dual-API de memória: `docs/memoria-apis.md`; débito central: `DEBT.md`.

| ADR | Decisão |
|---|---|
| `[[ADR-001]]` | Helpers migrados para `engine/helpers/` |
| `[[ADR-002]]` | Sentinel canonizado (renumerado #10 na v5.0.0) |
| `[[ADR-003]]` / `[[ADR-037]]` | Path discovery via `.workspace-marker.json` + `_paths` (SSOT marker) |
| `[[ADR-004]]` / `[[ADR-038]]` | Pydantic v2 `extra='forbid'` literal (doc-vs-schema) |
| `[[ADR-005]]` | Isolation Tags — 3 zonas (`isolation_protocol.md`) |
| `[[ADR-006]]` | SafeLog JSONL anti-leak |
| `[[ADR-007]]` | 4ª categoria de memória procedural (`workflows.md`) |
| `[[ADR-008]]` | Naming canônico `context-[slug].md` (BREAKING v4.0.0) |
| `[[ADR-009]]` | #01 decomposto em 5 sub-agentes |
| `[[ADR-011]]` / `[[ADR-018]]` | `validate_artifact` pre-write (16/16 agentes) |
| `[[ADR-012]]` / `[[ADR-013]]` | `auto_handoff.emit()` SSOT + modos auto/copilable/hybrid |
| `[[ADR-014]]` | Handoff token budget 2500 |
| `[[ADR-015]]` | 12 gates humanos inegociáveis (`CANONICAL_12_GATES`) |
| `[[ADR-020]]` | Frontmatter YAML obrigatório em sub-planos |
| `[[ADR-021]]` | Harness primário Claude Code |
| `[[ADR-022]]` | `.env` canônico no workspace-of-agents |
| `[[ADR-023]]` | Cap MilestoneBlock 16 |
| `[[ADR-024]]` / `[[ADR-025]]` | Handoff confirmation gate + Fast-Track |
| `[[ADR-027]]` / `[[ADR-028]]` / `[[ADR-029]]` | Decomposição Sentinel/Threat/Plan |
| `[[ADR-030]]` / `[[ADR-031]]` | #07-Observability + #09-Docs opcionais |
| `[[ADR-032]]` / `[[ADR-033]]` | Lente Obsidian + wikilinks pre-commit |
| `[[ADR-034]]` | Taxonomia top-level `agents/NN-<nome>/` |
| `[[ADR-035]]` | Renumeração linear 00-12 |
| `[[ADR-036]]` | Migração atômica 2-camadas |
| `[[ADR-039]]` | Descarte híbrido DELETE-vs-ARCHIVE |
| `[[ADR-040]]` | `phase_dir` SSOT (roteamento por fase) |
| `[[ADR-041]]` | SafeLog em `engine/` (cross-projeto) |
| `[[ADR-042]]` | #08-Staff roteado (fim do HARDCODED-REPO) |
| `[[ADR-043]]` | Workspace self-contained (marker único na raiz) — canonizado v5.3.0 |
| `[[ADR-044]]` | DELETE 100% de PII no pacote distribuível (refina `[[ADR-039]]`) — canonizado v5.3.0 |
| `[[ADR-045]]` | Distribuição: pyproject + requirements top-level + CI/smoke + repo novo — canonizado v5.3.0 |

---

## 10. PROTOCOLO DE FINALIZAÇÃO

> UMA SSOT executável: `engine/helpers/auto_handoff.emit(...)`. Substitui o legado bloco textual *"PROMPT PARA A PRÓXIMA ETAPA"*.

### 10.1 Sequência canônica em cada agente
```
1. Conclui a fase + valida artefato via _validate_handoff.validate_artifact(...)
2. Confirma TEXTUALMENTE com o operador os gates aplicáveis (R-03 humano-no-loop)
3. Monta o HandoffSchema (run_id, previous/next_agent, artifact_paths, context_summary,
   decision_log, expected_artifacts) — todos roteados via phase_dir
4. result = emit(handoff, gates_passed={...}, gates_required={...},
                 project_path=phase_dir(slug, "NN-nome"), carry_overs=[],
                 deliver=True)   # deliver=True em fallback copilável → entrega encoding-safe
5. Helper: re-valida schema, checa gates, dispatch por modo, grava JSON na subpasta da fase,
   append SafeLog em engine/
```

### 10.2 Entrega copilável encoding-safe (v5.3.0)
Em harness sem spawn nativo (Copilot/console legado), o handoff cai em `mode=copilable` e o prompt é entregue por `deliver_prompt`. Em console Windows cp1252 isso **não crasha mais**: o fallback ASCII determinístico converte a moldura/acentos e nunca levanta `UnicodeEncodeError`. Em console moderno (UTF-8/`reconfigure`), a moldura e os acentos chegam intactos. Diagnóstico: ver §16 "crash cp1252".

### 10.3 Gate humano (R-03 / `[[ADR-015]]`) — confirmar ANTES de `emit()`
- [ ] DoD do bloco verde — todos os passos `✅ Concluído` (e GATE G10 no #04: 1 `StepLogEntry` por passo, NÃO-BATCH).
- [ ] `validate_artifact(...)` retornou `ok=True`.
- [ ] Zero regressão (suítes pré-existentes passam — R-01).
- [ ] Passaporte populado (`fases_concluidas` + `proxima_fase`).

### 10.4 Contrato terminal (#12 — `[[ADR-018]]`)
```python
emit_terminal(run_id, summary, artifact_paths=[phase_dir(slug,"12-retrospective")/f"retrospective-{slug}.md"],
              project_path=phase_dir(slug,"12-retrospective"), gates_passed={...})
# NÃO chama próximo agente. NÃO grava handoff JSON. Append SafeLog terminal.
```

---

## 11. ROTEAMENTO DE OUTPUTS POR FASE + WORKSPACE SELF-CONTAINED

### 11.1 Roteamento por fase (`[[ADR-040]]`/`[[ADR-041]]`/`[[ADR-042]]`)
- **Artefato-de-fase + handoff JSON** → `phase_dir(slug, "NN-nome")` (= `History-<slug>/NN-Nome-<slug>/`). NUNCA na raiz plana do projeto.
- **SafeLog** → `_paths.safelog_dir()` (= `engine/`) — **CROSS-PROJETO** (`[[ADR-041]]`).
- **CROSS-PROJETO (não roteiam):** `memory/` + `safelog`. **Código/entregável (não roteia):** `tests/`, `pytest.ini`, `conftest.py`.
- **`#08-Staff`** roteado em `phase_dir(slug, "08-staff")` — o HARDCODED-REPO `engine/Relatórios Staff/` foi eliminado (`[[ADR-042]]`).
- **Gate de zero-poluição:** `_zero_poluicao.find_phase_artifact_orphans(root)` prova 0 órfãos; `find_leaked_safelogs(root)` prova 0 safelog vazado sob `History-`.

```python
from helpers._paths import phase_dir, safelog_dir
this_dir = phase_dir(slug, "04-executor")   # destino do impl-log + handoff desta fase
log_dir  = safelog_dir()                    # engine/ (cross-projeto)
```

### 11.2 Workspace self-contained (F4 / `[[ADR-037]]`/`[[ADR-043]]`)
- A raiz `A+ AGENTS/` é autocontida: resolução determinística via `.workspace-marker.json` **único**.
- `_aplus_root() = find_workspace_root() / WORKSPACE_SUBDIR`, com `WORKSPACE_SUBDIR=''` no layout self-contained ⇒ `_aplus_root() == find_workspace_root()`.
- Eliminou-se o literal de composição `"A+ AGENTS"` dos 12 resolvers de `_paths.py` (+ fallbacks de `_validate_wikilinks.py` + discovery de `.env` em `web_search.py`).
- **Distribuição:** mover/clonar a pasta `A+ AGENTS/` para outra workstation funciona sem editar paths — basta o marker na raiz. Smoke de onboarding (`docs/onboarding-smoke.md`): venv → `pip install -r requirements.txt -r requirements-dev.txt` → `cp .env.example .env` → `cd engine && pytest -c pytest.ini ../tests` (1146/31 na v5.4.0).
- **Anti-traversal preservado (RS-RT-001):** slugs maliciosos levantam `ValueError` antes de compor Path.

---

## 12. GATES DE GOVERNANÇA: G-a (canonização ADR) + G-b (wikilink)

> Governança por **fitness-function** (v5.2.1+): o que a cadeia "impl-log-como-SSOT" não pega sozinha passa a ser fechado **executavelmente** por teste.

### 12.1 Gate G-a — canonização de ADR (`tests/test_adr_canonization.py`)
- Coleta todo token `ADR-NNN` referenciado em `agents/**/*.md` + impl-logs sob `*/History-*/` e asserta que existe `ADRs/ADR-NNN*.md` físico (**dangling-ADR = 0**).
- Inclui **controle negativo que BITE** (ADR sintético sem arquivo é detectado) + reserva de faixa (046+) que força canonização futura (043/044/045 já são físicos).
- Baseline allowlist `LEGACY_LOGICAL_ADRS` para refs lógicas legadas sem arquivo — **encolhida 20 → 16** na v5.3.0 (FreezingArchRule: só pode encolher; `{003,016,017,999}` removidos por serem dead weight). Snapshot `_LEGACY_FREEZE_CEILING_V521` trava o teto histórico.
- **Por que existe:** impede o antipadrão F9 (ADR citado-como-implementado mas ausente do disco) de reaparecer.

### 12.2 Gate G-b — wikilink (`_validate_wikilinks --scope=new`)
- Critério binário de release: EXIT 0 = todo wikilink `[[..]]` em artefato NOVO resolve.
- **Lição crônica:** wikilink na PROSA de logs/docs deve vir **sempre em backtick** (inline-code) — o validador ignora code-fences, então `[[ADR-NNN]]` em backtick não bita o gate. O `--lint-bare-adr` (G-b 1ª classe, v5.3.0) detecta `[[ADR-NNN]]` bare na prosa fora de `ADRs/`/lente Obsidian.
- **Nunca** encadear `--all` (EXIT 1 by-design por legados) em comando composto — rodar isolado/informativo.

---

## 13. LENTE OBSIDIAN (`[[ADR-032]]`/`[[ADR-033]]`)

> Lente de visualização **read-mostly** sobre `A+ AGENTS/`. Obsidian **não** é SSOT — o `.md` no disco + git permanecem a fonte da verdade. Remover `.obsidian/` não perde nenhum dado canônico.

- **Plugins (whitelist estrita):** Dataview ≥0.5.67 (DQL only — `enableDataviewJs:false`/`enableInlineDataviewJs:false`), Templater ≥2.0, Tag Wrangler — pinning SHA-256 em `community-plugins-checksums.json`. Propor novo plugin exige ADR explícito.
- **`.obsidiansyncignore` (RS-PA-007):** 6 patterns que bloqueiam sync de segredos (`​.env*`, `*.pem`, `*.key`, `credentials.json`, `secrets.*`, quota Tavily local).
- **5 templates Templater** em `Templates/` (passaporte/escopo/sub-plano/threat-model/retrospective).
- **`_DASHBOARD.md`** — 6 queries Dataview DQL (read-only).
- **Wikilinks (`[[ADR-033]]`):** artefatos canônicos NOVOS usam `[[ADR-NNN]]`/`[[RS-NNN]]`/`[[WF-NN]]`; legados `[texto](path)` permanecem sem rewrite forçado. Gate `--scope=new`.

---

## 14. MODOS OPERACIONAIS + PLAYBOOKS

### 14.1 Tabela de modos
| Modo | Quando ativar | Origem | Comportamento |
|---|---|---|---|
| **Greenfield** | Pasta vazia | #00 | 10 perguntas em 1 mensagem |
| **Retro** | Arquivos sentinela presentes | #00 | Inferência + perguntas mínimas |
| **Collision** | `context-*.md` já existe | #00 | Preenche apenas vazios |
| **Fast-Track** | `context.md` maduro | #00 | Pula #01; escopo sintético (`[[ADR-025]]`) |
| **Standalone** | Sem `context.md` | #06 | Fallback "threat-model-express" RS-B01..RS-B14 |
| **Modo Delta** | Feature em projeto existente | #01 | Pula 01a; entregável é adendo |
| **SUÍTE PARALELO** | Default em Claude Code | #03 | Spawn nativo em paralelo via Task |
| **COPILABLE** | Fallback sem spawn | #03/#04 | Imprime template (entrega encoding-safe — v5.3.0) |
| **HÍBRIDO POLISH-DRIVEN** | Default em Claude Code | #04 | Finaliza tudo no log antes de avançar |

### 14.2 Playbook A — Projeto novo (~1 sprint)
```
1. Checklist §3 (helpers + .env + suíte 1146/31 verde)
2. #00-Brief Greenfield → context-<slug>.md (confirmar passaporte)
3. #01-Brainstorm → 01a..01e → escopo-<slug>.md
4. #02-Threat → STRIDE/OWASP/DREAD → RS-XXX (confirmar ≥1 RS crítico)
5. #03-Plan PARALELO → plano-implementacao-<slug>/ (cap 16; RS×ADR×passo 100%)
6. Para cada Bloco N: #04-Executor HÍBRIDO POLISH-DRIVEN (GATE G10 por passo) + #05-Test parcial
7. #05-Test consolidado → coverage + lacunas; #06-Security (score ≥ 6.0 obrigatório); #08-Staff
8. #10-Sentinel (Dim 2.7); #12-Retrospective (emit_terminal + entradas de memória)
```

### 14.3 Playbook B — Modo Delta (feature em projeto existente)
```
1. #00-Brief COLLISION (completa só vazios)
2. #01-Brainstorm Modo Delta (pula 01a → adendo ao escopo)
3. #02-Threat sobre o agravado → RS-NEW + matriz de cobertura
4. #03-Plan → 1-3 Milestone Blocks; #04..#09 normais; #12 atualiza projetos.md
```

### 14.4 Playbook C — Auditoria periódica
```
1. #10-Sentinel diretamente (Audit #N+1) — gap analysis + comparação com Audit #N
2. (opcional) #11-Review (visão 360°)
3. Priorizar recomendações em agent-improvement-backlog.md
```

---

## 15. ANTI-PADRÕES A EVITAR

| # | Anti-padrão | Por quê dói | Alternativa |
|---|---|---|---|
| 1 | Pular #00-Brief | Drift de restrições | Sempre crie `context-[slug].md` (Retro em 30s) |
| 2 | Vagueza em #01b | R-INV #1 → retrabalho 5x | Responda exaustivo |
| 3 | Copiar v1→v2 no escopo | `EscopoSchema` bloqueia | Template H por versão |
| 4 | Pular #02-Threat em API/SaaS | RS ausentes → #06 bloqueia | #02 sempre antes de #03 |
| 5 | #03 em arquivo único `PLANO_*.md` | Sem gate inter-bloco | Suíte multi-doc (00-INDEX + sub-planos) |
| 6 | #04 sem impl-log / batch de passos | GATE G10 violado; estado stale | 1 `StepLogEntry` por passo, antes de avançar |
| 7 | `MagicMock()` inline | Drift de mocks | Factory no `conftest.py` |
| 8 | #06 sem bandit/pip-audit | Score subjetivo | Modo Agente; scanners + evidence-first |
| 9 | Inferir RS sem ler arquivo | R-02 violado | Cite arquivo:linha |
| 10 | Escrever direto em `patterns.md` fora do #12 | #12 é SSOT | Propor via `write_entry`; #12 consolida |
| 11 | Editar body de entrada de memória | Quebra hash → quarentena (RS-012) | Append nova entrada, nunca editar in-place |
| 12 | Wikilink em prosa SEM backtick | Bita o gate G-b (`--scope=new`) | `[[ADR-NNN]]` sempre em inline-code na prosa |
| 13 | `print(EmitResult.prompt)` em console legado | Crash cp1252 (AT-09) | `emit(deliver=True)` ou `deliver_prompt(result.prompt)` |
| 14 | Hardcode de path absoluto nos `.md` | Quebra portabilidade self-contained | `_paths` / one-liner ancorado no marker |
| 15 | Artefato-de-fase na raiz plana | Poluição; `_zero_poluicao` bita | Sempre `phase_dir(slug, "NN-nome")` |
| 16 | Ignorar `block_next_phase=True` do #06 | Bypass de gate de segurança | Voltar a #04, corrigir, re-rodar até score ≥ 6.0 |
| 17 | Sentinel #10 substituir Review #11 | Cobertura incompleta | Use ambos (complementares) |
| 18 | Pular #12-Retrospective | Memória estagna | #12 é cheap e capitaliza |

---

## 16. TROUBLESHOOTING

| Sintoma | Causa provável | Resolução |
|---|---|---|
| `UnicodeEncodeError` ao imprimir prompt copilável | `print(template)` em console Windows cp1252 (AT-09) | Use `emit(deliver=True)` / `deliver_prompt(result.prompt)` — fallback ASCII nunca crasha (v5.3.0) |
| `GateNotSatisfiedError: G07 missing` | Operador não confirmou DoD | Validar DoD textualmente, re-emitir |
| `BlockedNextPhaseError: score < 6.0` | #06 detectou vulnerabilidade | Voltar a #04, corrigir, re-rodar #06. NÃO contornar |
| `ValidationError: extra inputs not permitted` | Schema `extra='forbid'` | Remover campo extra. NUNCA mudar schema sem ADR |
| `RuntimeWarning: safelog write failed` | Path read-only / disco cheio | R-01 segue mesmo assim; corrigir para próxima execução |
| `_paths.find_workspace_root()` retorna `None` | Marker `.workspace-marker.json` ausente | Criar o marker único na raiz de `A+ AGENTS` |
| Marker ambíguo / root errado | Múltiplos markers em ancestrais | Manter UM marker (raiz `A+ AGENTS`); remover duplicados de pastas-pai |
| `mode="auto"` falha em Copilot | Sem Task tool nativo | Usar `mode="hybrid"`/`copilable` |
| `_validate_wikilinks --scope=new` EXIT 1 | Wikilink `[[..]]` na prosa sem backtick OU ADR ausente | Pôr wikilink de prosa em inline-code; canonizar o ADR (G-a) |
| `test_adr_canonization` falha (dangling) | ADR citado mas ausente de `ADRs/` | Canonizar `ADRs/ADR-NNN*.md` físico |
| Quarentena massiva em `memory_reader` | Entradas editadas sem atualizar `hash_content` | Re-rodar `memory_writer` (ou append nova entrada) |
| Sentinel busca web 0 resultados | Tavily quota mensal exceeded | Esperar reset (1º do mês) ou `--engine ddg` |

### Degradação graciosa
- **Sem `TAVILY_API_KEY`:** Sentinel cai em DDG (warning).
- **Sem `ANTHROPIC_API_KEY`:** eval suites em `claude-code-local` ($0).
- **Sem `Task` tool:** #03 cai em COPILABLE (handoff encoding-safe).
- **Sem `safelog.py`:** R-01 — pipeline continua; #12 degrada graciosamente.
- **Sem `memory/`:** todos seguem (memória vazia = estado válido).

---

## 17. GLOSSÁRIO CANÔNICO

| Termo | Definição |
|---|---|
| **R-XX** | Regras Invioláveis. R-01 (nunca bloqueia por falha de memória/log); R-02 (sem RS sem critério); R-03 (humano-no-loop antes de `emit`); R-04 (SSOT do prompt = `render_copilable_template`); R-06 (não logar/expor `.env`/PII); R-07 (PT-BR estrito). |
| **RS-XXX / RS-PA-/RS-RT-/RS-HAN-** | Requisito de Segurança. RS-RT-001 (anti-traversal de slug), RS-RT-002 (resolução determinística self-contained), RS-HAN-001 (handoff encoding-safe), RS-PA-010 (#09-Docs read-only sobre ADRs). |
| **ADR-NNN** | Architecture Decision Record (Nygard). Imutável após canonizado; arquivo físico em `ADRs/`. |
| **WF-NN** | Workflow procedural (`[[ADR-007]]`). |
| **DoD** | Definition of Done — lista binária por bloco/passo. |
| **GATE G10** | Gate de PROCESSO do #04 (log-por-passo, NÃO-BATCH). NÃO pertence ao `CANONICAL_12_GATES`. |
| **G01..G12** | Gates de handoff inter-agente (`CANONICAL_12_GATES`). |
| **G-a / G-b** | Fitness-functions: G-a = canonização de ADR (`test_adr_canonization`); G-b = wikilink (`_validate_wikilinks --scope=new`). |
| **F9** | Antipadrão "decisão/ref atrás da SSOT" (docs/ADR/passaporte defasados vs código). Combatido por G-a/G-b + gate G10. |
| **INJ-01..INJ-12** | 12 patterns anti-injection (`injection_patterns.json`). |
| **POLISH-DRIVEN / HÍBRIDO** | Modo do #04: finaliza tudo no log antes de avançar; parte spawn nativo. |
| **phase_dir** | `History-<slug>/NN-Nome-<slug>/` — destino roteado dos artefatos-de-fase (`[[ADR-040]]`). |
| **Workspace self-contained** | `A+ AGENTS/` resolve paths via marker único, sem hardcode (`[[ADR-037]]`/`[[ADR-043]]`). |
| **Passaporte** | `context-[slug].md`. Lido por todos; atualizado a cada fase. |
| **SSOT invertida** | #09-Docs LÊ o impl-log e nunca escreve; o impl-log é a fonte da documentação. |
| **Carry-over** | Pendência transferida (com justificativa explícita no log). |

---

> **Fim do MANUAL OPERACIONAL.**
> **Versão deste documento:** 2.0.0 — 2026-06-02 (cobre Pipeline A+ v5.3.0).
> **Mantenedor:** equipe operadora do harness.
