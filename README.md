# Pipeline A+ v6.2.0 — Harness-nativo: 7 fases, subagents e gates executaveis

> **Ultima atualizacao:** 2026-07-12 (re-sincronizacao doc↔codigo pos-auditoria de
> 2026-07-11; a versao anterior deste README descrevia a v5.4.0).
> **CHANGELOG:** [CHANGELOG.md](./CHANGELOG.md) (Keep-a-Changelog — v3.0.0 -> v6.2.0).
> **Manual de uso do operador:** [manual/MANUAL-DE-USO-A-PLUS-v6.2.0.md](./manual/MANUAL-DE-USO-A-PLUS-v6.2.0.md)
> (o manual operacional v5 esta marcado como superado e mantido so como historico).
> **Arquitetura (Mermaid):** [docs/architecture.mmd](./docs/architecture.mmd).
> **Contribuir:** [CONTRIBUTING.md](./CONTRIBUTING.md).

Projeto **META / dogfooding**: o "produto entregue" e a **propria Pipeline A+**. Desde a
v6.0.0 a pipeline e **cidada nativa do Claude Code**: em vez de 13 prompts copy-paste,
um ciclo roda em **7 fases** (spec → threat → plan → execute → verify → review →
retrospective) orquestradas pela skill **`/pipeline`**, com **8 subagents** em
`.claude/agents/`, **6 skills** em `.claude/skills/`, **gate executavel por fase**
(`helpers._cycle_gate` valida o artefato contra o schema Pydantic; sem validacao nao
avanca) e **3 gates humanos** default-deny (escopo, execucao, encerramento — silencio =
STOP). O estado do ciclo e retomavel entre sessoes (`pipeline-state.json` +
`progress-<slug>.md` + `features-<slug>.json` + git log).

- Versao corrente: **v6.2.0** (tag `v6.2.0`; roadmap self-improving REL-01..REL-06
  encerrado em 2026-07-04)
- Harness primario: **Claude Code (CLI/IDE)** — spawn nativo via Task/Agent tool (`[[ADR-021]]`)
- Debito conhecido e carry-overs: [DEBT.md](./DEBT.md)

---

## Superficie v6 (ativa)

| Fase | Subagent | Artefato (schema) | Gate humano |
|---|---|---|---|
| 1 spec | `spec` | `context-<slug>.md` + `escopo-<slug>.md` (Context/EscopoSchema) | **escopo** |
| 2 threat | `threat` | `threat-model-report-<slug>.md` (ThreatModelSchema) | — |
| 3 plan | `plan` | `00-INDEX.md` + sub-planos (PlanoIndex/SubPlanoSchema) | **execucao** |
| 4 execute | `executor` | codigo + `implementation-log-<slug>.md` (ImplementationLogSchema) | — |
| 5 verify | `verify-test` ∥ `verify-security` | TestReport ∥ SecurityReport (fan-in: ambos) | — |
| 6 review | `review` | StaffReview + ReviewReport | — |
| 7 retrospective | `retrospective` | `retrospective-<slug>.md` (RetrospectiveSchema, TERMINAL) | **encerramento** |

Skills: `pipeline` (orquestrador) · `protocolos-aplus` (SSOT dos protocolos) · `review`
(auditoria ad-hoc, nao avanca o ciclo) · `docs` / `observability` (opcionais) ·
`sentinel` (cadencia). Detalhe operacional completo (comandos, playbooks, antipadroes):
[manual de uso](./manual/MANUAL-DE-USO-A-PLUS-v6.2.0.md).

## Sequencia canonica v5 (camada de LEITURA — texto congelado)

A superficie v5 de 13 agentes foi **arquivada** em `History/agents-v5.3.0/` na v6.0.0
(`[[ADR-072]]` — texto congelado, historia preservada). A tabela abaixo permanece como
**vocabulario de leitura/compatibilidade** (`PHASE_LABELS` em `engine/config.py`, SSOT
`[[ADR-075]]`): roteia artefatos legados e da nome as saidas de fase (`phase_dir`).

<!-- TABELA GERADA (REL-02.8/GV-07): SSOT = PHASE_LABELS + SEQUENCE_SPEC em
     engine/helpers/_docs_generator.py (render_sequence_table). NAO edite as
     linhas a mao — edite a SSOT; tests/test_sequence_ssot.py compara. -->

| # | Agente | Arquivo | Schema de saida | Proximo | Opcional? |
|---|---|---|---|---|---|
| 00 | **Brief** | `agents/00-brief/00-Brief-Agent.md` | `ContextSchema` | #01 | — |
| 01 | **Brainstorm Orquestrador** | `agents/01-brainstorm/01-Brainstorm-Agent.md` | `EscopoSchema` (via 01e) | #02 | — |
| 02 | **Threat Model** | `agents/02-threat/02-Threat-Agent.md` | `ThreatModelSchema` | #03 | — |
| 03 | **Plan** | `agents/03-plan/03-Plan-Agent.md` | `PlanoIndexSchema` + N×`SubPlanoSchema` | #04 | — |
| 04 | **Executor** | `agents/04-executor/04-Executor-Agent.md` | `ImplementationLogSchema` | #05 | — |
| 05 | **Test** | `agents/05-test/05-Test-Agent.md` | `TestReportSchema` | #06 | — |
| 06 | **Security** | `agents/06-security/06-Security-Agent.md` | `SecurityReportSchema` | #07 | — |
| 07 | **Observability** (opcional) | `agents/07-observability/07-Observability-Agent.md` | `ObservabilityReportSchema` | #08 | **OPCIONAL** |
| 08 | **Staff** | `agents/08-staff/08-Staff-Agent.md` | `StaffReviewSchema` | #09 | — |
| 09 | **Docs** (opcional) | `agents/09-docs/09-Docs-Agent.md` | `DocsReportSchema` | #10 | **OPCIONAL** |
| 10 | **Sentinel ⭐** | `agents/10-sentinel/10-Sentinel-Agent.md` | `SentinelReportSchema` | #11 | — |
| 11 | **Review** (opcional) | `agents/11-review/11-Review-Agent.md` | `ReviewReportSchema` | #12 | **OPCIONAL** |
| 12 | **Retrospective (TERMINAL)** | `agents/12-retrospective/12-Retrospective-Agent.md` | `RetrospectiveSchema` | (fim — `emit_terminal()`) | — |

Sub-agentes do #01 (01a captura / 01b deep-dive / 01c pesquisa / 01d refinamento / 01e entregavel)
encadeiam via `BrainstormStateSchema` (`[[ADR-009]]`).
⭐ Sentinel canonico desde v3.0.0 (`[[ADR-002]]`); renumerado para **#10** na v5.0.0 (`[[ADR-035]]`).
Os arquivos `agents/NN-<nome>/` referenciados acima vivem sob `History/agents-v5.3.0/`
desde a v6.0.0 (`agents_dir()` resolve para o arquivo congelado).

---

## Setup

### Pre-requisitos

- Python **3.12+** (`.venv` 3.12.10 validado) — **use SEMPRE o venv deste repo**
  (`.venv\Scripts\python.exe`).
- Pydantic **2.13.x** (schemas executaveis `extra='forbid'`).
- pytest **8.x** (gate de regressao zero — R-01).
- `.workspace-marker.json` presente na raiz de `A+ AGENTS` (resolucao deterministica de paths).

### Gate de regressao zero (R-01) + gates de governanca

```powershell
# A partir de A+ AGENTS\engine (a suite SO funciona com CWD=engine/)
..\.venv\Scripts\python.exe -m pytest -c pytest.ini ..\tests -q
# Esperado v6.2.0: 1265 passed / 21 skipped / 4 deselected — cobertura real ~91%
# (o gate do pytest exige >= 60%; os 21 skips sao as evals, que exigem
#  PIPELINE_EVAL_MODE=claude-code OU ANTHROPIC_API_KEY)

# Gate de wikilinks (artefatos NOVOS) — deve sair EXIT 0
..\.venv\Scripts\python.exe -m helpers._validate_wikilinks --scope=new

# CI local — a MESMA sequencia do ci.yml num comando unico (9 gates, incl. apoio-c3)
cd ..
powershell -ExecutionPolicy Bypass -File tools\ci-local.ps1
# Esperado: "CI LOCAL: VERDE -- 9/9 gates OK."
```

Nao ha remote git: `tools/ci-local.ps1` E a CI (espelha `.github/workflows/ci.yml`).

### Configuracao do .env (`[[ADR-022]]`)

- Localizacao canonica: `<raiz de A+ AGENTS>/.env` (resolvido via `_paths`, sem hardcode).
- `TAVILY_API_KEY` — **obrigatorio** (Tavily Free, 1000 queries/mes; usado pela fase
  spec/pesquisa e pela skill `sentinel`).
- `ANTHROPIC_API_KEY` — **opcional**; sem ela, eval suites rodam em modo
  `claude-code-local` (custo $0).
- Exemplo de nomes (sem valores — R-06): [`.env.example`](./.env.example).
- **R-06:** nenhum agente loga/imprime o conteudo do `.env`.

### Hooks do harness (`[[ADR-070]]`)

`.claude/settings.json` registra o security-hook (PreToolUse bloqueia segredos com
exit 2; PostToolUse registra deteccoes INJ sem bloquear) e a telemetria runtime
(opt-in `PIPELINE_RUNTIME_TELEMETRY=1`). O formato foi corrigido em 2026-07-12 para o
schema do harness (array aninhado `hooks[]` com `type: command` + invocacao por caminho
de arquivo com o python do venv); os scripts foram validados por execucao direta
(payload com segredo ⇒ exit 2). Disparo em sessao real exige sessao (re)iniciada apos
a correcao.

---

## Arquitetura

Diagramas Mermaid em [`docs/architecture.mmd`](./docs/architecture.mmd). Decisoes
arquiteturais vivas (citadas via wikilink em backtick, nunca editadas fora de `ADRs/`):

- Orquestrador `/pipeline` com estado retomavel e gate executavel por fase. `[[ADR-073]]`
- Consolidacao 13→7 fases por coexistencia versionada. `[[ADR-069]]`
- `engine/config.py` como SSOT do vocabulario de layout. `[[ADR-075]]`
- Workspace self-contained, marker unico. `[[ADR-037]]` / `[[ADR-043]]`
- Roteamento de artefatos por fase em `phase_dir(slug, fase)`. `[[ADR-040]]`
- SafeLog CROSS-PROJETO em `engine/`, append-only anti-leak, multi-processo. `[[ADR-006]]` / `[[ADR-041]]` / `[[ADR-076]]`
- Validacao executavel pre-write via `_validate_handoff.validate_artifact`. `[[ADR-011]]` / `[[ADR-018]]`
- Seguranca por hooks no harness. `[[ADR-070]]`
- Memoria/estado em texto versionado + git (banco embutido enterrado com criterio
  objetivo de reabertura). `[[ADR-074]]`

Helpers Python em `engine/helpers/` (33 modulos; importaveis com CWD=`engine/`):
`_cycle_gate` (gate por fase) · `auto_handoff` (emit/emit_terminal) · `memory_reader`/
`memory_writer` (memoria hash-guarded) · `_curation_gate` (curadoria) · `slo_report`
(SLOs do SafeLog) · `feature_state` (CAs toggle-only) · `_progress_file` ·
`_validate_wikilinks` · `_zero_poluicao` · `_security_hook` · `web_search` ·
`prompt_lint` · e utilitarios (`_paths`, `_sanitize`, `_integrity`, `_audit`, ...).
Path discovery: NUNCA hardcode paths absolutos — sempre via `_paths`.

---

## Topologia do workspace (resumo)

```
A+ AGENTS/                                # raiz self-contained (.workspace-marker.json UNICO)
├── .env / .env.example                   # [[ADR-022]] — TAVILY_API_KEY (obrigatorio)
├── README.md / CHANGELOG.md / DEBT.md    # este README + changelog + debito central
├── CLAUDE.md                             # contexto operacional das sessoes Claude Code
├── manual/MANUAL-DE-USO-A-PLUS-v6.2.0.md # manual de uso do operador (v6)
├── .claude/agents/ + .claude/skills/     # superficie v6: 8 subagents + 6 skills
├── engine/                               # config.py + scoring.py + helpers/ + schemas/ + safelog.jsonl
├── memory/                               # memoria cross-projeto (5 categorias + backlog)
├── ADRs/                                 # 64 ADRs Nygard fisicos (imutaveis)
├── tests/                                # suite (1265/21/4) + evals por agente
├── tools/                                # ci-local.ps1 + measure_tokens.py + git-hooks/
├── apoio-c3/                             # CLI `campo` de discovery C3 (suite propria, 42 testes)
├── docs/ / Templates/                    # docs de produto + templates Templater
├── History/agents-v5.3.0/                # texto v5 ARQUIVADO (13 agentes congelados)
└── <slug>/ + History-<slug>/             # projetos de ciclo + artefatos roteados por fase
```

Workspaces de ciclos encerrados na raiz (`engine-v620/`, `memoria-v610/`,
`testes-evals-v560/`, `roadmap-self-improving/`, `safetrip/`) sao historicos — nao editar.

---

## Licenca / License

Consulte `LICENSE` no diretorio raiz do repo (quando aplicavel). Hosting canonico do
operador: Railway.

---

*Pipeline A+ v6.2.0 (META/dogfooding). Docs re-sincronizadas com o codigo real em
2026-07-12 (fonte = codigo, SSOT invertida). SafeLog em `engine/` (`[[ADR-041]]`,
cross-projeto). ADRs sao fonte canonica imutavel — citados via wikilink em backtick,
nunca editados fora de `ADRs/`.*
