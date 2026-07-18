# ADR-040 — Roteamento de Outputs por Projeto: `phase_dir` como SSOT (`History-[X]/NN-Nome-[X]/`)

**Status:** Aceito | **Data:** 2026-05-31 | **Pipeline:** A+ v5.2.0 | **Canonizado em:** v5.2.1 (Bloco MB-01 — backfill Nygard físico; fonte de precedência = `implementation-log` do #04-Executor v5.2.0)
**Refina / Replica:** [[ADR-037]] (`_paths.py` é a SSOT de caminhos ancorada no marker — este ADR adiciona os resolvers de projeto/fase) · [[ADR-034]] (taxonomia top-level — `<slug>/` é um domínio de projeto, não top-level)

---

## Contexto

Na v5.2.0, **11 dos 13 agentes** salvavam artefatos-de-fase na **raiz plana** da pasta
do projeto via o placeholder `'<projeto>/'`, e `_paths.py` **não possuía** resolver
de projeto/fase. Sem uma SSOT de roteamento por fase, os artefatos de execução
(passaporte, escopo, plano, impl-log, relatórios, handoffs) **poluíam o repo-core** —
a métrica central do projeto `roteamento-outputs-higiene` era justamente provar
zero-poluição.

O <operador> ratificou duas decisões de fronteira: **(B)** passaporte/impl-log nascem em
`History-[X]/<fase>-[X]/`; **(A)** naming de fase **capitalizado** (`08-Staff`, não
`08-staff`). Risco de segurança: um `slug` não-sanitizado habilitaria **path-traversal**
(RS-RT-001) se concatenado direto em um caminho.

---

## Decisão

Tornar `_paths.py` a **SSOT de roteamento por projeto/fase** (R-07), expondo resolvers
**puros** (sem efeito colateral):

1. `project_dir(slug)` → `A+ AGENTS/<slug>`
2. `project_history_dir(slug)` → `A+ AGENTS/<slug>/History-<slug>`
3. `phase_dir(slug, fase_label)` → `History-<slug>/<NN-Nome>-<slug>` via a constante
   **`PHASE_LABELS`** (dict id-do-agente → Nome capitalizado; 13 entradas 00..12),
   SSOT explícita e determinística do naming (NÃO derivada de parsing de nome de
   arquivo).
4. `ensure_project_scaffold(slug)` → ÚNICA função com `mkdir` (idempotente,
   `exist_ok=True`), consumida pelo #00-Brief.

O `slug_validator` (`^[a-z0-9-]+$`, ADR-008) é aplicado **DENTRO** dos resolvers,
ANTES de compor qualquer pasta — defesa anti path-traversal na **fronteira** da SSOT
(RS-RT-001). Tudo resolve via `find_workspace_root()` (`.workspace-marker.json`),
**zero path absoluto hardcoded**.

Fronteira: roteia **ARTEFATOS-DE-FASE**; NÃO roteia código-fonte (`tests/`) nem
cross-projeto (`memory/`, `engine/safelog.jsonl` — ver [[ADR-041]]).

---

## Alternativas

### Manter o placeholder `'<projeto>/'` na raiz plana
- **Rejeitada:** perpetua a poluição e não cria SSOT; o gate zero-poluição não teria
  como ser binário.

### Derivar `PHASE_LABELS` de parsing do nome do arquivo do agente
- **Rejeitada:** acopla o naming a heurística frágil e remove a SSOT explícita; a
  constante é auditável e estável a renomeações.

### Aplicar `slug_validator` no caller (cada agente)
- **Rejeitada:** espalha a defesa por 13+ call-sites; centralizar no resolver garante
  a invariante (RS-RT-001) na fronteira única.

---

## Invariantes

- **INV-040-01** — `phase_dir`/`project_dir`/`project_history_dir` são **resolvers
  PUROS**: nunca criam diretório (o `mkdir` vive só em `ensure_project_scaffold`).
- **INV-040-02** — `slug` é validado (`slug_validator`) **antes** de compor qualquer
  pasta — nenhum caractere fora de `^[a-z0-9-]+$`, nenhum `..`, nenhuma barra.
- **INV-040-03** — `PHASE_LABELS` é a SSOT do naming `NN-Nome`; `fase_label`
  desconhecido ⇒ `ValueError` (nenhum caller compõe paths de fase à mão).
- **INV-040-04** — Só artefatos-de-fase roteiam; `memory/` e `engine/safelog.jsonl`
  são **CROSS-PROJETO** e NUNCA entram na pasta do projeto.

---

## Consequências positivas

- `_paths` vira a única fonte de verdade de roteamento; toda execução futura escreve
  em `X/History-[X]/`.
- Gate zero-poluição passa a ser **binário** (scan por artefato-de-fase fora de
  `History-[X]/`).
- Defesa anti path-traversal garantida na fronteira (slug_validator no resolver).
- Repo relocável; um único ponto resolve todos os caminhos (anti-drift, R-07).

---

## Consequências negativas

- Edição da instrução de save em 13 agentes + sub-agentes (superfície ampla, mitigada
  por inventário congelado).
- Acopla os agentes a `_paths.phase_dir` (intencional — objetivo SSOT do R-07).

---

## Custo PD

- **Estimado:** ~1.5 PD (resolvers + PHASE_LABELS + migração dos 13 agentes + testes).
- **Real (v5.2.0, sessão única Opus 4.8):** parte do cohort MB-01..MB-08; resolvers +
  29 testes `test_paths.py` verdes; migração dos 13 agentes net-zero onde capped
  (DESV-03). Canonização Nygard retroativa em v5.2.1 = custo marginal (escrita do ADR).

---

## Rollback

1. **Reverter a instrução de save** dos agentes para o placeholder anterior (sem
   perder os resolvers — eles ficam disponíveis mas não-usados).
2. **Remover os resolvers** `project_dir`/`phase_dir`/`ensure_project_scaffold` de
   `_paths.py` + os testes associados — volta ao estado v5.0.0 (raiz plana). Decisão
   registrada em `CHANGELOG.md`.

---

## Critério de revisão

Revisar se surgir necessidade de rotear artefatos que **NÃO** sejam de fase, ou se
`PHASE_LABELS` exigir mudança a cada novo agente (sinal de que o naming precisa de
outra estratégia). Confirmação canônica no gate executável `test_zero_poluicao.py`
(GR-V52-02) e no Sentinel Audit (subscore 2.7 — meta-harness de roteamento).

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1 (Higiene & Canonização de ADR). Decisão original tomada e implementada na v5.2.0 (delta de roteamento de outputs); fonte de precedência = `implementation-log-roteamento-outputs-higiene.md` (SSOT). Fecha parte de GAP-NEW-096.*
