# ADR-021 — Claude Code como harness primário oficial da Pipeline A+

**Status**: Aceito em 2026-05-15 (canonização v4.1.0-harness-migration)
**Bloco de origem**: Pipeline A+ Pós-v4 / Block 02 (`plano-implementacao-pipeline-a-plus-pos-v4/02-harness-migration-claude-code.md`)
**Manifesto-fonte**: `plano-implementacao-pipeline-a-plus-pos-v4/00-INDEX.md` §13 (ADR-021)
**Substitui**: declaração canônica anterior em `README.md:55-82` (Pipeline A+ v3.1.0) — VS Code Copilot Agent Mode como primário.

---

## Contexto

Pipeline A+ v3.1.0 declarou explicitamente **VS Code Copilot Agent Mode** (Claude Sonnet 4 / Opus 4.x) como harness target oficial em `README.md:55-82`, resolvendo GAP-NEW-014. Claude Code (CLI/IDE) figurava como **alternativa suportada** com spawn nativo via SDK; Task/Agent spawn era capability **OPCIONAL** com fallback automático para modo COPILABLE.

Esta arquitetura tinha 3 limitações estruturais materializadas no Sentinel Audit #4 (2026-04-27):

1. **Modo PARALELO do `#03-Plan-Agent` nunca era usado real** — sempre caía em modo COPILABLE (sem spawn nativo no Copilot puro). Cap de paralelização perdido.
2. **MCP servers ficavam diferidos para v6.0+** (GAP-NEW-005) — Copilot Agent Mode não suporta MCP servers nativamente.
3. **`auto_handoff mode=auto` (ADR-013)** precisava de fallback manual ao invés de hook automático pós-execução via `settings.json`.

Além disso, Claude Code (CLI/IDE) Anthropic oferece:
- Spawn nativo via Task/Agent tool (paralelização real)
- Hooks `settings.json` pós-execução (auto_handoff automatizável)
- MCP servers opcionais (extensibilidade futura)
- `/skill` mechanism (skills customizadas)
- Modo de eval `PIPELINE_EVAL_MODE=claude-code-local` zero-cost já cabeado em `tests/agents/_anthropic_client.py:52-65`

---

## Decisão

**Inverter a hierarquia canônica do harness primário oficial da Pipeline A+.**

**Claude Code (CLI/IDE)** passa a ser harness primário declarado. Capabilities **Task** e **Agent** (spawn nativo de subagente) são **PROMOVIDAS de OPCIONAL para EXIGIDA**. Modo PARALELO vira **DEFAULT** no `#03-Plan-Agent`.

**VS Code Copilot Agent Mode** e **Claude Desktop+MCP** seguem suportados como **alternativas de fallback com degradação graciosa documentada** — R-01 respeitado (mudança aditiva, não substitutiva).

### Capabilities EXIGIDAS (sem elas, agentes da Pipeline não executam corretamente)

- `Read` (read_file) — leitura de artefatos do projeto
- `Edit` (replace_string_in_file) — edição cirúrgica de arquivos existentes
- `Write` (create_file) — criação de novos artefatos
- `Glob` + `Bash` (list_dir) — descoberta de estrutura de pastas
- `Bash` (run_in_terminal com **lista de args**, nunca string shell — RS-009)
- **`Task` / `Agent` (spawn nativo de subagente)** — PROMOVIDA DE OPCIONAL PARA EXIGIDA em v4.1.0 — usada pelo `#03-Plan-Agent` em modo PARALELO (default) e pelo `#04-Executor-Agent` em spawn de sub-executores
- `Grep` — busca por padrões em codebase

### Capabilities recomendadas (não-bloqueantes)

- MCP servers (Model Context Protocol — promovido para viável em v5.0.0)
- `settings.json` hooks pós-execução (viabiliza `auto_handoff.emit` automatizado)
- `/skill` invocação (skills customizadas)
- Eval mode `claude-code-local` (default zero-cost para 16/16 eval suites)

### Alternativas suportadas em fallback documentado

1. **VS Code Copilot Agent Mode** (Claude Sonnet 4 / Opus 4.x) — sem spawn nativo: `#03-Plan-Agent` cai em modo COPILABLE (emite prompts autocontidos para usuário colar em sessões novas). Resto da Pipeline funcional.
2. **Claude Desktop App com MCP servers** — capabilities equivalentes; spawn opcional via MCP.
3. **Anthropic Agent SDK** — full-feature programático.

### Não-suportados oficialmente em v4.1.0

- Modo Chat puro (sem ferramentas de arquivo) — alguns agentes têm fallback documentado, outros bloqueiam.
- Agents sem `Bash` (helpers Python ficam inacessíveis — memory_reader/writer e safelog não rodam).

---

## Alternativas consideradas

| ID | Alternativa | Vantagem | Rejeição |
|---|---|---|---|
| A1 | Manter Copilot primário, promover Task/Agent a OPCIONAL+RECOMENDADA | Backward-compat literal | Não desbloqueia (a)(d)(e) — paralelização real, MCP em v5.0.0, hooks automatizados |
| A2 | Migrar para Anthropic Agent SDK puro como primário | API estável e programática | Requer redesign de helpers Python e exclui usuários de CLI/IDE; workspace não roda SDK direto — usuário roda em IDE/CLI |
| A3 | Sem harness oficial (multi-harness equal) | Flexibilidade máxima | Sem doc canônico, eval suites + testes podem divergir; Audit recomenda oficialização |
| **A4** | **Claude Code (CLI/IDE) primário, Copilot/Desktop+MCP/SDK fallback** | **Desbloqueia 5 co-benefícios** (a..e) com R-01 preservado | **✅ ACEITO** |

---

## Consequências (matriz de impacto de co-benefícios)

| ID | Co-benefício | Bloco/ADR afetado | Estado pós-v4.1.0 |
|---|---|---|---|
| **(a)** | `auto_handoff mode=auto` vira default real | ADR-013 / Block 05 (Pipeline A+ Pós-v4) | Pronto para ativar em Block 05 |
| **(b)** | Sub-agentes `#03-Plan-Agent` paralelizam nativamente | Regra Inviolável #11 / `03-Plan-Agent.md` cláusula de spawn detection | **Ativado em Block 02 / P2.2** |
| **(c)** | Eval suites em `claude-code-local` por default | ADR-010 / 16 suites em `tests/agents/` | **Confirmado em Block 02 / P2.6** |
| **(d)** | MCP servers viáveis em v5.0.0 | V07 / Block 10 (Pipeline A+ Pós-v4) / GAP-NEW-005 | Promovido de v6.0+ → v5.0.0 |
| **(e)** | Hooks pós-execução via `settings.json` | ADR-013 + Block 05 | Viabilizado |

### Consequências positivas

- Spawn nativo Task/Agent destrava modo PARALELO real (3-5× speedup esperado em sub-planos paralelizáveis).
- Modo eval `claude-code-local` mantém custo $0 (gate ADR-010 ≥90% verde).
- MCP servers viáveis em v5.0.0 alimenta evolução incremental (GAP-NEW-005 fechado).
- Hooks `settings.json` permitem `auto_handoff.emit` pós-cada-agente automatizado (ADR-013 com mode=auto default real).
- Operadores em Copilot puro continuam funcionais via fallback documentado (R-01 preservado).

### Consequências negativas

- 51 ocorrências de "Copilot" editadas em 15 arquivos canônicos vivos — risco de deixar referências em contextos não-fallback (mitigado por grep verification gate G1 ≤10 matches todos em fallback).
- Quem opera só em Copilot puro precisa entender que está em modo fallback (documentado em `POST-RELEASE-NOTES-v4.1.0.md` "Caso 1").
- Namespace ADR-022 conflitante com Sentinel v1.3.0 (que canonizou ADR-022 para `_search_engines.py`) — funcionalmente sem conflito (namespaces distintos), documentado em release notes.

---

## Referências cruzadas

- **ADR-010** (eval suites ≥90% pass + adversarial passing) — preservado, modo `claude-code-local` confirmado em smoke 2.6.
- **ADR-011** (HandoffSchema canônico) — Block 05 da Pipeline A+ Pós-v4 (consome co-benefício a/e).
- **ADR-013** (auto_handoff PIPELINE_HANDOFF_MODE) — Block 05 (consome co-benefício a).
- **ADR-022** (.env workspace-of-agents) — Block 01 (pré-requisito; namespace conflitante com Sentinel v1.3.0 ADR-022, contexto distinto).
- **ADR-009** (sub-agentes split) — pattern já canônico, paralelização agora real.
- **GAP-NEW-005** (MCP servers) — promovido de v6.0+ para v5.0.0.
- **GAP-NEW-014** (declaração de harness) — re-resolvido com hierarquia invertida.
- **R-01** (mudança aditiva, não substitutiva) — preservado: fallback Copilot mantido.
- **R-05** (16/16 eval suites preservadas) — preservado: smoke 2.6 sub-check (3).

---

## Critério de revisão

Reavaliar esta ADR quando:

1. O workspace migrar de harness primário novamente (campo `invocation_mode` do HandoffSchema pode precisar de novo valor Literal).
2. OpenAI Agents SDK ou Google ADK ganhar paridade em capabilities específicas (Task spawn nativo + MCP servers + hooks pós-execução).
3. Audit Sentinel ≥ #6 indicar que a hierarquia adotada não está sendo respeitada na prática (ex: matches "Copilot" excessivos em contexto não-fallback em arquivos canônicos vivos).
4. Quebra de backward-compat real for detectada (operador em Copilot puro reportando funcionalidade regredida — viola R-01).

---

## Evidências de canonização (Block 02 — 2026-05-15)

- **README.md seção "Harness Target Oficial"** reescrita (linhas 77-127 pós-edição) com Claude Code primário + 4 alternativas fallback + 5 co-benefícios documentados.
- **`03-Plan-Agent.md`** com modo PARALELO declarado DEFAULT (linha 79) + nota ADR-021 no topo + cláusula de spawn detection com hierarquia invertida.
- **`04-Executor-Agent.md`** com bloco "VERIFICAÇÃO DE MODO AGENTE" pré-flight preservado e hierarquia canônica atualizada (Claude Code primeiro).
- 8 agentes restantes (00, 02, 05, 06, 07, 08, 09, 10) atualizados — declarações canônicas trocadas, fallback Copilot mantido onde aplicável.
- **CHANGELOG.md** entry `[v4.1.0-harness-migration]` no topo.
- **POST-RELEASE-NOTES-v4.1.0.md** NOVO com 3 casos de migração + 5 co-benefícios documentados.
- **CONTRIBUTING.md** com seção "Harness primário (ADR-021 — v4.1.0)" nova.
- **Gate G1** (grep "VS Code Copilot Agent Mode" em canônicos vivos): 8 matches todos em contexto fallback documentado (≤10 ✅).
- **Gate R-05** (16/16 eval suites): 85/85 passed em modo `claude-code` (confirmado em smoke 2.6).
