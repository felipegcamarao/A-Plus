# MANUAL DE USO — Pipeline A+ v6.2.0

> **Audiência:** o operador humano que quer EXTRAIR RESULTADO da Pipeline A+ — não o desenvolvedor dela.
> **Princípio deste manual:** toda afirmação foi confirmada **lendo o código/configuração real ou executando o comando** em 2026-07-12, contra a tag `v6.2.0` (HEAD `d82cfda`, working tree limpo). O que não pôde ser confirmado está marcado **[NÃO VERIFICADO]**. Docs antigas (README v5.4.0, manual v5.3.0) NÃO foram usadas como fonte de verdade.
> **Substitui:** `manual/MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md` (cobre a superfície v5 de 13 agentes, hoje ARQUIVADA em `History/agents-v5.3.0/` — ver §7.5).
> **Convenção:** referências a ADR aparecem como texto simples (`ADR-NNN`) para não morder o gate de wikilinks.

---

## 1. TL;DR — 1 página

**O que é:** a Pipeline A+ é uma esteira de engenharia de software dirigida por agentes dentro do Claude Code. Na v6, um ciclo tem **7 fases** (spec → threat → plan → execute → verify → review → retrospective), cada uma executada por um **subagente** (`.claude/agents/`), orquestradas pela **skill `/pipeline`** com **gate executável por fase** (código Python valida o artefato; sem validação, não avança) e **3 gates humanos** onde SÓ o seu GO textual destrava (escopo, execução, encerramento — silêncio = STOP). O estado é retomável entre sessões.

**Pré-requisito universal:** abrir a sessão do Claude Code com o diretório de trabalho em `<workspace>/A+ AGENTS`. Todo comando Python usa o venv DESTE repo (`.venv/Scripts/python.exe`) com **CWD = `engine/`**.

**Os 3 fluxos mais valiosos:**

| # | Quero… | Dispare assim |
|---|---|---|
| 1 | **Entregar um projeto/feature com o ciclo completo** | Na sessão do Claude Code: digite `/pipeline` e descreva o projeto (ou o slug de um ciclo existente). Para retomar um ciclo parado: `/pipeline resume`. Você será chamado a dar GO textual 3 vezes (escopo, execução, encerramento). |
| 2 | **Validar o repo antes de commit/tag** | `cd "./"` e rode `powershell -ExecutionPolicy Bypass -File tools\ci-local.ps1` → esperado **`CI LOCAL: VERDE -- 9/9 gates OK.`** (versão rápida: só a suíte, §5.2 — 1265 passed / 21 skipped / 4 deselected em ~36 s). |
| 3 | **Segunda opinião sobre um artefato/projeto SEM mexer no ciclo** | Na sessão: `/review` apontando o que auditar. Não grava `pipeline-state.json`, não avança fase; devolve dimensões A–F + correções cirúrgicas + recomendação STOP/GO. |

**O que mudou desde o manual antigo (se você operava a v5):** os 13 agentes copy-paste NÃO existem mais como superfície ativa — viraram 8 subagentes nativos + 6 skills; o handoff copiável morreu (0 copy-paste; o orquestrador valida e avança); os números de suíte do README/manual antigos (1146/31) estão 2 majors defasados.

---

## 2. Mapa de decisão por cenário

Tabela-resumo ("Quero X → use Y"), com o detalhe de cada cenário logo abaixo.

| Quero… | Use | Referência |
|---|---|---|
| Rodar um ciclo completo | skill `/pipeline` | §2.1 / Playbook 1 |
| Rodar SÓ spec (ou parar no plano) | `/pipeline` + parar no gate humano | §2.2 |
| Rodar SÓ a execução de um plano já aprovado | `/pipeline resume` (fase 4 em diante) | §2.3 |
| Revisar código/artefato pontual | skill `/review` (ad-hoc) | §2.4 |
| Auditoria de segurança / threat model avulsa | subagentes `threat` / `verify-security` ad-hoc | §2.5 |
| Retrospectiva + fechar ciclo | fase 7 do `/pipeline` (gate humano) | §2.6 |
| Ler observabilidade / safelog | `python -m helpers.slo_report --report-only` | §2.7 |
| Atualizar README/CHANGELOG/docs de produto | skill `docs` | §2.8 |
| Auditoria periódica de saúde/atualidade | skill `sentinel` | §2.9 |
| Validar antes de commit/tag | suíte + `tools\ci-local.ps1` | §2.10 / Playbook 2 |
| Curadoria de memória (backlog/quarentena) | `_curation_gate` + `memory_writer` | §2.11 / Playbook 5 |
| Medir custo de instrução (tokens) | `tools/measure_tokens.py` | §2.12 |

Para TODOS os comandos `python -m helpers.*` abaixo vale: **PowerShell, CWD = `./engine`, executável `../.venv/Scripts/python.exe`**.

### 2.1 Rodar um ciclo completo do pipeline
- **Pré-condições:** sessão Claude Code em `A+ AGENTS`; suíte verde (§5.2); `.env` com `TAVILY_API_KEY` (a fase spec/sentinel usa busca web).
- **Comando/prompt:** `/pipeline` + descrição do projeto (novo) ou slug (existente).
- **O que esperar:** o orquestrador cria/lê `<slug>/pipeline-state.json`, spawna o subagente da fase, valida com `helpers._cycle_gate` e avança. Nas fases 1, 3 e 7 ele **PARA** (`awaiting_human`), apresenta o artefato e encerra o turno esperando seu GO textual.
- **Deu certo quando:** `pipeline-state.json` termina com `status=done`; artefatos por fase em `<slug>/History-<slug>/NN-Nome-<slug>/`; `progress-<slug>.md` com Feito/Falta/Bloqueios/Próximo passo.
- **Erro mais comum:** ciclo "parado" que na verdade está `awaiting_human` → dê o GO textual e peça `/pipeline resume`. Se `blocked`: leia `error_code` no estado (`VALIDATION_FAIL` = artefato inválido; `GATE_NOT_SATISFIED` = falta GO), corrija e retome.

### 2.2 Rodar só spec (ou só até o plano)
Não existe skill separada: use `/pipeline` normalmente e **simplesmente não dê o GO** no gate humano seguinte. O estado fica salvo (`awaiting_human`) sem custo adicional; o escopo/plano ficam em `<slug>/History-<slug>/01-...` e `03-...`. É o modo desenhado para "quero só o escopo hoje".
- **Erro comum:** achar que precisa abortar/limpar algo — não precisa; o default-deny já congela o ciclo.

### 2.3 Rodar só a execução (plano já aprovado)
- **Pré-condições:** `pipeline-state.json` na fase 3 aprovado (GO de execução dado) ou fase 4 `running`.
- **Comando:** `/pipeline resume` — o orquestrador lê progress + features + `git log` e continua da fase corrente.
- **Deu certo quando:** `implementation-log-<slug>.md` cresce 1 entrada por passo (gate G10) e ~1 commit por bloco aparece no `git log`.
- **Erro comum:** progress corrompido → o trilho acusa (`ProgressFormatError`) e cai no fallback git+features; não edite o progress à mão.

### 2.4 Revisar código/artefato pontual (sem avançar o ciclo)
- **Comando:** `/review` + o que auditar (paths/artefatos).
- **Saída:** dimensões A–F pontuadas (pesos de `docs/scoring-engine.md`), correções cirúrgicas do que é seguro corrigir, recomendação STOP/GO. **Não** toca `pipeline-state.json`.
- **Erro comum:** usar `/review` esperando avançar a fase 6 do ciclo — para isso a review deve rodar DENTRO do `/pipeline`.

### 2.5 Auditoria de segurança / threat model avulsa
- **Comando (prompt):** "Spawne o subagente `verify-security` para auditar `<path>` contra os RS do threat model `<path>`" — ou o subagente `threat` para modelar ameaças de algo novo. Ambos existem em `.claude/agents/` e funcionam fora do ciclo.
- **O que esperar:** verify-security roda `bandit -r . -f json` e `pip-audit` + varredura de segredos (`SECRET_REGEXES`) e produz veredito por RS com evidência arquivo:linha; score `0.60×RS + 0.40×varredura`, gate < 6.0.
- **Erro comum:** interpretar exit 1 do bandit como falha de execução — exit 1 = "achou issues" (resultado válido); exit 2 = auditoria quebrada (re-rodar).

### 2.6 Retrospectiva / fechar ciclo
- **Onde:** fase 7 do `/pipeline` (é o 3º gate humano). A retrospective faz curadoria de memória, sunset, carry-overs → `DEBT.md`, score do processo e a tag de release; emite `emit_terminal()`.
- **Deu certo quando:** gate da fase 7 exit 0, `status=done`, e — se o passe de curadoria foi exigido — `_curation_gate` EXIT 0.
- **Erro comum:** GO genérico ("ok, fecha") com CAs pendentes → o gate exige `passes=true` em 100% dos CAs OU desvio documentado citando TODOS os ids pendentes.

### 2.7 Observabilidade / ler o safelog
- **Comando:** `..\.venv\Scripts\python.exe -m helpers.slo_report --report-only`
- **O que esperar (verificado 12/07):** p50/p95/p99 de latência, failure-rate, telemetry-completeness, custo USD por agente/ciclo, SLI de memória applied/surfaced e tendência. **Os SLOs vão aparecer VIOLADOS (failure-rate ~29%, completeness ~18%) — é a linha de base histórica declarada, não um incêndio**: o grosso vem de gates de teste mordendo e de poluição da suíte (~8 entradas por rodada de pytest — ACH-03). Exit 0 por design no `--report-only`.
- **Erro comum:** reagir à violação como falha real de pipeline. O alarme que MORDE é outro: o teste negativo `tests/test_slo_report.py` (gate 7/9 do CI).

### 2.8 Atualizar docs de produto (README/CHANGELOG/release-notes)
- **Comando (prompt):** invocar a skill `docs` ("use a skill docs para gerar a documentação do ciclo `<slug>`").
- **Regras vivas:** docs LEEM o implementation-log e nunca escrevem nele (SSOT invertida); guard executável levanta `PermissionError` em qualquer escrita sob `ADRs/`; wikilinks de ADR em prosa sempre em backtick.
- **Deu certo quando:** `DocsReportSchema` validado em `phase_dir(slug, "09-docs")` e `_validate_wikilinks --scope=new` EXIT 0.

### 2.9 Sentinel (cadência de saúde/atualidade)
- **Comando (prompt):** invocar a skill `sentinel` ("rode a skill sentinel para auditoria de cadência").
- **O que esperar:** inventário → [pesquisa web ∥ gap-analysis] → score Dim 2.7 (pesos canônicos em `engine/scoring.py`, espelho de `docs/scoring-engine.md`); relatório em `phase_dir(slug, "10-sentinel")` + atualização de `engine/helpers/sentinel-memory/` (gap-log é a trilha de auditoria VIVA — não apagar).
- **Quando usar:** periodicamente (o `_DASHBOARD.md` considera cadência atrasada com gap-log > 14 dias), não como fase do ciclo.
- **Pré-condição:** `TAVILY_API_KEY` no `.env` (sem ela cai em DuckDuckGo com warning).

### 2.10 Validar antes de commit/tag
Ver Playbook 2 (§3.2). Resumo: suíte (1265/21/4) → wikilinks `--scope=new` EXIT 0 → CI local 9/9.
- **Erro comum:** rodar pytest da raiz do repo (a suíte SÓ funciona com CWD=`engine/`) ou com o venv de outro projeto (ex.: Camarada) — sintomas: `ModuleNotFoundError` ou contagens diferentes do piso.

### 2.11 Curadoria de memória
Ver Playbook 5 (§3.5). Gatilho típico: fase 7 bloqueou por backlog não-triado, ou você quer limpar quarentenas/decay fora de ciclo.

### 2.12 Medir custo de instrução (tokens)
- **Comando (da raiz do repo):** `.venv\Scripts\python.exe tools\measure_tokens.py --manifest tools\token-manifests\v6.json`
- **Saída verificada (12/07):** `corpus-completo-v6: 19632 tokens` / `tipico-greenfield-v6: 20906 tokens` (meta ≤35K). Use `--out docs/token-budget-X.md` para gravar. Arquivo do manifest inexistente = exit 2.

---

## 3. Playbooks passo a passo

### Playbook 1 — Ciclo completo do zero (o fluxo nº 1)

1. **Pré-flight (1 min):**
   ```powershell
   cd "./engine"
   ..\.venv\Scripts\python.exe -m pytest -c pytest.ini ..\tests -q
   ```
   Esperado: `1265 passed, 21 skipped, 4 deselected` (~36 s). Se divergir, PARE — o piso só muda com GO registrado em gate (CHANGELOG).
2. **Confirme o `.env`:** existe em `./.env` com `TAVILY_API_KEY` (obrigatório para busca web; `ANTHROPIC_API_KEY` é opcional — sem ela as evals rodam em modo local $0).
3. **Dispare:** na sessão do Claude Code (CWD no repo), digite `/pipeline` e descreva o projeto. Responda às perguntas da fase spec (máx. 10 por mensagem; o gate de profundidade exige ≥3 alternativas por lentes distintas — consentir "tá ótimo" não basta).
4. **Gate humano 1 (escopo):** o orquestrador apresenta `escopo-<slug>.md` e para. Leia e responda com GO textual explícito (ex.: "GO — aprovo o escopo"). Silêncio = STOP.
5. **Fases 2–3 automáticas** → **Gate humano 2 (execução):** revise `00-INDEX.md` do plano; GO textual.
6. **Fases 4–6 automáticas:** executor implementa bloco a bloco (1 entrada de log por passo — G10; ~1 commit por bloco), verify roda em paralelo (testes ∥ segurança; score de segurança < 6.0 BLOQUEIA), review pontua A–F e recomenda STOP/GO.
7. **Gate humano 3 (encerramento):** retrospective apresenta o fechamento. GO só destrava com 100% dos CAs `passes=true` ou desvio citando todos os ids pendentes.
8. **Verifique o resultado:**
   ```powershell
   Get-Content "./<slug>\pipeline-state.json"   # "status": "done"
   ```
   Artefatos por fase em `<slug>\History-<slug>\`; rode o Playbook 2 antes de taguear.

*Sessão caiu no meio? `/pipeline resume` — retomada pela tríade progress + features + git log.*
*(Duração/custo de um ciclo real: horas de parede + custo LLM da sessão — depende do produto; **[NÃO VERIFICADO]** neste levantamento, nenhum ciclo novo foi executado hoje.)*

### Playbook 2 — Validação completa antes de commit/tag

```powershell
# 1. Suíte (piso 1265/21/4, cov real ~91%; gate exige 60%)
cd "./engine"
..\.venv\Scripts\python.exe -m pytest -c pytest.ini ..\tests -q

# 2. Wikilinks de artefatos novos (EXIT 0 obrigatório)
..\.venv\Scripts\python.exe -m helpers._validate_wikilinks --scope=new

# 3. Gate completo — espelha .github/workflows/ci.yml (não há remote; ISTO é a CI)
cd "./"
powershell -ExecutionPolicy Bypass -File tools\ci-local.ps1
```
Esperado no passo 3 (verificado 12/07): os 9 gates na ordem — [1] suíte R-01 · [2] G-a canonização de ADR · [3] zero-poluição · [4] wikilinks `--scope=new` · [5] G-b lint bare-ADR · [6] paths self-contained · [7] gate SLO (teste negativo que MORDE) · [8] SLO report `--report-only` (imprime a violação de base, exit 0 por design) · [9] suíte apoio-c3 (42 passed) — fechando com **`CI LOCAL: VERDE -- 9/9 gates OK.`** Duração total: poucos minutos.
**Nunca** encadeie `_validate_wikilinks --all` num comando composto: exit 1 by-design (estoque legado); rode isolado só como informativo.

### Playbook 3 — Retomar ciclo interrompido ou bloqueado

1. `/pipeline resume` na sessão.
2. O orquestrador decide pelo `status` do `pipeline-state.json`:
   - `running` → continua o loop da fase corrente.
   - `awaiting_human` → reapresenta o artefato do gate; você dá o GO textual e ele re-roda o gate com `--approval`.
   - `blocked` → leia o diagnóstico. Manualmente, o gate pode ser re-executado assim:
     ```powershell
     cd "./engine"
     ..\.venv\Scripts\python.exe -m helpers._cycle_gate --project-dir "./<slug>" --phase <N> --artifact <nome>=<caminho> --approval "<GO textual>"
     ```
     Exit 0 = passou/avançou · exit 3 = BLOQUEADO (ler `error_code` + diagnóstico; corrigir e re-rodar) · exit 2 = uso inválido. Na fase 5 são DOIS artefatos (`--artifact test=... --artifact security=...`); faltar um lado = `VALIDATION_FAIL`.
   - `done` → nada a retomar.
3. Idempotência garantida: re-rodar o gate é seguro (função pura sobre os artefatos).

### Playbook 4 — Revisão ad-hoc + auditoria de cadência

1. **Revisão pontual:** `/review` + paths. Leia a Priority Queue (`(Sev × Blast) ÷ Esforço`), aceite/rejeite os fixes propostos; o veredito STOP/GO é consultivo aqui.
2. **Cadência (mensal/quinzenal):** invoque a skill `sentinel`. Compare com o audit anterior via `engine/helpers/sentinel-memory/gap-log.md`. Priorize recomendações movendo-as para `memory/agent-improvement-backlog.md` (entradas hash-guarded — sempre via `memory_writer`, nunca edição in-place).
3. **Leitura de custo/saúde:** `slo_report --report-only` (§2.7) fecha o tripé.

### Playbook 5 — Passe de curadoria de memória

(Procedimento canônico com comandos em `docs/memoria-apis.md`; resumo operacional:)
```powershell
cd "./engine"
# 1. Tabela de triagem (read-only, exit 0)
..\.venv\Scripts\python.exe -m helpers._curation_gate --report --backlog ..\memory\agent-improvement-backlog.md --memoria ..\memory\patterns.md,..\memory\antipatterns.md,..\memory\workflows.md,..\memory\projetos.md --workflows ..\memory\workflows.md --version v6.2.0
# 2. Triagem STAGED: cada veredito vira delete/rehabilitate via memory_writer (justificativa obrigatória) ou edição de Status do backlog — nada commitado ainda
# 3. GO humano textual sobre a tabela item→veredito→justificativa (sem GO, nada encerra)
# 4. Commit DEDICADO (sem código misturado):
git add memory/ ; git commit -m "chore(memoria): passe de curadoria vX.Y.Z (GO registrado)"
# 5. Confirmar o gate:
..\.venv\Scripts\python.exe -m helpers._curation_gate --backlog ..\memory\agent-improvement-backlog.md --version v6.2.0   # exit 0 = satisfeito / exit 3 = pendências listadas
```
Rollback provado por teste: `git revert <commit>` restaura as entradas byte-idênticas (hash preservado).

---

## 4. Catálogo de skills e subagentes

### 4.1 Skills (`.claude/skills/`)

| Skill | Para quê | Quando usar / NÃO usar | Entrada → Saída |
|---|---|---|---|
| **`pipeline`** | Orquestrador determinístico das 7 fases; spawna subagente, valida gate, avança ou bloqueia; 3 gates humanos; estado retomável. | Usar para ciclo completo. NÃO usar para auditoria pontual (use `/review`). | Descrição/slug → artefatos por fase + `pipeline-state.json` + `progress-<slug>.md` |
| **`protocolos-aplus`** | SSOT dos protocolos (3 zonas, INJ-01..12, memória, roteamento, validação/handoff, banco de perguntas). | Carregada pelos subagentes sob demanda. O operador não a invoca diretamente. | — (referência normativa) |
| **`review`** (aparece como `A+ AGENTS:review`) | Auditoria ad-hoc: dimensões A–F + revisão cirúrgica; delega ao subagente `review`. | Usar para segunda opinião sem avançar o ciclo. NÃO usar para cumprir a fase 6. | Paths → score A–F + fixes + STOP/GO consultivo. Zero estado. |
| **`docs`** (opcional) | Docs de produto a partir das SSOTs (README/CHANGELOG/release-notes/diagramas). | Ao fechar ciclo/entrega. NUNCA para editar `ADRs/` (guard executável). | Impl-log/SSOTs → docs + `DocsReportSchema` em `phase_dir(slug,"09-docs")` |
| **`observability`** (opcional) | Prescreve instrumentação OTel/OSS por stack; anti-leak em 5 camadas. | Quando o ciclo precisar de instrumentação; skip justificado é legítimo se `context.md` declara fora de escopo. | Stack/context → esqueletos OSS + `ObservabilityReportSchema` |
| **`sentinel`** | Cadência: inventário → [web ∥ gap-analysis] → score Dim 2.7. | Auditoria recorrente de saúde/atualidade. NÃO é fase do ciclo. | Inventário/web → `SentinelReportSchema` + `sentinel-memory/` |

### 4.2 Subagentes (`.claude/agents/`) — o ciclo em 7 fases

Todos: `tools: Read, Write, Edit, Glob, Grep, Bash`, `model: inherit`, cap ≤300 linhas. A validação autoritativa é do orquestrador (gate), não do subagente.

| # | Subagente | Fase / papel | Saída (schema) | Gate |
|---|---|---|---|---|
| 1 | `spec` | Funde Brief+Brainstorm: passaporte + escopo em conversa de descoberta (Greenfield/Retro/Collision; fast-track condensado nunca pula o gate de profundidade) | `context-<slug>.md` (ContextSchema) + `escopo-<slug>.md` (EscopoSchema) | **HUMANO (escopo)** |
| 2 | `threat` | Modela ameaças → RS-XXX testáveis; Simplificado vs Completo por ≥2 fatores de risco {pii, auth, db} | `threat-model-report-<slug>.md` (ThreatModelSchema) | G02 executável |
| 3 | `plan` | Escopo+threat → plano executável (WBS, matriz RS↔ADR, gate de release); monolítico vs decomposto por tamanho MEDIDO (~8K tokens ou >6 blocos) | `00-INDEX.md` (PlanoIndexSchema) + sub-planos | **HUMANO (execução)** |
| 4 | `executor` | ÚNICO que escreve código de produto; bloco a bloco, 1 entrada de log por passo (G10); ~1 commit por bloco | código + `implementation-log-<slug>.md` (ImplementationLogSchema) | G04+G10 executáveis |
| 5a | `verify-test` | Escreve/roda a suíte do produto, afere cobertura vs critérios de aceite (piso default 60; documenta lacunas, não bloqueia) | TestReportSchema | fan-in |
| 5b | `verify-security` | bandit + pip-audit + segredos + veredito evidence-first por RS; score < 6.0 bloqueia | SecurityReportSchema | fan-in (exige 5a E 5b) |
| 6 | `review` | Funde Staff+Review: audita o ciclo, corrige o seguro, pontua A–F, recomenda STOP/GO | StaffReviewSchema + ReviewReportSchema | G06 executável |
| 7 | `retrospective` | TERMINAL: curadoria de memória, sunset, carry-overs → DEBT, score do processo, tag; `emit_terminal()` | `retrospective-<slug>.md` (RetrospectiveSchema) | **HUMANO (encerramento)** |

**Custo/duração:** suíte da engine ~36 s; CI local completo poucos minutos (medidos 12/07). Fases de ciclo: minutos a horas de sessão LLM cada, dependendo do produto — **[NÃO VERIFICADO]** (nenhum ciclo novo executado neste levantamento; o safelog registra apenas custo de instrução: USD 2,56 acumulados desde v5.3.0, ~70% na fase plan).

---

## 5. Toolchain de validação

### 5.1 O venv certo
**SEMPRE** `./.venv/Scripts/python.exe` (Python 3.12). O venv do Camarada ou global produz `ModuleNotFoundError`/números errados. Não há console-scripts instalados (`pyproject.toml` não declara `[project.scripts]`): tudo se invoca via `python -m helpers.*` com **CWD = `engine/`**.

### 5.2 Pisos vigentes (medidos em 2026-07-12, HEAD `d82cfda`)
- **Suíte da engine:** `1265 passed / 21 skipped / 4 deselected` — cobertura real **91,39%** (o gate do pytest exige só 60%). Os 21 skips são as evals #00–#12, que só rodam com `PIPELINE_EVAL_MODE=claude-code` OU `ANTHROPIC_API_KEY` — o relatório de skip é explícito no summary (nunca silencioso). Os 4 deselected são `@pytest.mark.perf`.
- **apoio-c3:** `42 passed` (suíte própria, stdlib pura).
- **CI local:** 9/9 gates VERDE (lista no Playbook 2).
- **Regra do piso:** a contagem só pode mudar atrelada a lote aprovado em gate (histórico no CHANGELOG). Contagem divergente sem GO = regressão.

### 5.3 Comandos (copiáveis)
```powershell
# Suíte completa
cd "./engine"
..\.venv\Scripts\python.exe -m pytest -c pytest.ini ..\tests -q

# Suíte do apoio-c3
cd "./apoio-c3"
..\.venv\Scripts\python.exe -m pytest tests -q

# Gate completo (9 passos)
cd "./"
powershell -ExecutionPolicy Bypass -File tools\ci-local.ps1

# Wikilinks (artefatos novos) — EXIT 0 obrigatório em release
cd "./engine"
..\.venv\Scripts\python.exe -m helpers._validate_wikilinks --scope=new

# Pre-commit opt-in (valida wikilinks staged) — instalar uma vez (Git Bash):
cp tools/git-hooks/pre-commit.sample .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
```

### 5.4 Antes de qualquer commit
Suíte verde + `--scope=new` EXIT 0. Antes de **tag**: CI local 9/9 + working tree limpo + CHANGELOG atualizado. Convenção: ~1 commit por bloco de execução; commit de curadoria de memória sempre DEDICADO.

### 5.5 `.env`
`TAVILY_API_KEY` obrigatório (busca web — Tavily Free 1000 queries/mês); `ANTHROPIC_API_KEY` opcional (sem ela, evals em modo local $0). Nunca versionar; só `.env.example` no git.

---

## 6. Antipadrões e armadilhas (os 10 que mais destroem resultado)

| # | Antipadrão | Sintoma | Conduta correta |
|---|---|---|---|
| 1 | **Rodar a suíte fora de `engine/` ou com venv errado** | `ModuleNotFoundError`, contagens estranhas | CWD=`engine/`, `..\.venv\Scripts\python.exe` (§5.1) |
| 2 | **Assumir proteção dos hooks numa sessão ANTIGA** | Nenhum bloqueio/telemetria acontece | O formato dos hooks foi corrigido em 12/07 e os scripts validados por execução direta (segredo ⇒ exit 2); o disparo pelo harness exige sessão (re)iniciada após a correção (§7.1) |
| 3 | **Confiar no manual antigo (v5.3.0/v5.4.0)** | Comandos com sintaxe que não existe (ex.: `_integrity --verify`); superfície de 13 agentes | Fonte de verdade: CLAUDE.md + CHANGELOG + ESTE manual (o README foi re-sincronizado à v6.2.0 em 12/07) |
| 4 | **GO genérico ou silêncio num gate humano** | `GATE_NOT_SATISFIED`, ciclo "travado" | GO textual explícito; no fechamento, citar TODOS os CAs pendentes se houver desvio |
| 5 | **Encadear `_validate_wikilinks --all` em comando composto** | Pipeline "falha" do nada | `--all` é exit 1 by-design (legados); use `--scope=new` como gate e `--all` só isolado |
| 6 | **Wikilink `[[...]]` em prosa sem backtick** | Gate G-b morde no CI (passos 4–5) | Em prosa, sempre inline-code; wikilink bare só em `ADRs/` e lente Obsidian |
| 7 | **Editar entrada de memória in-place (ou apagar linha do backlog)** | Quarentena por hash quebrado; reader pula a entrada | Escrita SÓ via `memory_writer` (append/`delete`/`rehabilitate` com justificativa); curadoria em commit dedicado |
| 8 | **Interpretar o SLO report como incêndio (ou ignorá-lo para sempre)** | failure-rate ~29% / completeness ~18% VIOLADOS a cada CI | É linha de base declarada (poluição de suíte + gates mordendo). O flip-to-enforcing tem dono e alvo (DEBT §8, v6.3.0) — não "consertar" no susto |
| 9 | **Mexer em pesos/fórmulas num lugar só** | `test_scoring_lockstep` vermelho | `engine/scoring.py` e `docs/scoring-engine.md` mudam no MESMO commit (e exigem ADR) |
| 10 | **Escrever sob `ADRs/` ou editar tabela gerada de docs à mão** | `PermissionError` do guard; `test_sequence_ssot` vermelho | ADRs são imutáveis pós-canonização; tabelas geradas editam-se na SSOT (`_docs_generator`) |

Menções honrosas: frontmatter com data futura (3ª ocorrência da família relógio — OBS-REV-04; o mecanismo `--clock-baseline` existe mas é opt-in); artefato de fase gravado na raiz do projeto em vez de `phase_dir` (gate zero-poluição morde); apagar `engine/sentinel-memory/` achando que é lixo (é trilha de auditoria viva — o órfão era o da RAIZ, já removido).

---

## 7. Limites conhecidos (o que NÃO funciona ainda)

1. **Hooks do harness: formato CORRIGIDO em 12/07, disparo em sessão real pendente de confirmação.** `.claude/settings.json` foi reescrito no schema válido (array aninhado `hooks[]` com `"type": "command"`) e a invocação passou a ser por caminho de arquivo com o python do venv (modo script dos helpers — independe de CWD). Os scripts foram validados por execução direta: payload com segredo ⇒ **exit 2** (bloqueio) com diagnóstico sanitizado; payload limpo ⇒ exit 0. *O que falta:* confirmar o disparo pelo harness numa sessão (re)iniciada após a correção — até lá, não assuma o guard ativo em sessões abertas antes de 12/07.
2. **Q6 — subagentes nativos nunca exercidos em ciclo real.** Os 3 ciclos v6 até aqui rodaram as fases em modo fallback (general-purpose com instruções por referência); as skills registraram nativamente a partir do meio do engine-v620, os subagentes não. O desenho está pronto; a prova amostral está pendente (dono: operador, alvo v6.3.0/1º ciclo de produto). *Implicação prática:* se o spawn nativo falhar num ciclo, o fallback por referência é o caminho provado.
3. **Gate de SLO é report-only sem critério de flip.** Violado por design (base histórica); quem morde é o teste negativo. Janela `--since` + critério objetivo de enforcing: DEBT §8 → v6.3.0.
4. **Poluição do safelog pela suíte** (~8 entradas por rodada de pytest — ACH-03) degrada as métricas agregadas; isolamento via conftest pendente (v6.3.0).
5. **6 CVEs medium no `.venv`** (urllib3/idna/pip/pytest) — ambiente, não produto; atualizar na janela de distribuição. Rotação da chave Tavily antes de distribuição pública também pendente (DEBT §1).
6. ~~README.md descrevia a v5.4.0~~ — **CORRIGIDO 12/07**: README re-sincronizado à v6.2.0 (superfície v6 + tabela v5 mantida como camada de leitura gerada pela SSOT).
7. ~~Referência de skill citava `_cycle_gate --slug`~~ — **CORRIGIDO 12/07** em `protocolos-aplus/references/validacao-handoff.md` (a CLI real é `--project-dir`; verificado via `--help`). Use sempre a forma do Playbook 3.
8. **Sem remote git** — CI é local (`ci-local.ps1`); CODEOWNERS/2-eyes é documental até existir remote. Extração de repo público exige limpar histórico (PII em commits antigos — DEBT §1).
9. **Evals semânticas dormem por default** (21 skips sem `PIPELINE_EVAL_MODE`/`ANTHROPIC_API_KEY`); recalibração com âncoras HUMANAS é opcional futura (a cega intra-família foi feita, 8/8, com ressalva epistêmica).
10. **Memória é cross-projeto e commita na trilha da engine** (Camarada/Slides gravam em `memory/` daqui) — acoplamento conhecido da auditoria 2026-07; conviver até decisão de separação.

---

## 8. Glossário mínimo

| Termo | Significado |
|---|---|
| **Ciclo v6** | As 7 fases spec→threat→plan→execute→verify→review→retrospective sob `/pipeline`. |
| **Gate executável** | `helpers._cycle_gate`: valida o artefato da fase contra o schema Pydantic; exit 0 avança, exit 3 bloqueia. |
| **Gate humano / GO textual** | Fases 1, 3 e 7: só aprovação textual explícita destrava (`--approval`). Silêncio = STOP (default-deny). |
| **G10** | Gate de processo do executor: 1 entrada de log verificável por passo, nunca em lote. |
| **RS-XXX** | Requisito de segurança testável, nascido no threat model, auditado no verify-security. |
| **CA-NN** | Critério de aceite rastreado em `features-<slug>.json`; muta SÓ via `helpers.feature_state toggle`. |
| **phase_dir** | Destino roteado dos artefatos: `<slug>/History-<slug>/NN-Nome-<slug>/`. Nada de artefato de fase na raiz. |
| **SafeLog** | `engine/safelog.jsonl` — telemetria JSONL cross-projeto, append-only, anti-leak (payload proibido). |
| **SSOT** | Fonte única de verdade. "SSOT invertida": docs LEEM o implementation-log, nunca o contrário. |
| **Quarentena (memória)** | Entrada com hash quebrado/INJ suspeito: o reader a pula até `rehabilitate` com re-scan limpo. |
| **Curadoria** | Passe que zera o backlog de memória (aplicado/DEBT/deletado) com GO humano e commit dedicado. |
| **Sunset** | Revisão por ciclo das regras RS-*/R-* do catálogo (renovar/aposentar/reescrever). |
| **Carry-over** | Pendência transferida com dono + ciclo-alvo, registrada em `DEBT.md`. |
| **Skill / subagente** | Skill = comando/pacote de instruções (`.claude/skills/`); subagente = agente nativo spawnável (`.claude/agents/`). |

---

## Apêndice — Registro de verificação

**Data:** 2026-07-12 · **Repo:** `<workspace>/A+ AGENTS`, tag `v6.2.0`, HEAD `d82cfda`, working tree limpo, `pyproject.toml` `version = "6.2.0"`.

**Verificado por EXECUÇÃO (12/07):** suíte da engine (1265/21/4, cov 91,39%, 36 s) · suíte apoio-c3 (42 passed) · `ci-local.ps1` (9/9 VERDE) · `_validate_wikilinks --scope=new` (EXIT 0, 227 wikilinks, 0 broken) · `slo_report --report-only` (números citados) · `measure_tokens.py` manifests v6 (19632/20906 tokens) · `--help` reais de `_cycle_gate`, `_curation_gate`, `memory_reader`, `memory_writer`, `_integrity` · `prompt_lint` (roda; reporta 7 erros/63 avisos, majoritariamente sobre o texto v5 congelado).

**Verificado por LEITURA de código/config:** os 6 SKILL.md + 6 references · os 8 subagentes · `settings.json` (hooks) · `engine/config.py` / `scoring.py` / `schemas/` / `helpers/` · `tools/` · `pyproject.toml` · DEBT.md/CHANGELOG cruzados com o código.

**[NÃO VERIFICADO] (e por quê):** execução ao vivo de um ciclo `/pipeline` completo e do spawn nativo dos subagentes (exigiria rodar um ciclo real — Q6 segue aberto); disparo dos hooks PELO HARNESS numa sessão nova (formato corrigido e scripts validados por execução direta em 12/07; falta a sessão reiniciada); evals com `PIPELINE_EVAL_MODE`/API key (custo/quota); `web_search --query` ao vivo (preserva quota Tavily); durações/custos de fases de ciclo (sem ciclo novo executado).

**Correções aplicadas em 2026-07-12 (pós-levantamento, suíte 1265/21/4 + CI 9/9 re-validados):** (1) hooks de `.claude/settings.json` reescritos no schema válido do harness com invocação por caminho de arquivo (+ `settings.json.example` espelhado); (2) `protocolos-aplus/references/validacao-handoff.md` corrigido para a CLI real do `_cycle_gate`; (3) README re-sincronizado à v6.2.0; (4) `docs/onboarding-smoke.md` com o piso atual; (5) CLI do `prompt_lint` baseline-aware (exit 0 sem drift NOVO; `--all` = modo estrito) — baseline de prefixos efêmeros encolhido 9→2 (burn-down do README).
