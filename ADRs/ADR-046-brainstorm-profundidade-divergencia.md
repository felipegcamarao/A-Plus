# ADR-046 — Brainstorm: restauração de profundidade + motor de divergência/criatividade + gate de profundidade + pesquisa como enriquecimento

**Status:** Aceito | **Data:** 2026-06-02 | **Pipeline:** A+ v5.4.0
**Refina / Replica:** [[ADR-009]] (decomposição do monólito v2.3.0 em 01a..01e — este ADR repara um efeito colateral dela) · [[ADR-027]] (caps ≤200 ln/<5 KB — a causa-raiz da perda; resolvido via banco externo) · [[ADR-024]] (gates de confirmação textual — este ADR adiciona um gate de PROFUNDIDADE ortogonal ao de consentimento) · [[ADR-007]] (memória procedural — reponderada: curto-circuita só match exato)

---

## Contexto

Diagnóstico do <operador> em 2026-06-02: o "Brainstorm profundo" passou a **perguntar
menos, enriquecer menos e trazer menos ideias novas/criativas/disruptivas**. Cinco
causas confirmadas por inspeção do código:

- **(a)** Os sub-agentes viraram esqueletos: só `01a-captura.md` tinha piso mínimo
  concreto (5 perguntas). `01b-deep-dive.md` tinha a tabela de dimensões (2.1–2.7) e
  **ZERO perguntas concretas** — só "Formule perguntas estratégicas". Profundidade
  100% por improviso.
- **(b)** Causa-raiz de (a): o split ([[ADR-009]]) + os caps ([[ADR-027]]) espremeram
  o conteúdo. O monólito v2.3.0 (~62 KB) trazia bancos de perguntas ricos por
  dimensão; ao caber em <5 KB/sub-agente, os bancos foram cortados (antipadrão DESV-03
  — aditividade verbosa QUEBRA caps).
- **(c)** O pipeline era **100% convergente** (captura → elicitação → validação →
  refino → entregável). Nenhuma fase manda **gerar alternativas / desafiar premissas /
  desenhar a versão disruptiva**. Pior: `01c-pesquisa.md` enquadrava a busca web como
  **custo a minimizar** ("evita pesquisar", "pular sem busca", "priorize a memória
  para evitar a busca"). O agente "Brainstorm" elicitava e validava — não fazia
  brainstorm.
- **(d)** Os gates ([[ADR-024]]) medem **CONSENTIMENTO** ("sim, avançar"), não
  **PROFUNDIDADE**. Uma fase rasa passa igual a uma profunda.
- **(e)** Modo Delta + orquestração em sessão única (auto-handoff) relaxam o
  questionamento por design.

Restrição: o split ([[ADR-009]]) e os caps ([[ADR-027]]) NÃO podem ser revertidos
(quebrariam `R-01`/decomposição). A profundidade precisa voltar **sem** reinflar os
sub-agentes.

---

## Decisão

1. **Banco externo de perguntas + lentes** — criar `agents/01-brainstorm/_banco-perguntas.md`
   (documento de DADOS, fora do cap de sub-agente). Restaura o piso mínimo por dimensão
   (2.1–2.7) do monólito v2.3.0 (recuperado do git) + critério de exaustão + feature-creep
   detector. Os sub-agentes ficam enxutos e **referenciam** o banco (resolve (a)/(b)).
2. **Motor de divergência/criatividade no 01b** — sub-rotina OBRIGATÓRIA após as
   dimensões e antes do gate 1b→1c: aplicar **≥3 lentes criativas** (`inversao`,
   `analogia_setor`, `versao_10x`, `restricao_radical`, `combinacao`,
   `premissa_a_derrubar`), gerar **≥3 alternativas** e desafiar **≥2 premissas**
   (resolve (c)). Sem nova fase, sem renumeração (escolha de fronteira do <operador>).
3. **Estado:** campo aditivo opcional `alternativas_geradas: list[AlternativaEntry]`
   em `BrainstormStateSchema` (schema_version 1.0.0→1.1.0; Literal mantém ambos —
   backward-compat). Torna a criatividade **auditável**.
4. **Gate de PROFUNDIDADE machine-checkable** — o orquestrador BLOQUEIA 1b→1c se
   `len(state.alternativas_geradas) < 3`, **independente** do consentimento textual
   (resolve (d)). Vale também em Modo Delta (resolve (e)).
5. **Pesquisa como ENRIQUECIMENTO** — `01c-pesquisa.md` reposicionado: a busca web
   (Tavily primário + DDG fallback, já existente em `helpers/web_search.py`) é motor de
   descoberta/validação, com **piso** (≥1 busca havendo pergunta aberta) e teto de
   custo (≤7). Memória ([[ADR-007]]) curto-circuita só **match exato** (resolve (c)).

---

## Alternativas

### Reinflar os sub-agentes com os bancos inline
- **Rejeitada:** estoura os caps [[ADR-027]] e re-dispara o DESV-03. O banco externo
  entrega a riqueza sem violar o cap.

### Criar uma nova fase dedicada de divergência (ex.: `01b2-divergencia`)
- **Rejeitada (fronteira ratificada pelo <operador>):** exigiria mudar o enum
  `FaseBrainstorm`, o roteamento, um novo gate de confirmação e um eval-scaffold novo —
  blast-radius alto. A sub-rotina dentro do 01b entrega o mesmo valor com campo aditivo.

### Gate de profundidade só por prosa (sem campo no estado)
- **Rejeitada:** não seria machine-checkable; recairia em (d). O piso em
  `alternativas_geradas` torna o gate determinístico e testável.

---

## Invariantes

- **INV-046-01** — `01b` lê `_banco-perguntas.md` ANTES da 1ª dimensão; "Formule
  perguntas estratégicas" sem o banco é violação (regressão diagnosticada).
- **INV-046-02** — transição 1b→1c exige `len(alternativas_geradas) >= 3` por lentes
  distintas — gate de PROFUNDIDADE, ortogonal ao gate de consentimento [[ADR-024]].
- **INV-046-03** — `alternativas_geradas` é aditivo/opcional; estados "1.0.0" legados
  permanecem válidos.
- **INV-046-04** — em `01c`, a memória só dispensa a busca em correspondência EXATA;
  pergunta aberta ⇒ pesquisa (enriquecimento é o default; "minimizar" é antipadrão).
- **INV-046-05** — o gate de profundidade NÃO é pulado em Modo Delta nem em sessão
  única/auto-handoff.

---

## Consequências positivas

- Profundidade e criatividade voltam com **piso estrutural** (não dependem de improviso).
- Sub-agentes seguem dentro do cap [[ADR-027]] (riqueza mora no banco externo).
- O gate de profundidade é binário/testável — combate direto à causa (d).
- Pesquisa web volta a enriquecer (Tavily já existe; só estava desincentivada).

## Consequências negativas

- Brainstorm fica mais longo (mais perguntas + divergência) — intencional; é o objetivo.
- Mais um arquivo (`_banco-perguntas.md`) a manter sincronizado com as dimensões.
- O piso "≥3 alternativas" é uma heurística; pode ser afinado pelo critério de revisão.

---

## Custo PD

- **Estimado:** ~1.0 PD (banco + edição de 01b/01c/orquestrador + campo de schema + testes).
- **Real (v5.4.0, sessão única Opus 4.8):** banco + `AlternativaEntry`/`LenteCriativa`
  + gate no orquestrador + reposicionamento do 01c + `test_decomp_brainstorm.py` +
  teste de schema; `R-01` zero-regressão.

---

## Rollback

1. Reverter o gate de profundidade no orquestrador (volta ao gate só de consentimento).
2. Remover `alternativas_geradas`/`AlternativaEntry`/`LenteCriativa` do schema + testes.
3. Restaurar o texto de 01b/01c/`_banco-perguntas.md` ao estado v5.3.0. Registrar no `CHANGELOG.md`.

---

## Critério de revisão

Cláusula [[ADR-009]] (score do escopo medido pelo #12-Retrospective em 3 projetos
consecutivos). Se o piso "≥3 alternativas" gerar ruído (alternativas de baixo valor só
para passar no gate), recalibrar o piso ou exigir lentes distintas obrigatórias.
Confirmação canônica no gate executável `tests/agents/test_decomp_brainstorm.py`.

---

*ADR criado por `04-Executor-Agent` (correção dirigida pelo <operador>) — Pipeline A+ v5.4.0. Fonte do diagnóstico: sessão de 2026-06-02. Bancos restaurados de `History/archive-agents/01-Brainstorm-Agent.v2.3.0.md.archive` (git).*
