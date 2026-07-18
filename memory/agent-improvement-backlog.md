# Backlog de Melhorias — Agentes do Pipeline
# Criado por: retrospective-agent | Data criação: 2026-03-28
# Atualizado por: retrospective memoria-v610 (curadoria v6.1.0, GO 2026-07-03) | Última atualização: 2026-07-03
# ─────────────────────────────────────────────────────────────────────
# IMPORTANTE: Cada melhoria aqui é SUGESTÃO — aplicar manualmente após revisão
# Limite por agente: 5 entradas com status "Pendente" (avisar se atingido)
# ─────────────────────────────────────────────────────────────────────


## 12-Retrospective-Agent

### Corrigir paths hardcoded do PROTOCOLO DE MEMÓRIA — Prioridade: Alta
- **Problema observado**: O PROTOCOLO DE MEMÓRIA referencia `<workspace>/Agentes Padrões/Nova Sequência/memory/[arquivo]` — path inexistente após reorganização do workspace para `A+ AGENTS/`. Em fresh invocations, todos os 5 arquivos de memória falham silenciosamente (fallback silencioso = continuar sem erro), e o agente opera em modo bootstrap sem aviso — perdendo todos os patterns/antipatterns acumulados e podendo criar entradas duplicadas.
- **Evidência**: 12-Retrospective-Agent v1.0.0 — review-report-08-retrospective-agent-2026-04-16.md — 1 ocorrência crítica (A6 = ❌, impacto funcional direto)
- **Sugestão de mudança**: Substituir os 5 paths no PROTOCOLO DE MEMÓRIA: `<workspace>/Agentes Padrões/Nova Sequência/memory/patterns.md` → `./memory/patterns.md` (e equivalente para antipatterns, tech-decisions, projetos, agent-improvement-backlog). Adicionar verificação: "Se TODOS os 5 arquivos falharem → PARAR com: '⚠️ Falha crítica: nenhum arquivo de memória encontrado. Verifique os paths do PROTOCOLO DE MEMÓRIA.'"
- **Adicionado em**: 2026-04-16 por Review Agent v1.0.0
- **Status**: Aplicado em 2026-07-01 (v5.4.0, commit "REL-01.6" — o protocolo de memória já resolvia via `_paths.memory_dir()` e o aviso de bootstrap já existia desde MB-J; os 5 paths literais REMANESCENTES no prompt (marker apontando p/ local errado, 2 exemplos safelog, exemplo de raiz de projeto, helper _validate_handoff) substituídos por resolução via `_paths`/marker — RS-013/014/015)

### Criar context-retrospective-agent.md retroativamente — Prioridade: Alta
- **Problema observado**: O agente responsável por cobrar context.md de todos os outros projetos não tem o seu próprio — ironia estrutural que limita rastreabilidade entre sessões, impede verificação de consistência (score A máximo 5/10 em revisões futuras), e não permite que fases_concluidas sejam registradas.
- **Evidência**: 12-Retrospective-Agent v1.0.0 — review-report-08-retrospective-agent-2026-04-16.md — 1 ocorrência (D: #00 ❌ crítico)
- **Sugestão de mudança**: Criar `./agents/12-retrospective/context-retrospective-agent.md` com campos canônicos: projeto (12-Retrospective-Agent), objetivo_1_linha ("fechar o loop de aprendizado do pipeline A+ via atualização de memória persistente"), tipo_projeto (Ferramenta Interna / Agente de Instrução), fases_concluidas (#01 Brainstorm 2026-03-26, #03 Plano 2026-03-27, #04 Implementação 2026-03-27), fase_atual (04 Implementação concluída), artefatos (lista os 3 existentes), adrs (10 GAP-IMPL como ADRs formais).
- **Adicionado em**: 2026-04-16 por Review Agent v1.0.0
- **Status**: Roteado em 2026-07-01 → REL-04 (roadmap-self-improving; v5.4.0 commit "REL-01.6"): o redesign v6.0.0 reescreve o formato dos agentes — criar passaporte retroativo do agente v1.0.0 agora seria artefato natimorto; rastreabilidade do agente vira exigência do novo formato
- **Status**: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04 entregue em 2026-07-02 (v6.0.0; ADR-072) — rastreabilidade nativa no formato v6


## 00-Brief-Agent

### Criar context.md do projeto na raiz desde a primeira sessão — Prioridade: Alta
- **Problema observado**: O 00-Brief-Agent gera o escopo do projeto mas não cria um `context.md` persistente na raiz. Em projetos multi-sessão, cada nova sessão reconstrói toda a história do projeto do zero — stack, decisões, versão atual, gaps conhecidos. Em `<projeto-saas-legado>` isso gerou 6+ versões de documentos de escopo sem artefato único de verdade.
- **Evidência**: `<projeto-saas-legado>` (documento de escopo + 5 outros documentos de escopo/roadmap em sessões separadas) — 1 ocorrência observada com impacto alto. **Resolvido em projetos seguintes:** quando o 00-Brief-Agent passou a criar `context-<projeto>.md` na Fase 0 com todos os campos canônicos, mantido como passaporte canônico através das fases subsequentes.
- **Sugestão de mudança**: Adicionar ao output do 00-Brief-Agent: após gerar o escopo, criar automaticamente `context.md` na raiz do projeto no formato padronizado (identificação + restrições + stack a definir + fases pendentes + artefatos). Instrução: "ao finalizar o escopo, use create_file para gerar context.md com campos: projeto, objetivo_1_linha, tipo_projeto, restricoes, fases_concluidas: ['1 - Brainstorm: data'], fases_pendentes, artefatos."
- **Adicionado em**: 2026-03-28 por retrospective-agent v1
- **Status**: Aplicado (o 00-Brief-Agent passou a gerar `context-<projeto>.md` na Fase 0 e mantê-lo como passaporte canônico através das fases subsequentes). **Fechado formalmente em 2026-07-01** (v5.4.0/REL-01.6, commit "REL-01.6"): verificado no prompt atual do #00 — frontmatter declara a criação do passaporte, Fase 6 salva `context-[slug].md` em `History-[slug]/00-Brief-[slug]/` com confirmação obrigatória; cobre 100% do item


## 05-Test-Agent

### Exigir 3 testes de integração mínimos antes de autorizar v2+ — Prioridade: Alta
- **Problema observado**: Um projeto SaaS legado chegou em v4 (18+ endpoints em produção) com zero testes automatizados — apenas `tsc --noEmit`. O 05-Test-Agent não foi invocado em nenhuma das fases. Sem cobertura, qualquer refatoração de v5+ (nova biblioteca de gráficos, shell mobile, nova migration) é implantação cega.
- **Evidência**: `<projeto-saas-legado>` (um único type-check como "teste"; nenhum unit/integration/E2E em v1–v4) — 1 ocorrência com risco crescente
- **Sugestão de mudança**: O 05-Test-Agent deveria definir e exigir um conjunto mínimo de 3 testes de integração antes de marcar a Fase 5 como concluída em projetos SaaS: (1) teste de auth guard (rota protegida retorna 401 sem sessão), (2) teste da operação atômica crítica do produto (ex: a mutation de domínio principal), (3) teste de autorização do cron job (segredo de cron ausente → 401). Esses 3 cobrem os hot-paths de segurança e integridade do produto sem overhead excessivo.
- **Adicionado em**: 2026-03-28 por retrospective-agent v1
- **Status**: Aplicado em 2026-07-01 (v5.4.0/REL-01.6, commit "REL-01.6" — cláusula na §2.4 do #05 como DEFAULT CONFIGURÁVEL: ≥3 testes de integração nos hot-paths com o trio canônico p/ web/SaaS; redutível só por decisão explícita registrada no test-report, nunca por omissão — coerente com REL-04.7e)

### Adicionar edge cases obrigatórios: date overflow e Supabase silent no-op — Prioridade: Média
- **Problema observado**: Um projeto com ~105 testes e 87.73% de cobertura de linhas perdeu 3 edge cases que o Staff Review encontrou: (1) cálculo de data de vencimento com dia 29-31 em meses curtos → data inválida (ex.: `'2026-02-31'`) rejeitada pelo banco; (2) cliente de banco retornando `{data: null, error: null}` (no-op silencioso) quando nenhuma row é afetada em 3 mutations de atualização/inativação. Cobertura de linhas ≠ cobertura de comportamento.
- **Evidência**: `<projeto-dashboard-legado>` (2 achados de Staff em mutations de data + no-op silencioso) — 1 projeto com dados concretos
- **Sugestão de mudança**: O 05-Test-Agent deve incluir 2 cases obrigatórios em qualquer projeto com datas de vencimento mensais: (a) date overflow — testar dia 31 em fevereiro e dia 31 em abril; (b) silent no-op — mockar o cliente de banco retornando `{data: [], error: null}` em cada mutation e verificar que a action retorna `{success: false}`. Adicionar à checklist de "edge cases críticos por domínio" da Fase 5.
- **Adicionado em**: 2026-03-29 por retrospective-agent v1
- **Status**: Roteado em 2026-07-01 → REL-04.7f (redesign do #05 consolida a checklist de edge cases por domínio; v5.4.0 commit "REL-01.6")
- **Status**: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7f entregue em 2026-07-02 (checklist de edge cases por domínio no #05 v6)


## 03-plan-mode-architect

### CSP como item obrigatório na especificação de security headers — Prioridade: Alta
- **Problema observado**: Dois projetos web consecutivos chegaram ao Staff Review sem Content-Security-Policy implementado na config do framework. Em ambos os casos o RS de security headers estava listado, mas o CSP não foi especificado na instrução de implementação do plano — apenas mencionado genericamente. Um dos Staff Reviews identificou explicitamente: "Recomendação sistêmica: incluir CSP como item obrigatório no checklist do 03-Plan-Agent para próximas ferramentas internas."
- **Evidência**: `<projeto-web-A>` (CSP ausente, substituído por header de performance com comentário enganoso) + `<projeto-web-B>` (CSP parcial identificado no staff review) — 2 projetos consecutivos = Prioridade Alta
- **Sugestão de mudança**: O 03-Plan-Agent deve incluir em todos os projetos web com config de headers: (1) CSP como header obrigatório no bloco `securityHeaders` com template base (ex.: `connect-src` cobrindo os domínios de backend/cache usados pelo projeto); (2) instrução explícita: "CSP deve ser o primeiro item do array securityHeaders — não misturar headers de performance com headers de segurança no mesmo bloco comentado". Adicionar ao checklist pré-handoff para 04-Executor-Agent.
- **Adicionado em**: 2026-03-29 por retrospective-agent v1
- **Status**: Aplicado em 2026-07-01 (v5.4.0/REL-01.6, commit "REL-01.6" — cláusula compacta nas RESTRIÇÕES do orquestrador #03, CONDICIONADA a TipoProjeto web, governando os fluxos monolítico E decomposto; cap de 200 linhas respeitado: 199→200)

### Quando Threat Agent declara Impacto Arquitetural, criar passo dedicado com fronteiras explícitas no plano — Prioridade: Média
- **Problema observado**: O Threat Agent do Sentinel Agent declarou 2 Impactos Arquiteturais (Pipeline de Validação de Memória + Camada Universal de Isolamento) — não como "validações a adicionar depois" mas como subsistemas estruturais. O Plan Agent respondeu corretamente criando ADR-007 e ADR-008 + 2 sub-planos dedicados (Bloco 02 e Bloco 03 com fronteiras explícitas, módulos discretos, contratos de fixture única). Sem essa resposta arquitetural, os RS (RS-005/008/013/014/015) virariam itens dispersos dentro de outros passos, perdendo a integridade de subsistema.
- **Evidência**: Sentinel Agent — Plan Agent gerou ADR-007 (3 módulos discretos para memória) + ADR-008 (3 zonas estruturais + 12 regex compartilhados) operacionalizando os 2 Impactos Arquiteturais do Threat Agent (2026-04-25). Resultado: Security Audit 9.2/10 com 0 críticas/altas — defesas estruturalmente coerentes em vez de patches dispersos.
- **Sugestão de mudança**: Adicionar ao 03-Plan-Agent regra explícita: "Quando o Threat Agent declara um item como Impacto Arquitetural (não apenas RS), criar (a) ADR formal documentando a decisão arquitetural, (b) passo dedicado no plano (não dentro de outro), (c) fronteiras explícitas (módulos discretos, contratos de fixture única, proibições arquiteturais ao agente). NUNCA dispersar Impactos Arquiteturais como itens dentro de outros passos."
- **Adicionado em**: 2026-04-25 por retrospective-agent v1 (Sentinel Agent)
- **Status**: Roteado em 2026-07-01 → REL-04.7d (redesign do #03; o orquestrador atual está no cap de 200 linhas — aditividade verbosa quebraria DESV-03; v5.4.0 commit "REL-01.6")
- **Status**: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7d entregue em 2026-07-02 (v6.0.0)

### ADRs obrigatórios no context.md para decisões arquiteturais — Prioridade: Média
- **Problema observado**: O context.md de um projeto tinha o campo `adrs: []` vazio. Decisões como "steps como API routes independentes" (vs functions serverless), escolha de biblioteca de parsing e workaround de timeout via `Promise.race` (SDK sem AbortSignal) ficaram implícitas no código. Sem ADRs formais, a retrospectiva não consegue avaliar se decisões resistiram à implementação, e projetos futuros não consultam raciocínio por trás das escolhas.
- **Evidência**: `<projeto-web-C>` — context.md campo `adrs: []` vazio, pelo menos 4 decisões arquiteturais significativas tomadas sem registro (2026-03-31) — 1 ocorrência
- **Sugestão de mudança**: O 03-Plan-Agent deve gerar pelo menos 3 ADRs formais para cada projeto com mais de 15 passos de implementação. Decisões candidatas: escolha de biblioteca vs alternativa rejeitada, padrão de comunicação entre componentes, workarounds para limitações de framework/SDK. Preencher o campo `adrs` no context.md com formato já definido no template.
- **Adicionado em**: 2026-04-01 por retrospective-agent v1
- **Status**: Roteado em 2026-07-01 → REL-04.7d (redesign do #03 define a exigência de ADRs por porte de projeto; cap atual impede aditividade; v5.4.0 commit "REL-01.6")
- **Status**: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7d entregue em 2026-07-02 (v6.0.0)


## 02-Threat-Agent

### Incluir callback OAuth como superfície de redirect attack — Prioridade: Média
- **Problema observado**: O threat model de um projeto web analisou 5 componentes com 30 ameaças STRIDE, mas não analisou o callback OAuth (`/auth/callback`) como superfície de redirect attack. Um Open Redirect (via parâmetro de redirect tipo `next=//evil.com`) foi encontrado apenas pelo security-auditor na Fase 6, não pelo threat model na Fase 2.
- **Evidência**: `<projeto-web-C>` — Open Redirect (CWE-601, callback OAuth, 2026-03-31) — 1 ocorrência
- **Sugestão de mudança**: Adicionar ao template STRIDE do 02-Threat-Agent: em projetos com autenticação OAuth, incluir análise do callback route como componente separado — verificar se parâmetros de redirect (`next`, `redirect_to`, `returnTo`) são validados como paths relativos. Incluir como ameaça padrão em "R — Repudiation" do componente de autenticação.
- **Adicionado em**: 2026-04-01 por retrospective-agent v1
- **Status**: Aplicado retroativamente (ciclo excelencia-agentes-v600, MB-J 9.2): `02a-stride.md` exige STRIDE-S com Spoofing de OAuth-callback/`redirect_uri` não-validado em toda auth externa. Fechado formalmente em 2026-07-01 (v5.4.0/REL-01.6)


## 04-Executor-Agent

### Atualizar implementation-log em tempo real durante execução — Prioridade: Alta
- **Problema observado**: O implementation-log de um projeto tinha todos os 25 steps marcados como ⬜ Pendente na seção de detalhamento (passos 2–25), apesar de todos estarem implementados. Mesmo antipadrão em outro projeto web (steps 2–13). Security-auditor e staff-reviewer trabalham com informação incorreta.
- **Evidência**: `<projeto-web-C>` (2026-03-31 — steps 2–25 desatualizados) + `<projeto-web-A>` (2026-03-30 — steps 2–13 desatualizados) + `<projeto-pipeline-D>` (2026-04-07 — Passos 5-8 marcados como concluídos sem código no filesystem) + 12-Retrospective-Agent (2026-04-16 — implementation-log ausente integralmente) — **4 projetos consecutivos** = Prioridade Alta. **Resolvido (2026-04-25):** implementation-log atualizado bloco-a-bloco em tempo real (status ✅ Concluído + timestamp + hashes SHA-256 dos artefatos), permitindo Security Audit e Staff Review trabalharem com informação correta.
- **Sugestão de mudança**: Atualizar o status de cada step no implementation-log IMEDIATAMENTE após concluí-lo — `replace_string_in_file` de "⬜ Pendente" para "✅ Concluído" com timestamp. Regra: "Antes de iniciar o próximo step, verificar que o anterior está marcado ✅ no log."
- **Adicionado em**: 2026-04-01 por retrospective-agent v1
- **Status**: Aplicado em 2026-04-25 (log atualizado bloco-a-bloco em tempo real durante toda a Fase 4; Security Auditor e Staff Reviewer confirmaram informação correta)

### Em sistemas com hash check write→read, canonicalizar body ANTES do hash em ambos lados — Prioridade: Baixa
- **Problema observado**: Na primeira implementação do `memory_writer.py` (passe de pipeline de validação de memória), o writer hasheava o body original (com trailing `\n`) mas o reader strip-ava o body antes de verificar — isso gerava mismatch falso e disparava quarantine in-place desnecessária em entries legítimas. Bug encontrado e corrigido durante os smoke tests do próprio passo (canonização `body.strip()` antes do hash em ambos lados).
- **Evidência**: passe de pipeline de validação de memória — implementation-log (2026-04-25) — bug fixado inline durante a implementação (1 ocorrência única, mas é classe de bug genérica em pipelines write→read com integridade)
- **Sugestão de mudança**: Adicionar à checklist do 04-Executor-Agent: ao implementar pipelines write→read com hash de integridade, EXPLICITAR que canonicalização do body (strip whitespace, normalização de line endings, etc.) deve acontecer ANTES do hash em ambos os lados — invariante obrigatório. Templates de plano arquitetural devem listar canonicalização como passo explícito.
- **Adicionado em**: 2026-04-25 por retrospective-agent v1
- **Status**: Aplicado retroativamente (ciclo excelencia-agentes-v600, MB-J 9.3 / RS-SEG-018): `_integrity.canonical_file_hash`/`canonicalize_body` normalizam CRLF/BOM/whitespace ANTES do hash e o prompt do #04 instrui o uso. Fechado formalmente em 2026-07-01 (v5.4.0/REL-01.6)


## 02-Threat-Agent

### Codificar "Override Modo Completo" como gatilho explícito de ≥3 fatores agravantes — Prioridade: Média
- **Problema observado**: Um Threat Agent precisou aplicar Override Modo Completo apesar do `tipo_projeto: "Ferramenta Interna"` sugerir Modo Reduzido — a justificativa (4 fatores agravantes: subprocess com input externo + memória persistente cross-sessão + HTTP a serviços externos + leitura irrestrita do workspace) foi acertada, mas a decisão dependeu do julgamento do Threat Agent. Sem regra explícita, projetos similares podem receber threat model superficial baseado apenas no `tipo_projeto`.
- **Evidência**: passe de ferramenta interna — log_decisoes 2026-04-25 entry "Override aplicado para Modo Completo apesar de tipo_projeto: 'Ferramenta Interna'" — 1 ocorrência com impacto direto (gerou 21 RS + 2 Impactos Arquiteturais operacionalizados em ADRs na Fase 3)
- **Sugestão de mudança**: Adicionar ao 02-Threat-Agent regra explícita: "Independente de `tipo_projeto`, aplicar Modo Completo quando ≥ 2 dos seguintes fatores agravantes estão presentes: (a) execução de subprocess com input controlado por arquivo ou web, (b) memória persistente cross-sessão, (c) chamadas HTTP a serviços externos, (d) leitura de filesystem sem allowlist explícita, (e) integração com LLM para tarefas críticas (não apenas auxiliares)." Documentar racional: "Tipo de projeto é heurística inicial; fatores agravantes têm precedência arquitetural."
- **Adicionado em**: 2026-04-25 por retrospective-agent v1
- **Status**: Aplicado retroativamente EM PARTE (ciclo excelencia-agentes-v600, MB-J 9.2 / ADR-055): o #02 escala p/ Modo Completo com ≥2 de 3 fatores {pii, auth_externa, db_persistido} — mecanismo equivalente, conjunto de fatores MENOR que o sugerido (sem subprocess/LLM). Delta (ampliar o conjunto de fatores) roteado em 2026-07-01 → REL-04.7c (v5.4.0/REL-01.6)


## 05-Test-Agent

### Teste unitário para validação de redirect em callbacks OAuth — Prioridade: Média
- **Problema observado**: 69 testes com 100% de cobertura em módulos P0, mas nenhum teste para validação de redirect no callback OAuth. O Open Redirect teria sido detectado com teste simples: `expect(sanitizeNext("//evil.com")).toBe("/dashboard")`.
- **Evidência**: `<projeto-web-C>` — Open Redirect (CWE-601, corrigido na Fase 6 sem teste automatizado, 2026-03-31) — 1 ocorrência
- **Sugestão de mudança**: Incluir em projetos com OAuth: ao menos 1 teste para validação do parâmetro de redirect no callback — cenários: path relativo válido, open redirect (`//evil.com`), path com query string, string vazia (fallback).
- **Adicionado em**: 2026-04-01 por retrospective-agent v1
- **Status**: Roteado em 2026-07-01 → REL-04.7f (checklist de testes por domínio do #05 no redesign; a AMEAÇA já é coberta no #02 desde MB-J 9.2 — falta o teste espelho no #05; v5.4.0 commit "REL-01.6")
- **Status**: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7f entregue em 2026-07-02

### Incluir testes de integração para engine/orquestração (módulo crítico) — Prioridade: Alta
- **Problema observado**: O módulo de orquestração `engine.ts` (executeStep, ~145 linhas) era o módulo mais crítico de um projeto de pipeline de agentes — orquestra chamadas LLM, validação Zod, checkpoint de aprovação, e contexto acumulado — e tinha 0 testes. O Staff Review identificou que Zod schemas não eram consumidos e XML escaping estava ausente — ambos teriam sido detectados com testes de integração do engine.
- **Evidência**: `<projeto-pipeline-D>` (2026-04-08 — engine.ts sem testes, 3 issues P1 encontrados apenas no Staff Review) — 1 ocorrência com impacto alto
- **Sugestão de mudança**: O 05-Test-Agent deve gerar ao menos 3 testes de integração para o módulo de orquestração/engine em projetos SaaS com pipeline de agentes: (1) validação Zod de output com schema válido, (2) validação Zod de output com JSON inválido (deve logar warning, não bloquear), (3) execução completa de step com mock de LLM. Incluir engine como módulo P0 obrigatório quando presente.
- **Adicionado em**: 2026-04-08 por retrospective-agent v1
- **Status**: Parcialmente coberto em 2026-07-01 pelo default configurável de ≥3 testes de integração (REL-01.6, §2.4 do #05 — engine/orquestração é candidato natural de hot-path); a regra específica "engine como módulo P0 obrigatório" roteada → REL-04.7f (v5.4.0 commit "REL-01.6")
- **Status**: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7f entregue em 2026-07-02; engine da pipeline coberta por suíte própria (1337 testes)


## TRIAGEM v5.4.0 (REL-01.6, 2026-07-01) — disposição formal das entradas hash-guarded

> As entradas abaixo desta seção têm frontmatter com `hash_content` (RS-012) — editar o
> body delas quebraria a integridade e as jogaria em quarentena. A disposição formal de
> TODAS as que estavam "Pendente" há >30 dias fica registrada AQUI (esta seção é a
> autoridade sobre o campo Status interno delas; critério de aceite REL-01.6):
>
> **RESOLVIDAS (verificadas no código/gates em 2026-07-01):**
> - [engine] Unificar 2 taxonomias error_code → RESOLVIDA (excelencia MB-F, `ADR-051` espelho Literal↔enum + teste de paridade)
> - [processo-ADR] Canonizar ADRs implementados + gate → RESOLVIDA (v5.2.1, gate G-a `test_adr_canonization`)
> - [engine/_zero_poluicao] INFO-002 safelog vazado → RESOLVIDA (v5.2.1, `find_leaked_safelogs` + teste)
> - [engine/safelog] alias leitura '08-retrospective' → RESOLVIDA (excelencia MB-G 7.2, `_LEGACY_AGENT_NAME_ALIASES`)
> - [observability] popular cost_usd/latency + SLOs → RESOLVIDA (v5.3.0 F3/GAP-099 + MB-G 7.1/7.4 `evaluate_slos`)
> - [engine/_validate_wikilinks] G-b lint 1ª classe → RESOLVIDA (v5.3.0/GAP-102, `--lint-bare-adr`; pre-commit instalado na v5.4.0)
> - [05-test/engine] OBS-02 separar tempo de funcional → RESOLVIDA (v5.3.0/GAP-103, marcador `perf` fora do exit de release)
> - [08-Staff] drift de refs no prompt → RESOLVIDA (excelencia MB-E, decomposição `ADR-053` + fixes 6.4)
> - [04-executor] wikilinks na prosa do log → RESOLVIDA EM ESSÊNCIA (G-b lint + pre-commit); cláusula de prompt residual → REL-04.7e
>
> **ROTEADAS (destino no roadmap-self-improving; matriz 99 é a autoridade):**
> - [03-plan] sub-planos com APIs divergentes dos helpers → REL-04.7d
> - [03-plan] sub-planos subestimam superfície / ficam stale → REL-04.7d
> - [12-retrospective] template Templater retrospective.md (frontmatter + §13.6 append_entry) → REL-04.7l (entrada duplicada em quarentena HASH_MISMATCH permanece quarentenada)
> - [processo-ADR] reservar range de IDs a priori → REL-02 (disciplina de ADR; precedente: faixa 046..055 reservada no ciclo excelencia funcionou — G03)
> - [04-executor] G10 exceção p/ verificações read-only → REL-04.7e
> - [04-executor] exemplo abs-path no prompt → REL-04.2 (achado PR-07 da matriz)
> - [engine/test_adr_canonization] estreitar LEGACY_LOGICAL_ADRS → REL-02.11 + REL-03.2 (achados TS-03/TS-04)
> - [engine/_zero_poluicao] cobrir guard is_file() (97→100%) → REL-03.3
>
> As entradas de 2026-06-02 em diante (carry-overs v5.3.0, Slides, Videos Agent) têm <30
> dias e permanecem Pendente com destino natural nos ciclos REL-02..REL-06 + operador.

## TRIAGEM v6.1.0 (curadoria REL-05.3, GO do operador 2026-07-03)

> 1o passe REAL de curadoria (RS-CUR-002/RS-REV-007): 100% do backlog com destino
> terminal unico. Proposta completa item-a-item com evidencia:
> `memoria-v610/History-memoria-v610/07-Retrospective-memoria-v610/curadoria-triagem-proposta-memoria-v610.md`.
> Delecoes e re-hash executados EXCLUSIVAMENTE via memory_writer (1 linha de audit
> por operacao em `memory/_memory_audit.md`). Edicoes sancionadas pelo GO: linhas de
> Status terminal (re-hash via rehabilitate com re-scan RS-INJ-005) e a normalizacao
> estrutural dos separadores legados que causavam o frame-shift do reader (MEM-01 —
> 29 blocos ilegiveis -> 0). Deletadas com justificativa e audit: 5d288b03 (duplicata
> quarentenada), d17d6180, 345ce9a6, 34a40b5d (obsoletas — superficie v5 arquivada
> por ADR-072). Itens DEBT espelhados em `DEBT.md` com dono e ciclo-alvo.

---
id: 5d79f0de-e8f8-4ed8-9c02-8c55d29e7ddc
tipo: gap
origem:
  projeto: Pipeline A+ v4.5.0 (suite v4.3-v4.5)
  arquivo: retrospective-pipeline-a-plus-v4-5-0-2026-05-29.md
  sessao_id: 1ab420c1-53ab-4685-83a4-2d9c26dd7a60
  data: 2026-05-29
  hash_input: da1022c6e3b0712fa6ddfd03935f2f9ace096908a4fd0917089e6e7599928d11
hash_content: 502aadbf3a8585ee706535cd9e5be6619048ddd560e38d6f6bef14b69396f0c0
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v4.5.0", "retrospective", "ferramenta-interna-agente"]
---

- **[03-plan-mode-architect / sub-planos] Sincronizar APIs citadas com os helpers reais** -- Prioridade: Media
  - Problema observado: sub-planos referenciam assinaturas inexistentes/divergentes (memory_writer.append_entry vs write_entry; safelog) -- reality-gap recorrente
  - Sugestao: validar trechos de codigo dos sub-planos contra os helpers reais antes de canonizar
  - Evidencia: Pipeline A+ v4.4.0/v4.5.0 Blocos 05-12 -- 2 ocorrencias
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7d fechado na matriz 99 (2026-07-02); ciclo memoria-v610 sem reality-gap de API (27/27 passos)

---
id: 8548ce45-b95a-428b-aab4-9314711d5e5b
tipo: gap
origem:
  projeto: Pipeline A+ v4.5.0 (suite v4.3-v4.5)
  arquivo: retrospective-pipeline-a-plus-v4-5-0-2026-05-29.md
  sessao_id: 1ab420c1-53ab-4685-83a4-2d9c26dd7a60
  data: 2026-05-29
  hash_input: d9a277069244013d8d9d32735084d09b649a1a255b5005f1b2361e63b70f7be2
hash_content: 667c36a7182f0db74b25509ced971b8b27680e06df4cf5b5f36618f5ad4064da
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v4.5.0", "retrospective", "ferramenta-interna-agente"]
---

- **[processo-ADR] Reservar range de IDs de ADR a priori** -- Prioridade: Baixa
  - Problema observado: cohort planejado ADR-024..031 colidiu com ADR-024/025 da v4.2.1 -> bump +2 mid-suite (DEC-PA-13.02) com custo de refactor de wikilinks/INV
  - Sugestao: reservar faixa de IDs no inicio do plano para cohorts futuros
  - Evidencia: Pipeline A+ v4.4.0 Bloco 13
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): disciplina praticada - faixa 046..055 reservada no ciclo excelencia; ADR-074 nomeado no plano do memoria-v610; gate G-a impede dangling

---
id: 2d67f2ac-f112-4937-b737-1ed51c2cd6b7
tipo: gap
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 129ab64f49cc987bd51ae75b1a44ea98a42a10d101c7340906749aa8009cad81
hash_content: 9e0df1cdae0baac2facab6e11a54edc2626d0d244669b14b7de92173c4d5e6c0
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **[03-plan] Sub-planos subestimam a superficie de migracao e ficam stale** -- Prioridade: Alta
  - Problema observado: em 4 dos 11 blocos o sub-plano subestimou a superficie real (MB-04 previa so test_paths; realidade 11 arquivos e ~20 sites; MB-09 com 6 premissas stale: baseline numerico, destino lowercase, dup ja removida)
  - Sugestao: adicionar passo de varredura empirica exaustiva da superficie por bloco + tratar o implementation-log como SSOT de precedencia sobre sub-planos
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB04/05/06-SCOPING + DESC-MB09-SUBPLANO-STALE; RE-CONFIRMA gap v4.5.0 (3a ocorrencia)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7d fechado (decomposicao por criterio MEDIDO); memoria-v610 com plano medido de 22143 tokens e desvios de superficie declarados

---
id: a495b879-f5ae-49cb-9738-79707d8b21ce
tipo: gap
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: c4fe05bfac7946512fa00d046f84783a7a0997565b8c8c75fbc0d640ad335f62
hash_content: e620fa4ae56daf294531cf5d70af4e047b992dde421ca769d5e80708c3b13333
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **[04-executor] Automatizar checklist de wikilinks na prosa do log** -- Prioridade: Alta
  - Problema observado: todo wikilink escrito na prosa de desvio do log quebra --scope=new no bloco seguinte (log e filho top-level sempre varrido); reincidiu 5x; ainda houve cascade ao propagar o exit do --all
  - Sugestao: clausula no prompt do #04 = (a) envolver todo wikilink em inline-code na prosa; (b) nunca encadear _validate_wikilinks --all (EXIT1 by-design) em comando composto
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB04/07/08/09/10-WIKILINKS + DESC-MB11-GATE-BROAD
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): lint G-b de 1a classe (GAP-102, v5.3.0) + pre-commit (v5.4.0); 4 execucoes EXIT 0 no ciclo memoria-v610

---
id: a7672594-78f4-49c0-a73b-57f338c63967
tipo: gap
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 92e29b827c0c1e0a0b9faaa3ee6e33e668942d3eb15c2a01b674f637952e8b2c
hash_content: 0a724636d5f8339f73a190536160ed1939397fede8d07fa88d88ab9835e45f6d
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **[04-executor] G10 log-por-passo: clausula para verificacoes read-only sob stall do harness** -- Prioridade: Media
  - Problema observado: o gate G10 (F9) exige logar antes de avancar; sob stall de delivery do harness, verificacoes read-only (sem mutacao) foram observadas e logadas em conjunto, relaxando a ordem estrita
  - Sugestao: estender G10 com excecao explicita: verificacoes read-only podem ser observadas em lote desde que cada passo tenha entrada propria (nao-consolidada)
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB11-LOGORDER (F9 ja aplicado em MB-10)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.7e fechado; lote read-only com entrada propria e idioma aceito e julgado em apoio-c3 e memoria-v610

---
id: 6e1fb90f-74a7-4793-bd68-76089ad09bda
tipo: gap
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 8a0c8723a1c73aa2406f8630c71f891cf511d9d1f56f92516c0605196fea6ef7
hash_content: 69f8c08dfc86e13953c6c22b5088f92ac0791c05bfe9ada418cf49759b7a050b
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **[04-executor] Trocar exemplo abs-path hardcoded por resolucao via _paths no prompt** -- Prioridade: Baixa
  - Problema observado: o prompt do #04 tem um exemplo ilustrativo com sys.path.insert de caminho absoluto hardcoded (pre-existente; sobreviveu a MB-06)
  - Sugestao: substituir o exemplo por resolucao via _paths/marker (a SSOT real ja e _paths; e so o exemplo da prosa)
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB10-PROMPT-ABSPATH-PREEXIST (nao-gate)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-04.2/PR-07 fechado na matriz; subagents v6 resolvem paths via _paths/marker

---
id: 636e9fea-56d1-407b-b0ef-9757f780e2cc
tipo: gap
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: e214081207d606fa7764565f23edc04284beaed054fb8eea6f904a5ec06d6f9f
hash_content: 87a5b0a91d564a8b34acf3c9d9c2c7e7cae495fa5acd6d2878f8a27e366b39cc
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **[engine] Unificar as 2 taxonomias error_code (SafeLog vs auto_handoff)** -- Prioridade: Baixa
  - Problema observado: coexistem SafeLog ERROR_CODES (TIMEOUT/VALIDATION_FAIL/LOOP_DETECTED/TOOL_UNAVAILABLE/QUOTA_EXCEEDED) e auto_handoff.ErrorCode (GATE_NOT_SATISFIED/VALIDATION_FAIL/BLOCKED_NEXT_PHASE/PERMISSION_ERROR); overlap so no nome VALIDATION_FAIL; seguro por design (o code de auto_handoff nunca e escrito no SafeLog)
  - Sugestao: avaliar unificacao pos-v5 (fora do escopo F10; seria breaking no schema SafeLog)
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB10-ERRORCODE-TAXONOMY
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): ADR-051 espelho Literal-enum + teste de paridade; delta (enum no SafeLog) segue em DEBT.md secao 4 (vNext)

---
id: f7ff9c51-73c7-408a-a0f4-19aeb0dbde21
tipo: gap
origem:
  projeto: roteamento-outputs-higiene
  arquivo: History-roteamento-outputs-higiene/10-Sentinel-roteamento-outputs-higiene/sentinel-report-roteamento-outputs-higiene-2026-05-31.md
  sessao_id: 3aa856c4-0453-4964-bac3-02dcbcc2fa54
  data: "2026-05-31T23:59:59"
  hash_input: 7e90b6305fc84016287947729ce3bd99c6ae5842bf384ad1cb4255def5c7c49a
hash_content: 51a1beea4769dc448f1e2c75065de59ea27cfd0b40956752883f0176795a5b47
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.0", "roteamento-outputs-higiene", "ferramenta-interna-agente", "retrospective"]
---

- [processo-ADR / 04-Executor] Canonizar ADRs implementados como arquivos Nygard + gate de canonizacao -- Prioridade: Alta
  - Problema observado: ADR-040 (phase_dir SSOT) / ADR-041 (safelog engine/) / ADR-042 (#08-Staff roteado) sao citados como implementados em todo o delta e no impl-log, mas NENHUM arquivo existe em ADRs/ (fisicos param em ADR-033); retroativamente 034-039 (v5.0.0) tambem ausentes. Decisoes implementadas+testadas; falta o documento-de-decisao. F9 em escala de ADR.
  - Sugestao: passe #04-Executor v5.2.1 ratificado escreve os ADRs Nygard (title/status/context/decision/consequences); avaliar gate que falha se um ADR citado como implementado nao existe como arquivo. RS-PA-010 (#09 read-only de ADRs/) NAO se aplica a este passe de canonizacao.
  - Evidencia: Pipeline A+ v5.2.0 -- GAP-NEW-096 (Sentinel #10 achado fresco) + A5 do #11-Review
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): gate G-a test_adr_canonization vivo - mordeu o proprio executor 2x no ciclo memoria-v610 (passos 6.1/6.2)

---
id: 7e13ab7b-50bf-42fe-994c-aae0af03594a
tipo: gap
origem:
  projeto: roteamento-outputs-higiene
  arquivo: History-roteamento-outputs-higiene/04-Executor-roteamento-outputs-higiene/implementation-log-roteamento-outputs-higiene.md
  sessao_id: 3aa856c4-0453-4964-bac3-02dcbcc2fa54
  data: "2026-05-31T23:59:59"
  hash_input: 3885d609fb3b9818a8e128ac6feab8e545e5a97925d3729f24593ea7da785ddd
hash_content: 36c1b34052232a7172ec4ba99e0323749f13ba39ff00122cbd2460761ff5bd43
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.0", "roteamento-outputs-higiene", "ferramenta-interna-agente", "retrospective"]
---

- [03-Plan / 04-Executor] Aditividade verbosa em prompts quebra caps de decomposicao (DESV-03) -- Prioridade: Media
  - Problema observado: inserir o bloco canonico verboso de roteamento nos agentes DECOMPOSTOS sob cap (ADR-027: orquestrador <=200 linhas, sub-agente <5120 bytes, testados => R-01) estourou os caps (02-Threat 200->217, 03-Plan 198->221, subs 02b/02d/03b/10c >5120) e gerou regressao transitoria de teste em MB-05.
  - Sugestao: em agentes capped, prescrever fix literal net-zero (import inline com ponto-e-virgula) e governar o roteamento pelo orquestrador-pai + SSOT phase_dir, NUNCA aditividade verbosa. Plano deve sinalizar quais agentes sao capped antes de prescrever blocos.
  - Evidencia: Pipeline A+ v5.2.0 -- DESV-03 (impl-log #04, passos 5.2/5.3/5.6)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): v6.0.0 - blocos por referencia (skill protocolos-aplus) + prompt_lint anti-drift + caps testados

---
id: 78ef1608-6717-4de6-b531-a6209ffb13ef
tipo: gap
origem:
  projeto: roteamento-outputs-higiene
  arquivo: History-roteamento-outputs-higiene/06-Security-roteamento-outputs-higiene/security-report-roteamento-outputs-higiene.md
  sessao_id: 3aa856c4-0453-4964-bac3-02dcbcc2fa54
  data: "2026-05-31T23:59:59"
  hash_input: 8a2bdaa49f9b4712d817f1c60a4ba094fe8b2a380fde8f4264b75ff495f6a57b
hash_content: 9db5c6b33dad35925b5e004d8b6bdcc58b08db5b0b4a350f2610b93e36926fa3
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.0", "roteamento-outputs-higiene", "ferramenta-interna-agente", "retrospective"]
---

- [engine/_zero_poluicao] Gate de higiene cego ao proprio failure-mode (INFO-002) -- Prioridade: Media
  - Problema observado: find_phase_artifact_orphans nao detecta safelog.jsonl vazado sob History-<slug>/ (nome fora dos PHASE_ARTIFACT_PATTERNS + componentes History-/engine isentos). Uma regressao no roteamento do safelog -- exatamente o gap #3 que o v5.2.0 corrige -- passaria silenciosa pelo gate '0 orfaos'.
  - Sugestao: assert aditivo R-01-safe: nenhum safelog.jsonl deve existir sob qualquer History-<slug>/; novo teste em test_zero_poluicao.py + suite verde.
  - Evidencia: Pipeline A+ v5.2.0 -- INFO-002 (#06) / GAP-NEW-097 (#10)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): find_leaked_safelogs + teste dedicado (v5.2.1); confirmado na secao RESOLVIDAS da triagem v5.4.0

---
id: 7bffe942-d33c-4953-8bdf-b7426af695e5
tipo: gap
origem:
  projeto: roteamento-outputs-higiene
  arquivo: History-roteamento-outputs-higiene/07-Observability-roteamento-outputs-higiene/observability-report-roteamento-outputs-higiene.md
  sessao_id: 3aa856c4-0453-4964-bac3-02dcbcc2fa54
  data: "2026-05-31T23:59:59"
  hash_input: ea646873dcce51aab6aa67eb8a1caa2a5512e1f72f1014d8828b22b636727bd6
hash_content: b9471d0d2103dd5795a257ab3f29409e37a10c54043eaf4cdeb3f5ae5d3d4df4
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.0", "roteamento-outputs-higiene", "ferramenta-interna-agente", "retrospective"]
---

- [engine/safelog] read_safelog rejeita agent_name historico '08-retrospective' (OBS-07-B) -- Prioridade: Baixa
  - Problema observado: a entrada legada 08-retrospective (pre-renumeracao linear v5.0.0, quando retrospective era #08) e rejeitada pela Literal AGENT_NAMES atual -> conta como linha corrupta (confirmado: 1 erro de parse no engine/safelog.jsonl) e perde a serie temporal.
  - Sugestao: camada de migracao/alias na LEITURA (read_safelog) que mapeie nomes historicos para o canonico, SEM reescrever o log append-only (ADR-006).
  - Evidencia: Pipeline A+ v5.2.0 -- OBS-07-B (#07) / GAP-NEW-100 (#10); reconfirmado empiricamente pelo #12 (read_safelog: 1 ValidationError linha 2)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): _LEGACY_AGENT_NAME_ALIASES no safelog - leitura remapeia o label legado sem reescrever o JSONL append-only

---
id: 86085ab8-c7f9-487a-88d3-06265469aade
tipo: gap
origem:
  projeto: roteamento-outputs-higiene
  arquivo: History-roteamento-outputs-higiene/07-Observability-roteamento-outputs-higiene/observability-report-roteamento-outputs-higiene.md
  sessao_id: 3aa856c4-0453-4964-bac3-02dcbcc2fa54
  data: "2026-05-31T23:59:59"
  hash_input: ae410847895d14350784867c88e8ffb73ea5afd8fac56e5fa21935c177f4fd03
hash_content: eb39d4b2cc89fc630035602b76fa31d85b2b2c9db640284f4c5a873abf3d40e1
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.0", "roteamento-outputs-higiene", "ferramenta-interna-agente", "retrospective"]
---

- [observability / 04-Executor] Popular cost_usd + latency_ms + formalizar SLOs (OBS-07-C) -- Prioridade: Baixa
  - Problema observado: cost_usd 100 por cento nulo e latency_ms populado em 1 de N entradas -> observabilidade economica (ADR-016) e SLI de latencia P50/P95/P99 por agente nao computaveis. Confirmado pelo #12 no run (cost_usd_total 0.0; so a fase F04 do #05-Test tem latencia).
  - Sugestao: popular ambos por fase; documentar SLOs-alvo (failure_rate <= 2 por cento por run; completude de telemetria >= 95 por cento; cobertura >= 87.05); caminho incremental rumo a OTel GenAI SemConv (GAP-NEW-095).
  - Evidencia: Pipeline A+ v5.2.0 -- OBS-07-C (#07) / GAP-NEW-099 (#10)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): GAP-099 v5.3.0 + evaluate_slos (MB-G); residual de completude registrado como GAP-105 em DEBT.md (REL-06.5)

---
id: f313d0f8-8a37-4c84-b867-3bc96fa6d0f4
tipo: gap
origem:
  projeto: canonizacao-adr-higiene-v521
  arquivo: History-canonizacao-adr-higiene-v521/10-Sentinel-canonizacao-adr-higiene-v521/sentinel-report-canonizacao-adr-higiene-v521-2026-06-01.md
  sessao_id: 1a6c049d-68a8-4f2e-8402-a6b80d96f1b0
  data: "2026-06-01T17:30:00"
  hash_input: d20f1a9ca55f26e7a18a0e134f4029e449fded378f2e5296d13b8b96b9560c60
hash_content: de71bc2f52544f708bf62e89b759aebdffb2cb5e63c159f12574969548c9edda
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.1", "canonizacao-adr-higiene-v521", "backlog", "f9"]
---

- [engine/test_adr_canonization, P2] GAP-NEW-101: estreitar o baseline-freeze LEGACY_LOGICAL_ADRS (flanco legado do F9)
  - Problema observado: o baseline-allowlist do gate G-a e um SUPERSET estatico 001-013/016/017/018/020/022/023/999 que NAO encolhe; mascararia um dangling futuro em 016/017/999 (LACUNA-05T-01). FreezingArchRule 2026 prescreve um freeze que diminui ao longo do tempo. E o flanco LEGADO do mesmo antipadrao F9 que o passe v5.2.1 atacou.
  - Sugestao: estreitar LEGACY_LOGICAL_ADRS rumo a minimalidade (so o realmente referenciado) OU backfillar os ADRs logicos legados 016/017/999 como arquivos Nygard; manter o controle negativo mordendo.
  - Evidencia: Pipeline A+ v5.2.1 -- GAP-NEW-101 (Sentinel #10 fresco) + DESV-CANON-01 (impl-log #04); risco quase-nulo, decisao consciente
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): LEGACY_LOGICAL_ADRS esvaziado a 0 (quitado 2026-07-02); controle negativo fortalecido segue mordendo

---
id: d9a18b54-b0ce-40a0-bc68-90de1fe4dd9f
tipo: gap
origem:
  projeto: canonizacao-adr-higiene-v521
  arquivo: History-canonizacao-adr-higiene-v521/10-Sentinel-canonizacao-adr-higiene-v521/sentinel-report-canonizacao-adr-higiene-v521-2026-06-01.md
  sessao_id: 1a6c049d-68a8-4f2e-8402-a6b80d96f1b0
  data: "2026-06-01T17:30:00"
  hash_input: e77b8848d9b0d9f2bb3a46aed364fe1b4d2b2c81a7d0076a516950ae65e0f867
hash_content: da6d74a3b6d7b2fe641b38179a7bdb4190a087e5ce16041c5db2789707454b14
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.1", "canonizacao-adr-higiene-v521", "backlog", "wikilink"]
---

- [engine/_validate_wikilinks, P3] GAP-NEW-102: promover o gate G-b (wikilink-em-prosa) a lint de 1a classe
  - Problema observado: a disciplina wikilink-em-prosa-em-inline-code (cronica, reincidiu 5x no historico) ainda se apoia em convencao + escopo manual 04/09/11/12 + o gate --scope=new EXIT 0. A clausula-em-prosa e levemente F9 (prosa pode driftar).
  - Sugestao: lint standalone que falhe se um wikilink de ADR aparecer fora de inline-code na prosa varrida; remove a dependencia de disciplina humana sobre o antipadrao cronico.
  - Evidencia: Pipeline A+ v5.2.1 -- GAP-NEW-102 (Sentinel #10 fresco) + DESV-CANON-04 (impl-log #04)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): lint-bare-adr de 1a classe (v5.3.0/GAP-102) + pre-commit instalado (v5.4.0)

---
id: b41fd90f-6de7-4288-90ca-9a00fdb88b3c
tipo: gap
origem:
  projeto: canonizacao-adr-higiene-v521
  arquivo: History-canonizacao-adr-higiene-v521/05-Test-canonizacao-adr-higiene-v521/test-report-canonizacao-adr-higiene-v521.md
  sessao_id: 1a6c049d-68a8-4f2e-8402-a6b80d96f1b0
  data: "2026-06-01T17:30:00"
  hash_input: 7a35455b000a0ca0c8b382bf4fcc6caa17cda6f9e5bb50d106cc4f4706491b72
hash_content: 2c7cc1e6e344d6b50e1a05bc63e5b3f71eed355715d235ad9ced6349841651dd
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.1", "canonizacao-adr-higiene-v521", "backlog", "obs-02"]
---

- [05-test / engine, P3] GAP-NEW-103 / OBS-02: separar a assercao de TEMPO da FUNCIONAL no teste de performance
  - Problema observado: test_performance_1000_files mistura uma assercao FUNCIONAL (report.broken vazio) com uma assercao de TEMPO (elapsed menor que 5.0 s) flaky sob carga concorrente; a mistura polui o exit code do gate de release (996/1 no #05 vs 997/0 no #04/#08). Reincidente v5.2.0 para v5.2.1.
  - Sugestao: dividir em (a) assercao funcional que fica no gate + (b) metrica de tempo movida para um harness de performance dedicado, fora do exit code de release.
  - Evidencia: Pipeline A+ v5.2.1 -- GAP-NEW-103 (Sentinel #10 fresco) / OBS-02 reconfirmado pelo #05
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): marcador perf fora do exit de release (v5.3.0/GAP-103); canonizado como RS-DOS-001 no catalogo

---
id: 27af8dda-07ed-4eec-9efe-42b666567984
tipo: gap
origem:
  projeto: canonizacao-adr-higiene-v521
  arquivo: engine/helpers/_zero_poluicao.py
  sessao_id: 1a6c049d-68a8-4f2e-8402-a6b80d96f1b0
  data: "2026-06-01T17:30:00"
  hash_input: 533c05977ac3c3cfbb65f2b2757c2eb7d490ce4a8db9c045efd72566e1ef6156
hash_content: ed9c5af6d54801e80d4b791c4084f89c90a48d5389bb7823e8dab8eceeaf5add
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.2.1", "canonizacao-adr-higiene-v521", "backlog", "coverage"]
---

- [engine/_zero_poluicao, P3] LACUNA-05T-02: cobrir o guard is_file() de find_leaked_safelogs (97 por cento para 100 por cento)
  - Problema observado: a linha 162 de _zero_poluicao.py (guard is_file() em find_leaked_safelogs) fica nao-coberta (97 por cento); um diretorio com o nome safelog.jsonl exercitaria o ramo.
  - Sugestao: 1 teste de diretorio-homonimo (criar um dir com o nome do arquivo) leva a cobertura a 100 por cento. Defensivo, oportunistico.
  - Evidencia: Pipeline A+ v5.2.1 -- LACUNA-05T-02 (#05/#08 review)
  - Status: Pendente
  - Status: Aplicado em 2026-07-03 (curadoria v6.1.0): REL-03.3 fechado na matriz (TS-05, 2026-07-02)

---
id: c670ac4a-7a05-4b7a-abe1-25a6b13b90bb
tipo: gap
origem:
  projeto: higiene-distribuicao-self-contained
  arquivo: History-higiene-distribuicao-self-contained/10-Sentinel-higiene-distribuicao-self-contained/sentinel-report-higiene-distribuicao-self-contained-2026-06-02.md
  sessao_id: a034f978-7eb5-4fd6-8cbe-95ac4d4297aa
  data: "2026-06-02T20:00:00"
  hash_input: 07749f0fe29f10280113411f1ff7cae483840ed40e5ecc27a27faf8f84d5bf29
hash_content: 2d89926e4949e6f47cb38cb1bdaa9eae701ff9bdc637fe87821c56d58471db26
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.3.0", "higiene-distribuicao-self-contained", "backlog", "carry-over"]
---

## #04-executor / operador

### Carry-overs vivos da release v5.3.0 (backlog v5.4.0+) -- Prioridade: ver por item
- **Problema observado**: itens nao-bloqueantes herdados do fechamento da v5.3.0, registrados para os proximos passes.
- **Evidencia**: Pipeline A+ v5.3.0 (#10-Sentinel + #11-Review + #08-Staff) -- 1 release.
- **Sugestao de mudanca / lista**:
  - GAP-NEW-104 (P1): completar a varredura final de 0-PII sobre TODA a arvore (incl. registros historicos de decisao e fixtures) + ratificacao do operador ANTES de extrair o repo NOVO; residual de PII permanece so em REGISTROS HISTORICOS (rodapes de ADR, fixtures de teste) = BOUNDARY-STOP legitimo do #04 (a superficie de PRODUTO ja esta 0-PII).
  - GAP-NEW-105 / OBS-07-D (P2): popular cost e latency nos steps start/validate (hoje so emit/emit_terminal populam) para elevar a completude de telemetria do run de 28.57 por cento ao SLO 95 por cento, OU ajustar a metrica para steps elegiveis.
  - GAP-NEW-106 (P2, DEFER-HUMAN): 6 CVE medium no ambiente virtual (urllib3/idna/pip/pytest), 0 critica/0 alta, NENHUMA do delta; atualizar deps ao preparar a distribuicao.
  - GAP-NEW-107 (P3, DEFER-HUMAN): extrair repo NOVO de raiz propria SEM reaproveitar o historico git atual (commits contem memory/ e History/projects com PII); operacao de git = operador.
  - GAP-NEW-108 (P2, DEFER-HUMAN): rotacionar a chave de busca web fora-de-banda antes da distribuicao publica; o pacote versiona SO o exemplo de variavel de ambiente (placeholder vazio).
  - GAP-NEW-109 (P3, DEFER-HUMAN): 2 markers em repos-irmaos (clones git antigos) FORA do pacote e NAO-ancestrais -- irrelevantes a resolucao deterministica do root; nao tocar (R-02).
  - GAP-NEW-110 / OBS-07-B (P3): alias de leitura tolerante para o label legado de retrospectiva na leitura do safelog (1 dos 31 skips deliberados); candidato a v5.4.0+, sem reescrever o JSONL append-only.
  - GAP-NEW-111 (estrutural pos-passe): a SemConv OTel para sistemas agenticos segue em DRAFT (web 2026); os 3 esquemas OSS do #07 sao hedge; mapear atributos gen_ai quando estabilizar. Tambem: decompor agentes monoliticos (08-Staff acima do cap de decomposicao) e unificar as 2 taxonomias de ErrorCode (breaking -> vNext).
- **Adicionado em**: 2026-06-02 por #12-Retrospective v1 (release Pipeline A+ v5.3.0)
- **Status**: Pendente
  - Status: DEBT em 2026-07-03 (curadoria v6.1.0) - dono: operador; ciclo-alvo: REL-06 (distribuicao) - itens 104/106/107/108 em DEBT.md secao 1; 110 resolvido (alias); 105 em REL-06.5; 111 em REL-06.6

---
id: 79b94964-d9a7-4dd2-b394-322be9354881
tipo: gap
origem:
  projeto: slides
  arquivo: History-slides/12-Retrospective-slides/retrospective-slides.md
  sessao_id: b19d0f32-1831-42c3-997a-05e7a0b57327
  data: "2026-06-26T00:00:00"
  hash_input: 292cc896bf0ab99f0c4b260ce665f4d416f3322d8ad062455eea2e656512d37c
hash_content: 0d59b58b41a86751a4feacbfb6a03b0be857e313497b2c75fa1c0cc36f1de26d
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["slides", "v1.0.0", "agente-ia", "backlog", "04-executor", "03-plan"]
---

- [04-Executor / 03-Plan] Simetria de validadores por classe de risco -- Prioridade: Media
  - Problema observado: validator presente em image.query (anti-URL) mas AUSENTE em image.asset (id puro) abriu o unico achado MEDIO do ciclo Slides (FND-06-001, path-traversal por .svg fora do kit), pego so no #06-Security. A assimetria nasceu no #04 e o #03 nao prescreveu simetria.
  - Sugestao: clausula na checklist do #04 (e revisao do #03): ao adicionar validator a um campo de classe id/path/url, aplica-lo a TODOS os campos da mesma classe no mesmo schema; um teste deve adulterar cada campo e provar a rejeicao.
  - Evidencia: Slides v1.0.0 -- FND-06-001 (#06; corrigido em fase com defesa-em-profundidade no schema + KitResolver + 34 testes)
  - Status: Pendente
  - Status: DEBT em 2026-07-03 (curadoria v6.1.0) - dono: operador; ciclo-alvo: REL-06 - incorporar simetria de validadores por classe de risco a superficie v6 (executor/plan); espelhado em DEBT.md secao 4

---
id: c01ad647-0ee0-412a-9fcd-7ab1a5e0e833
tipo: gap
origem:
  projeto: Videos Agent
  arquivo: History-videos-agent/12-Retrospective-videos-agent/retrospective-v0.1.0-videos-agent.md
  sessao_id: 643ed839-7c3d-475a-b2f1-bf2b466ad6fb
  data: 2026-06-26
  hash_input: a388e35abc4023e5cf8263ae14ffb6fc279ea81de0dc6a1d29014d0fab032d53
hash_content: 45b1a138ccafc40d5e778c2877e274b170454703d7955fff1968a3cef24d3b92
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["videos-agent", "v0.1.0", "agente-ia", "backlog", "carry-over", "04-executor", "engine"]
---

## #04-executor / operador / engine

### Carry-overs vivos do ciclo Videos Agent v0.1.0 (release/operacional + tooling) -- Prioridade: ver por item
- Problema observado: itens nao-bloqueantes do fechamento #12 do videos-agent, roteados para o 1o uso real e para o engine.
- Evidencia: Videos Agent v0.1.0 (#10-Sentinel Dim 2.7=7.88 + #11-Review 80/100 + #08-Staff 8.5) -- 1 release.
- Sugestao de mudanca / lista:
  - GAP-003/VULN-001 (P1): register_checksum dos 6 binarios (ffmpeg/ffprobe/whisper-cli/auto-editor/ggml-small/ggml-base) -> manifesto sha256 preenchido; gate fail-closed (verify_all RS-005, cabeado por STAFF-001) bloqueia o 1o uso ate o empacotamento.
  - STAFF-002 (P1): isolamento/limpeza de saida por sessao (output/ por id-sanitizado + try/finally) para a 2a execucao nao sobrescrever a 1a nem vazar disco em 4 GB/i3.
  - STAFF-003 (P1): video sem audio / transcript vazio como caminho de negocio explicito com mensagem clara, nao erro cru.
  - GAP-002 (P2): structured-output schema-driven + retry-on-violation na CutList do revisor antes de apply_cuts, sem quebrar R-02.
  - GAP-001 (P3): tracing OTel GenAI local (exporter de arquivo; token/latencia/custo do revisor) + avaliar rodar a fase #07-Observability (pulada sem artefato/justificativa).
  - SSOT (P2): backfill de context.adrs (14 ADRs do plano), log_decisoes e stack consolidada no passaporte; impl-log 101->103 (o #12 ja sincronizou fases_concluidas/pipeline_position/artefatos).
  - Operador (P2): validacoes de release 3.4 (WER empirico small/base em video real PT) e 6.4 (smoke REAL cronometrado) -> movem CA-11/CA-12 de skip para pass.
  - ENGINE (P2): corrigir o glob de artifact_inventory.CANONICAL_ARTIFACTS para casar docs-report.md (nome plano), eliminando o falso-ausente do #09 no inventario consumido por #10a/#11/#12.
- Adicionado em: 2026-06-26 por #12-Retrospective (release Videos Agent v0.1.0)
- Status: Pendente
  - Status: DEBT em 2026-07-03 (curadoria v6.1.0) - dono: operador; ciclo-alvo: REL-06 - 1o uso real do videos-agent + glob docs-report na engine; espelhado em DEBT.md secao 4

---
id: 449c2421-1414-4cf8-8e3e-e62443080039
tipo: gap
origem:
  projeto: excelencia-agentes-v600
  arquivo: History-excelencia-agentes-v600/04-Executor-excelencia-agentes-v600/implementation-log-excelencia-agentes-v600.md
  sessao_id: 4bc0c2d1-9d54-4e05-bf8e-638f0adbd763
  data: "2026-07-01T00:00:00"
  hash_input: 9247e0d6162d23c0aa7b42cd23da19a03b95a3aea1c7e574d130b870d20c2590
hash_content: 0dc61ccb2eacde4234aebd891814e6e7b2985c7da341f6763437b35a6451c4fe
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.4.0", "rel-01", "excelencia-agentes-v600", "carry-over", "r-seq"]
---

﻿## excelencia-agentes-v600 / operador / roadmap

### Ciclo v6.0.0 "excelencia-agentes" executado ate #06 e NUNCA fechado (#07-#12 ausentes) -- Prioridade: Alta
- Problema observado: o ciclo excelencia-agentes-v600 implementou DE FATO os 10 macro-blocos MB-A..MB-J no engine (prompt_lint, anti_injection sem-eco, gate de profundidade por lentes, decomposicao 08-Staff, taxonomia ErrorCode espelhada, harness adversarial T1-T5, otel_genai/SLOs, artifact_inventory SSOT; ADR-046..ADR-055 canonizados; R-01 1034 -> 1146 testes), mas parou apos #06-Security: #07..#12 nunca rodaram, nenhuma licao foi gravada na memoria e a arvore History- ficou orfa na raiz do workspace (deletada na v5.4.0/REL-01.4 com esta entrada como preservacao R-SEQ).
- Carry-overs vivos do impl-log, nao capturados em nenhum outro lugar: (a) G02 sign-off de CONTEUDO do threat-model pendente (aprovado=False, ratificacao do operador); (b) D7 externalizar template do #04-Executor + re-trim 01a-e/01-brainstorm acima dos caps (baselineado p/ burn-down); (c) D8 camada-2 do gate de profundidade (flip do default p/ 1.2.0 + emissores 01b/01d gravando 1.2.0); (d) D9 promocao de error_code a campo-enum no SafeLog (breaking -> vNext); (e) D5 is_block_complete le o impl-log na RAIZ do projeto e nao no phase_dir (drift codigo <-> ADR-040); (f) drift 13-vs-14 RS no threat-model (alvo do lint MB-A).
- Meta-licao: ciclo LARGE sem fechamento formal = entregaveis no codigo mas aprendizado ZERO na memoria (o proprio motivo de o roadmap ter classificado a pasta como "orfa"). O escopo v6.0.0 daquele ciclo foi SUPERADO pelo roadmap-self-improving (REL-04 redesenha com subagents/skills nativos).
- Sugestao de mudanca: avaliar os carry-overs (a)-(f) no REL-02 (governanca/consolidacao) e REL-04 (redesign); nunca deletar arvore de ciclo sem antes verificar se o ciclo fechou (#12) e se as licoes foram gravadas.
- Evidencia: excelencia-agentes-v600/History-excelencia-agentes-v600/04-Executor-.../implementation-log (Registro de Desvios D1-D14 + Carry-overs herdados) -- 1 ciclo.
- Adicionado em: 2026-07-01 por REL-01.4 (v5.4.0, preservacao R-SEQ pre-DELETE)
- Status: Roteado -> REL-02/REL-04 (roadmap-self-improving)

---
id: 4fe3826a-2499-405c-8e30-87ec35e1486a
tipo: gap
origem:
  projeto: engine-v620
  arquivo: History-engine-v620/06-Review-engine-v620/review-report-engine-v620.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 11f9c50c32501de50cb5f012c60b3a45ab5bb3f6cc6b3b53aabbf2e9ebe9ebea
hash_content: 3663550550314ea6cbd3b25b65adf9e3483910179ca6dec9b1fb9218ec8a6e0f
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "backlog", "retrospective"]
---

- [orquestrador /pipeline + subagents] OBS-REV-04: frontmatters future-dated vs git (3o ciclo da familia relogio) -- Prioridade: P3/XS
  - Problema observado: implementation-log updated_at 2026-07-04T06:10 e security-report created_at 2026-07-04T09:30 alem dos commits reais (2026-07-03 21:02/22:08) e do relogio da fase 6 (22:17). O mecanismo CA-15 (relogio monotonico do cycle-gate) existe mas e opt-in, so detecta REGRESSAO vs baseline (nao future-dating) e nada manda o orquestrador passar --clock-baseline. 3a ocorrencia da familia (apoio-c3, memoria-v610, engine-v620).
  - Sugestao: (1) o orquestrador /pipeline SEMPRE passa --clock-baseline da avaliacao anterior ao cycle-gate; (2) bullet no protocolo dos subagents: created_at/updated_at vem do relogio do sistema (comando de data), nunca estimado.
  - Evidencia: Pipeline A+ v6.2.0 (engine-v620) -- OBS-REV-04 (#06-review) + recomendacao P3; retrospective secao 4 desvio 9.
  - Status: DEBT em 2026-07-03 (retrospective engine-v620) - dono: operador; ciclo-alvo: v6.3.0 - mandato --clock-baseline + relogio real nos subagents; espelhado em DEBT.md secao 8

---
id: 2e9e98ff-6f36-4779-a222-8ade5e968498
tipo: gap
origem:
  projeto: engine-v620
  arquivo: History-engine-v620/06-Review-engine-v620/review-report-engine-v620.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 11f9c50c32501de50cb5f012c60b3a45ab5bb3f6cc6b3b53aabbf2e9ebe9ebea
hash_content: fd3ed9e2f7b1f8268a2c6b6685c24dd3c60d007041205a9e3bebcf8ba0e29f50
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "backlog", "retrospective"]
---

- [processo G10 / implementation-log] OBS-REV-05: bloco executado pelo orquestrador sem trilha G10 no log -- Prioridade: P2/XS
  - Problema observado: o MB-7 (recalibracao cega, commit e47b4c4) foi executado na janela do orquestrador e ficou com ZERO entrada G10 no implementation-log (blocos gravados: 1-6 e 8) -- o bloco mais sensivel a governanca do ciclo e o unico sem trilha no log; a auditoria vive so nos 4 artefatos da recalibracao + mensagem de commit.
  - Sugestao: blocos executados fora do subagent executor (pelo orquestrador ou por skill) TAMBEM exigem entrada G10 por passo OU desvio global explicito no implementation-log do ciclo.
  - Evidencia: Pipeline A+ v6.2.0 (engine-v620) -- OBS-REV-05 (#06-review, media-baixa); retrospective secao 4 desvio 8.
  - Status: Aplicado em 2026-07-03 (retrospective engine-v620): regra canonizada no CONTRIBUTING secao 13 item 4 (trilha G10 obrigatoria para blocos de governanca executados pelo orquestrador); a trilha RETROATIVA do MB-7 + correcao do CA-25.commit_ref ficam mandatadas ao MB-9 deste ciclo (P2/XS da review) antes de o log virar History imutavel

---
id: 620a1f99-f2f8-4c8b-b176-d239d2102ddc
tipo: gap
origem:
  projeto: engine-v620
  arquivo: History-engine-v620/06-Review-engine-v620/review-report-engine-v620.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 11f9c50c32501de50cb5f012c60b3a45ab5bb3f6cc6b3b53aabbf2e9ebe9ebea
hash_content: 874f914a5f91d2670c984835732908fa73122a7f77cbcd903ae4ca58eafae706
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "backlog", "retrospective"]
---

- [engine/slo_report + tools/ci-local + tests] OBS-REV-06 + ACH-03: gate SLO enforcing inalcancavel por agregacao cumulativa + poluicao do safelog por pytest -- Prioridade: P2/S
  - Problema observado: (a) slo_report agrega o historico cumulativo inteiro sem flag de janela (--since inexistente) -- mesmo isolando a poluicao, o acumulado 26.11 por cento nunca converge abaixo do SLO 2 por cento e o gate 8/8 fica report-only para sempre sem criterio de flip registrado; (b) rodadas da suite gravam ~8 entradas/rodada no safelog real (testes de _cycle_gate/auto_handoff logando no destino cross-projeto default), contaminando failure-rate e completeness que o proprio relatorio publica.
  - Sugestao: (1) flag --since/por-release no calculo de SLO; (2) isolar PIPELINE_PROJECT_PATH na suite via conftest; (3) criterio objetivo registrado de flip-to-enforcing (ex.: N ciclos com a janela dentro do SLO apos o isolamento). Triagem da retrospective: NAO aplicado no ciclo -- mexeria em suite ja revisada fora de CA (custo/risco > beneficio na fase 7).
  - Evidencia: Pipeline A+ v6.2.0 (engine-v620) -- OBS-REV-06 (#06-review) + ACH-03 (#05-security, eco) + observacao fiel do passo 4.2; retrospective secao 4 desvios 11 e 12.
  - Status: DEBT em 2026-07-03 (retrospective engine-v620) - dono: operador; ciclo-alvo: v6.3.0 - janela de medicao + isolamento da suite + criterio de flip; espelhado em DEBT.md secao 8

---
id: 6eb490c2-c85d-4a48-b5a3-de0fd3feb0ad
tipo: gap
origem:
  projeto: engine-v620
  arquivo: History-engine-v620/05-Verify-engine-v620/test-report-engine-v620.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 82270f2852fe4db7094ab1a78bcc4024e144c7771bfa10ca929a29a8d8454131
hash_content: 88a7ad91135561700c4b7f7962803ab6a47672e8c6db383ef7c6a74c2497ba27
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "backlog", "retrospective"]
---

- [tests/test_layout_config + tests/test_scoring_lockstep] L1-v620: cobertura dos 2 modulos-SSOT novos abaixo de 85 por cento -- Prioridade: P3/S
  - Problema observado: engine/config.py 77 por cento e engine/scoring.py 75 por cento -- misses exatamente nos ramos negativos do _validate() de import (peso nao-canonico, label invalido, prefixo malformado), os guards que protegem layout e pesos Dim 2.7. Unica lacuna de cobertura NOVA do ciclo (memory_reader ja subiu 76 para 90).
  - Sugestao: ~6 testes negativos exercitando os ramos de rejeicao do _validate() de cada modulo.
  - Evidencia: Pipeline A+ v6.2.0 (engine-v620) -- L1 (#05-verify-test), confirmado pelo #06-review (recomendacao P3).
  - Status: DEBT em 2026-07-03 (retrospective engine-v620) - dono: operador; ciclo-alvo: v6.3.0 - ~6 testes negativos; espelhado em DEBT.md secao 8
