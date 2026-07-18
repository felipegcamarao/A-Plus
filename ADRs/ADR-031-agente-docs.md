# ADR-031 — `#09-Docs-Agent` canonizado (top-level OPCIONAL, F44-05)

**Status:** Aceito | **Data:** 2026-05-27 | **Pipeline:** A+ v4.4.0
**Canonizado em:** v4.4.0 (Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0)
**Refina / Relaciona:** [[ADR-018]] (`_validate_handoff` cobertura 100%); [[ADR-021]] (Claude Code primário); [[ADR-030]] (`#07-Observability` pareceiro top-level); [[ADR-006]] (`SafeLogEntry` campos PROIBIDOS)
**Esboço original:** `History/drafts/ADR-029-draft.md` (2026-05-27) — renumerado em Bloco 13 (colisão ADR-025/026 v4.2.1)

---

## Contexto

A Pipeline A+ até v4.3.0 não tinha agente canônico dedicado a **geração de
documentação polida do produto entregue** (não da Pipeline em si). Cobertura
ad-hoc espalhada:

- `#04-Executor-Agent` registra mudanças no `implementation-log.md` (SSOT) mas
  NÃO produz README/CHANGELOG navegáveis para o cliente final.
- `#08-Staff-Agent` revisa qualidade técnica do entregue (score sênior +
  bloqueios), mas NÃO entrega artefatos de docs canônicos — apenas
  recomendações textuais no relatório.
- `#12-Retrospective-Agent` extrai lições para `memory/` (processo da
  Pipeline), NÃO docs do produto.
- Projetos-cliente (Projeto-A v7, Projeto-B agente de conteúdo v0.3, Projeto-C sanitizador v1.1)
  chegam à entrega com README desatualizado em 1-3 sprints e CHANGELOG
  inconsistente entre implementação real e relatório textual.

Gap canônico **G-AGT-02** identificado em Sentinel Audit #5/6/7: produtos
entregues por projetos da era v4.2.0 saem com README escrito ad-hoc pelo
operador (média 0.5-1.5 PD por projeto) e CHANGELOG opcional/ausente. Quando
o operador omite CHANGELOG, audits posteriores precisam reconstituir histórico
a partir de `git log`/`implementation-log.md` (1-2 PD adicionais por audit).

Cláusula **F44-05** do escopo `escopo-pipeline-a-plus-evolucao-v43-v45.md`
mandata criação do agente como **prescritivo + template + scan** (NÃO invoca
LLM externo) com geração de 4 artefatos canônicos: `README.md` (pt-BR +
Overview EN básico), `CHANGELOG.md` (Keep-a-Changelog v1.1.0), `release-notes-v[X.Y.Z].md`
e `docs/architecture.mmd` (≥1 Mermaid: flowchart / sequence / ERD).

Risco arquitetural identificado no Threat Model (RS-PA-010 importante): se o
agente puder editar `ADRs/`, pode falsificar histórico de decisões para
"consertar" CHANGELOG retrospectivamente — quebrando R-08 do escopo §9
(não-contradição docs). Mitigação canônica: **READ-ONLY ESTRITO** sobre
`ADRs/` enforced em 2 camadas (cláusula textual no `.md` do agente + guard
Python `_guard_against_adrs_write` em `_docs_generator.py`).

---

## Decisão

Criar `agents/09-docs/09-Docs-Agent.md` como **agente top-level OPCIONAL** posicionado
canônicamente **após `#08-Staff` e antes de `#10-Sentinel`**. Características
invariantes:

1. **NÃO invoca LLM externo** — agente é prescritivo + template + scan de
   `implementation-log.md` via `Read`. Templates manuais em `_docs_generator.py`
   substituem placeholders via `str.replace()`. R-02 custo zero adicional
   preservado.
2. **Produz `DocsReportSchema`** (Pydantic v2, `extra="forbid"` LITERAL — R-08)
   com 7 campos canônicos: `project_slug` (regex slug), `readme_path`,
   `changelog_path`, `release_notes_path`, `mermaid_diagrams` (cap 5 —
   `MermaidDiagramEntry` sub-schema), `docs_artifacts` (cap 20), `generated_at`.
3. **Gera 4 artefatos canônicos** via helper `_docs_generator.py`: `README.md`
   (≥80 linhas pt-BR + sub-seção Overview EN), `CHANGELOG.md` (Keep-a-Changelog
   v1.1.0 com 6 sub-headings Added/Changed/Deprecated/Removed/Fixed/Security),
   `release-notes-v[X.Y.Z].md` (wikilinks `[[ADR-XXX]]`), `docs/architecture.mmd`
   (1 dos 3 templates Mermaid: flowchart / sequence / erd).
4. **OPCIONAL no fluxo Greenfield** — skip justificado no `context.md`
   (cláusula §13.11 OPT-IN POR ROTEAMENTO) preserva backward-compat (R-12).
   Não bloqueia avanço para `#10-Sentinel`.
5. **READ-ONLY ESTRITO sobre `ADRs/`** (RS-PA-010 importante — cláusula §13.10)
   em 2 camadas: (1) cláusula textual literal no `.md` do agente; (2) guard
   Python `_guard_against_adrs_write(path)` em `_docs_generator.py` resolve
   path absoluto e levanta `PermissionError` se `"ADRs"` aparece em `.parts`.
   Wikilinks `[[ADR-XXX]]` em README são REFERÊNCIA textual, NÃO escrita —
   permitidos.
6. **SSOT INVERTIDA** (mitigação R-08 escopo §9): `#09-Docs` LÊ
   `implementation-log.md` como fonte única da verdade para gerar
   `CHANGELOG`/`release-notes`, NUNCA ESCREVE em `implementation-log.md`. Drift
   entre docs e log é resolvido sempre em favor do log. Documentado
   literalmente em `agents/09-docs/09-Docs-Agent.md` (REGRA 3 + cláusula inviolável).
7. **`_validate_handoff.validate_artifact` pre-write** ([[ADR-018]] cobertura
   100%) antes de gravar `docs-report.md` ou emitir `HandoffSchema` para
   `#10-Sentinel`.
8. **Entry `"09-docs"`** em `auto_handoff._CANONICAL_AGENT_PREFIXES` (RS-PA-015)
   — permite que SafeLog aceite o nome canônico do agente; entry `"09-docs"`
   também adicionada em `safelog_schema.AGENT_NAMES` Literal (janela única com
   `"07-observability"` do Bloco 06).
9. **R-07 estrito — pt-BR + EN básico apenas** (cláusula §5.5 fora-do-escopo):
   multi-idioma extra (espanhol, francês, alemão, japonês, etc.) é REJEITADO
   via `ValueError` em `generate_readme(language=...)`. Cláusula gravada no
   docstring de `_docs_generator.py`.

---

## Alternativas

### Estender `#08-Staff-Agent` com responsabilidade de gerar docs

- Reuso máximo do agente existente.
- **Rejeitado** porque dilui foco do Staff Reviewer (revisão sênior generalista
  bloqueante); Staff deve permanecer não-produtor (só avalia); aumenta cap
  orçamentário do Staff handoff acima de 2500 tokens; mistura "avaliação" com
  "produção" violando single-responsibility.

### Integrar Notion API / Linear API / Confluence como SaaS canônicos

- Docs hospedadas com tooling pronto.
- **Rejeitado** porque quebra **R-02 custo zero** (planos pagos / API quotas);
  fora-do-escopo `§5.5`; cria vendor lock-in com SaaS proprietários; viola
  política da organização de hosting (Notion não é Railway). Docs canônicas são
  **local-first .md** versionados no repo do projeto-cliente.

### Multi-idioma extra (5 línguas — es/fr/de/ja/zh) com tradução automática via LLM

- Cobertura internacional.
- **Rejeitado** porque quebra **R-02 custo zero** (LLM calls); explosão de
  combinações de testes (5 línguas × 4 artefatos = 20 outputs); manutenção
  exponencial; risco de drift entre traduções; **escopo §5.5 fora-do-escopo**
  explícito. R-07 fixa pt-BR + sub-seção Overview EN básico apenas.

### Geração de docs via `git log` + commits parsing (sem agente)

- Reuso de fonte git.
- **Rejeitado** porque projetos da era v4.x podem não ser repos git no estágio
  v4.4.0 (cláusula §13 do escopo Pipeline reconhece workspaces não-git);
  `implementation-log.md` é SSOT mais rico (registra decisões, RS, ADRs) do
  que mensagens de commit; agente prescritivo entrega artefatos imediatamente
  sem depender de hooks git.

---

## Invariantes

- **INV-031-01** — READ-ONLY ADRs/: `_guard_against_adrs_write(path)` levanta
  `PermissionError` para QUALQUER path cuja resolução absoluta contenha o
  segmento `"ADRs"` em `.parts`. Wikilinks `[[ADR-XXX]]` em conteúdo textual
  NÃO chamam o guard — referência ≠ escrita. Cobertura: eval suite
  `test_docs_agent_readonly.py` com 6 casos (direto / aninhado / traversal /
  wikilink-aceito / safelog-warning / composição `build_docs_report`).
- **INV-031-02** — SSOT INVERTIDA: `#09-Docs` invoca `Read` em
  `implementation-log.md` mas NUNCA `Write`/`Edit`. Diff `implementation-log.md`
  antes/depois da invocação de `#09-Docs` em projeto-alvo = vazio. Drift entre
  `CHANGELOG.md` (produzido por `#09`) e `implementation-log.md` (escrito por
  `#04`) é resolvido sempre em favor do log (regra explícita no
  `agents/09-docs/09-Docs-Agent.md` § REGRA 3).
- **INV-031-03** — pt-BR + EN básico apenas: `generate_readme(language=L)`
  aceita `L="pt-BR"` (default) e REJEITA via `ValueError(R-07 violation)`
  qualquer outro valor (es/fr/de/ja/zh/en-US/etc.). Sub-seção Overview EN
  básico (5-10 linhas) é embutida no template `README_TEMPLATE_PTBR` — NÃO
  controlada por flag de língua.
- **INV-031-04** — `extra="forbid"` LITERAL (R-08 / §13.3): `DocsReportSchema`
  e `MermaidDiagramEntry` herdam `StrictModel` com `model_config = ConfigDict(extra="forbid")`
  LITERAL gravado no código (NÃO inferido). Adversarial: payload com
  `prompt_content="..."` (campo PROIBIDO em SafeLog — R-06) é rejeitado com
  `ValidationError` ANTES de qualquer escrita ou emit.
- **INV-031-05** — Protocolo 3 Zonas LITERAL (RS-PA-002 / §13.4):
  `agents/09-docs/09-Docs-Agent.md` embute LITERALMENTE o bloco "PROTOCOLO DAS 3
  ZONAS ESTRUTURAIS" de `engine/schemas/isolation_protocol.md` (seção
  REGRA LITERAL) — sem parafrasear, sem traduzir, sem renomear tags
  `<project_context>`, `<web_result>`, `<project_memory>`. Verificado via grep
  textual no DoD-7-D3-02.

---

## Consequências positivas

- **Qualidade de docs consistente** entre projetos-cliente — README sempre
  ≥80 linhas com 3 seções canônicas (Visão Geral / Setup / Arquitetura) +
  Overview EN básico; CHANGELOG sempre Keep-a-Changelog v1.1.0 com 6
  sub-headings.
- **SSOT INVERTIDA** elimina classe inteira de drift "docs contradiz
  implementation-log" (incidente recorrente em audits de projetos da era v4.x).
- **READ-ONLY ADRs/** enforced em 2 camadas (textual + Python guard) elimina
  classe inteira de "agente falsifica decisão arquitetural" — RS-PA-010
  mitigado de forma binária.
- **Custo $0 adicional** (R-02): templates manuais + sem LLM call + sem deps
  novas (stdlib + Pydantic v2 pré-existente).
- **Backward-compat preservada** (R-12): `#09` é OPCIONAL — Greenfield Projects
  e migrações de v4.2.0 não bloqueadas.

---

## Consequências negativas

- **+1 agente `.md`** (`agents/09-docs/09-Docs-Agent.md` ≥200 linhas) + **+1 schema**
  (`docs_report_schema.py`) + **+1 helper** (`_docs_generator.py`) +
  **+3 suítes de teste** (schema + generator + readonly adversarial) — aumenta
  superfície de manutenção em ~1.5 KB de código + ~6 testes/release.
- **Templates manuais via `str.replace()`** (R-02) são menos flexíveis que
  Jinja2 — adicionar nova seção exige editar template literal (não há
  herança/macros). Aceitável dado escopo limitado (4 artefatos canônicos).
- **Skip rate sistemático** em projetos Greenfield pode tornar `#09` vestigial
  — métrica medida no Audit #9 (6 meses pós-release).

---

## Custo PD

- **Plano original:** 14-20 horas reais (sub-plano `07-agente-docs.md`
  frontmatter `estimativa`).
- **Real (HÍBRIDO POLISH-DRIVEN com resíduos do paralelo abortado):** ~3-4h
  Opus sequencial (auditoria binária + delta carry-over AGENT_NAMES + ADR-031
  draft + fixture smoke real + log update + memória de projeto). Multiplicador
  economia ≈ 4-5× via preservação de resíduos auditados (mesma economia padrão
  dos Blocos 04/05/06).
- **Distribuição:** 60% auditoria binária resíduos (validação grep + pytest);
  20% janelas únicas (AGENT_NAMES safelog); 20% draft ADR + fixture smoke real
  + log.
- **Canonização final ADR-031** (este Bloco 13): +1h Opus.

---

## Rollback

`#09-Docs-Agent` é OPCIONAL no fluxo — rollback nativo via skip + remoção:

1. Deletar `agents/09-docs/09-Docs-Agent.md` (top-level).
2. Deletar `engine/helpers/_docs_generator.py`.
3. Deletar `engine/schemas/docs_report_schema.py`.
4. Deletar 3 suítes `tests/agents/test_docs_*.py` +
   `tests/schemas/test_docs_report_schema.py`.
5. Remover entries `"09-docs"` de `auto_handoff._CANONICAL_AGENT_PREFIXES` e
   `safelog_schema.AGENT_NAMES`.
6. Projetos Greenfield e migrações v4.2.0→v4.4.0 NÃO afetados (R-12
   backward-compat — `#09` é opt-in por roteamento).
7. Carry-over: se ADR-031 já foi canonizado em `tech-decisions.md` (Bloco 13),
   criar um novo ADR superseder (próximo slot livre — placeholder `ADR-NNN supersedes ADR-031`)
   em vez de deletar o ADR.

Custo de rollback estimado: ≤ 1h (deletes + grep cleanup).

---

## Critério de revisão

Revisitar ADR-031 quando:

- **6 meses após release v4.4.0** (data-driven check-in obrigatório).
- **3 projetos-cliente passarem pela Pipeline e ≥2/3 skiparem `#09-Docs`**
  (skip rate ≥ 66%) — sinal forte de que o agente é vestigial; reposicionar
  como sub-tarefa interna de `#08-Staff-Agent` ou descontinuar.
- **Score Dim 2.7.4 (Meta-Harness Maturity) cair abaixo de 9.0 no Sentinel
  Audit #9** — indica entropia da promoção de `#09` a top-level; reconsiderar
  com ADR de revisão.
- **README/CHANGELOG/release-notes gerados pelo `#09` forem rejeitados
  sistematicamente pelo cliente final** em ≥3 projetos — sinal de baixa
  qualidade dos templates; iterar `_docs_generator.py` em v4.5.0 ou descontinuar.
- **Aparecer ferramenta canônica da organização (Notion-Linear-Confluence — fora do veto
  atual)** que cubra docs hospedadas com custo zero ou já-pago — revisitar
  alternativa REJEITADA.

Critério forte de promoção definitiva: Sentinel Audit #9 (após Bloco 14) com
`Score Dim 2.7.4 ≥ 9.20` **e** GR-44-08 verde em ≥1 projeto real fora do
`_test_fixture/` (preferivelmente o Projeto-A v7 ou o Projeto-B agente de conteúdo v0.4.0).

---

*ADR canonizado por: `04-Executor-Agent` em Bloco 13 — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação textual operador: 2026-05-27 (cohort 5 ADRs via AskUserQuestion — Caminho B → A).*
