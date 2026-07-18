# ADR-015 — 12 gates humanos inegociáveis (§13.5 do Audit #4) — auto_handoff dispara apenas APÓS confirmação

**Status**: Aceito em 2026-05-15 (canonização v4.1.1-validate-handoff-coverage)
**Bloco de origem**: Pipeline A+ Pós-v4 / Block 03 (`plano-implementacao-pipeline-a-plus-pos-v4/03-validate-handoff-coverage-v4-1-1.md`)
**Manifesto-fonte**: `plano-implementacao-pipeline-a-plus-pos-v4/00-INDEX.md` §13 (ADR-015) + §13.5 (lista canônica dos 12 gates)
**Consumido por**: Block 05 (HandoffSchema — campo `decision_log[].gate_humano`) + Block 06 (auto_handoff `mode=auto` respeita gates) + Block 07 (rollout em agentes preserva confirmações textuais antes de `emit()`).

---

## Contexto

Pipeline A+ v3.1.x cresceu até suportar `auto_handoff.emit(...)` (ADR-013) que pode invocar o próximo agente automaticamente. A pressão natural é "automatizar tudo" — mas o Sentinel Audit #4 §13.5 (2026-04-27) catalogou **12 gates interativos canônicos** que existem por design (R-INV explícitos das Regras Invioláveis de cada agente) e que NUNCA podem ser substituídos por confirmação implícita do helper.

A lista canônica dos 12 gates (origem: Audit #4 §13.5 + Fichas dos agentes):

| # | Agente | Gate                                                                                  | R-INV |
|---|--------|---------------------------------------------------------------------------------------|-------|
| 1 | #00-Brief | 10 perguntas de captura ANTES de salvar `context-[slug].md`                          | R-INV-00-01 |
| 2 | #01a-captura | 5 perguntas exaustivas + gate textual ANTES do hand-off para #01b                  | R-INV-01a-01 |
| 3 | #01b-deep-dive | Gate por dimensão (6 dimensões × ~7 perguntas) ANTES de avançar                  | R-INV-01b-01 |
| 4 | #01c-pesquisa | Confirmação de cross-ref ANTES de incluir em `escopo-[slug].md`                   | R-INV-01c-01 |
| 5 | #01d-refinamento | `gate_satisfacao_extrema=True` em TODOS os items ANTES de fechar Fase 1        | R-INV-01d-01 |
| 6 | #01e-entregavel | Ratificação humana do escopo unificado ANTES do save                            | R-INV-01e-01 |
| 7 | #03-Plan | Ratificação dos ADRs propostos pelo humano ANTES do save do `00-INDEX.md`              | R-INV-03-01 |
| 8 | #04-Executor | Confirmação por passo (HÍBRIDO POLISH-DRIVEN) ANTES da edição em arquivo crítico   | R-INV-04-01 |
| 9 | #05-Test | Ratificação dos gates de teste ANTES de fechar `## Testes` no implementation-log       | R-INV-05-01 |
| 10 | #06-Security | Ratificação dos RS críticos ANTES de fechar `security-audit-report-[slug].md`      | R-INV-06-01 |
| 11 | #08-Staff | Confirmação de score ANTES de fechar `relatorio-staff-[slug].md`                     | R-INV-07-01 |
| 12 | #12-Retrospective | Ratificação dos antipatterns + lições ANTES de atualizar memória estruturadamente | R-INV-08-01 |

Sem este ADR explícito, `auto_handoff.emit()` em modo `auto` poderia ser interpretado como "salta os gates textuais e invoca o próximo agente imediatamente". Isso violaria R-03 (humano-no-loop), R-INV canônicos e OWASP Agentic ASI03 (Delegated Privilege).

---

## Decisão

**`auto_handoff.emit()` respeita os 12 gates: o helper NÃO substitui as fases interativas — dispara APENAS após a fase do agente ter completado canonicamente.**

Cada agente continua emitindo seus gates textuais no chat **ANTES** de chamar `emit()`. Apenas após a confirmação humana (ratificação de ADR, salvamento de artefato, ratificação de gate) o `emit()` é invocado.

### Comportamento operacional

- **Sequência por agente (canônica):**
  1. Agente executa fase canônica (saídas + perguntas + cross-ref).
  2. Agente emite o gate textual (ex: "Confirma que quer salvar `context-[slug].md`?" / "Ratifica os 12 ADRs propostos?").
  3. Humano responde **explicitamente** (sim/não, ou ajustes específicos).
  4. Agente salva o artefato canônico **se e somente se** a resposta foi positiva.
  5. **Após o save bem-sucedido**, agente invoca `auto_handoff.emit(...)`.
  6. Helper grava `safelog.jsonl` entry com `decision_log[].gate_humano=True` para a decisão ratificada.

### Sinalização no `HandoffSchema` (Block 05)

- `decision_log[i].gate_humano: bool` — `True` quando a decisão foi ratificada interativamente; `False` para decisões automáticas (ex: validate_artifact pass).
- `metadata.gates_passados: list[str]` — IDs canônicos dos gates (1..12) que esta fase atravessou.
- `metadata.invocation_mode: Literal["auto", "manual", "fallback"]` — `auto` é permitido **apenas** quando todos os gates aplicáveis tiverem `gate_humano=True`.

---

## Alternativas consideradas

| ID | Alternativa | Vantagem | Rejeição |
|---|---|---|---|
| A1 | Automatizar TUDO (zero gate humano) | Velocidade máxima ponta-a-ponta | Viola R-03 + Regras Invioláveis canônicas + ASI03; usuário perde controle de ratificações críticas; bug em prompt do agente pode cascatear silenciosamente |
| A2 | Automatizar gates configuráveis via env var (`PIPELINE_SKIP_GATES`) | Flexibilidade para usuário avançado | Cria caminho para shortcuts perigosos (operador "esquece" que setou); melhor manter inegociável e exigir patch explícito do agente caso queira remover gate |
| A3 | Lista de gates por projeto (cada projeto define seus) | Customização | Quebra uniformidade entre projetos; Audit reportaria divergência estrutural; perda do dashboard Sentinel comparativo |
| **A4** | **12 gates fixos canônicos, sem opção de pular** | **Conformidade R-03 + ASI03 + Audit alignment** | **✅ ACEITO** |

---

## Consequências

### Positivas

- **Humano permanece no loop em decisões críticas** — não há caminho técnico para `auto_handoff` cascatear sem ratificação.
- **Bug de auto-handoff não pode propagar dados corrompidos** sem que um humano tenha confirmado o save.
- **Conformidade com OWASP Agentic Top 10 — ASI03 (Delegated Privilege)**: o helper recebe apenas privilégio post-ratificação.
- **Audit Sentinel** consegue medir `gate_humano` rate por projeto (esperado: ≈ 100% dos saves canônicos).
- **Diferencial competitivo da Pipeline A+** vs frameworks "autopilot" que sacrificam ratificação por velocidade.

### Negativas

- **12 gates × 5 projetos/ano = ~60 confirmações humanas/ano** — overhead que define excelência operacional vs autopilot perigoso.
- Operadores apressados podem ficar frustrados com a cadência — mitigado por mensagens de gate concisas e contextualizadas.
- Cada novo agente que entrar na Pipeline precisa ser auditado contra esta lista para identificar seu(s) gate(s) interativo(s).

---

## Referências cruzadas

- **ADR-011** (HandoffSchema canônico) — base estrutural; `decision_log[].gate_humano` é campo necessário.
- **ADR-013** (`auto_handoff PIPELINE_HANDOFF_MODE`) — `mode=auto` agora condicionalmente seguro pela presença de `gate_humano=True`.
- **ADR-014** (token budget 2500) — `decision_log` cap 20 entries pode forçar resumir gates múltiplos em uma única entry consolidada.
- **ADR-018** (template canônico vs alternativo) — agentes com gate alternativo estrutural (01a..01d) também respeitam seus gates específicos.
- **R-03** (humano-no-loop) — esta ADR é a operacionalização técnica de R-03 no helper.
- **R-INV canônicos** dos 12 agentes — lista fonte canônica.
- **OWASP Agentic Top 10 — ASI03 Delegated Privilege** — risco mitigado.
- **OWASP Agentic Top 10 — ASI06 Excessive Agency** — risco mitigado (helper sem privilégio implícito).

---

## Critério de revisão

**Lista é fixa e inegociável** — só revisar via novo ADR explícito documentando:

1. Qual gate específico (1..12) está sendo alterado;
2. Por que (gap operacional concreto, não preferência);
3. Com qual mitigação alternativa (ex: dashboard pós-fato com revisão semanal);
4. Aprovação humana explícita do operador principal (<operador>).

Reavaliar a estrutura geral apenas se:

- **Audit Sentinel ≥ #6** demonstrar que ≥ 1 gate consistente nunca falha (rate 100% por > 6 meses) → candidato a "default automatizável com flag inversa" (mantendo lista canônica).
- **MCP servers ou skills customizadas** permitirem expressar gates de forma declarativa (Block 10+) — reescrever a lista em formato YAML canônico.
- **Quebra de R-INV detectada** em qualquer agente após v4.1.x — disparar revisão geral.

---

## Evidências de canonização (Block 03 — 2026-05-15)

- **Manifesto-fonte**: `plano-implementacao-pipeline-a-plus-pos-v4/00-INDEX.md` §13 (ADR-015 linhas 219-250) + §13.5 (lista canônica dos 12 gates literais).
- **Bloco de aplicação real**: Block 05 (`05-handoff-schema-v4-2-0.md`) implementa `DecisionEntry.gate_humano: bool` no `HandoffSchema`.
- **Block 06** (auto_handoff helper) consome este ADR — `emit()` valida que `metadata.gates_passados` contém os IDs aplicáveis ao agente origem antes de aceitar invocação automática.
- **Gate G6** do Block 03 marcou ADR-014 + ADR-015 como **canonizados em `ADRs/`** (separação preparação ↔ implementação real em Blocks 05/06/07).
