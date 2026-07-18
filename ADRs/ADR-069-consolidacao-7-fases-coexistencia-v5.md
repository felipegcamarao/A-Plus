# ADR-069 — Consolidação 13→7 fases por coexistência versionada (v6 escreve, v5 lê)

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v6.0.0 (REL-04.4 do roadmap-self-improving, ciclo `redesign-v600`)
**Invoca o critério de revisão de:** [[ADR-036]] (migração atômica 2-camadas — exceção explícita a INV-036-02) · **Relaciona:** [[ADR-039]] (descarte híbrido), [[ADR-043]] (paths self-contained), [[ADR-067]] (suíte dinâmica), [[ADR-073]] (orquestrador 7 fases)

> Fecha **PR-33** (consolidar 13→7 fases + skills) na engine, preservando a compat
> de leitura dos artefatos v5 e a suíte de eval v5 (condição de PARIDADE, REL-04.8).

---

## Contexto

O redesign v6 consolida as 13 fases v5 em **7** (spec = 00+01; verify = 05∥06;
review = 08+11; observability/docs/sentinel viram skills). A pergunta de engenharia:
**como migrar `PHASE_LABELS`** (a SSOT do naming `NN-Nome`, lockstep com
`safelog_schema.AGENT_NAMES`, `auto_handoff`, `_docs_generator.SEQUENCE_SPEC`,
`prompt_lint`)?

Medição do blast-radius (2026-07-02): **163 arquivos de teste/fixture** referenciam os
nomes de fase v5 — 16 diretórios de eval `tests/agents/NN-*-eval/`, os `.runs` semânticos,
e dezenas de fixtures. Mutar `PHASE_LABELS` de 13→7 in-place exigiria editar 100+ testes
estruturais e **destruiria a suíte de eval v5** — a mesma que o REL-03 construiu para
provar PARIDADE de qualidade antes de arquivar a v5. Isso viola o critério do ADR-067
(">2 testes estruturais editados = a regra falhou") — que é, por sinal, o próprio aceite
do REL-04.4.

## Decisão

**Coexistência versionada, não mutação in-place.** As duas realidades convivem:

1. **Camada de LEITURA/ROTEAMENTO v5 (legada) — `PHASE_LABELS` (13), inalterada.**
   Continua resolvendo o layout real dos projetos v5 (`History-<slug>/08-Staff-<slug>/`)
   e servindo a suíte de eval v5. `phase_dir` (e o alias explícito `legacy_phase_dir`)
   leem por ela. Nenhum caminho de ESCRITA v6 a consome.
2. **Camada de ESCRITA v6 (nova) — `PHASE_LABELS_V6` (7) + `phase_dir_v6` +
   `ensure_project_scaffold_v6`.** Espelha `schemas.cycle_state.PHASE_SEQUENCE_V6`
   (a SSOT das 7 fases do orquestrador `/pipeline`, ADR-073). Roteia os artefatos dos
   ciclos v6.
3. **A consolidação 13→7 é REALIZADA na camada v6** — 8 subagents em `.claude/agents/`
   (as 7 fases), 3 skills opcionais, e o orquestrador de 7 fases. Não depende de mutar o
   vocabulário v5.

Os NÚMEROS não colidem por terem significados distintos: `01..07` = posição na sequência
de 7 (v6); `00..12` = as 13 fases (v5). Ex.: `04-execute` (v6) ≠ `04-executor` (v5).

## Por que isto é uma migração de aliases versionada (exceção ADR-036)

O ADR-036 (INV-036-02) proíbe aliases de compat porque, para uma reestruturação de
taxonomia FÍSICA, eles viram dívida permanente. Aqui a situação é diferente e prevista
pelo **critério de revisão do próprio ADR-036** ("revisar se uma migração futura não
puder ser atômica — exigirá estratégia de aliases versionada"): a migração 13→7 **não
pode** ser atômica sem destruir dado histórico e a suíte de paridade. A camada v5 é
**dado histórico congelado + suíte de compat**, não taxonomia viva concorrente — e será
ARQUIVADA (não deletada) no C15 (ADR-039/ADR-072), quando os projetos v5 forem sunset.

## Invariantes

- **INV-069-01** — `PHASE_LABELS` (13) é só-leitura-compat na v6; nenhum caminho de
  escrita v6 a consome (v6 escreve via `phase_dir_v6`).
- **INV-069-02** — `PHASE_LABELS_V6` espelha `cycle_state.PHASE_SEQUENCE_V6` (7 fases) —
  validado por `test_paths_v6`.
- **INV-069-03** — Os vocabulários v5 e v6 não colidem (números com significado distinto).
- **INV-069-04** — A migração NÃO editou >2 testes estruturais (critério ADR-067
  satisfeito): a camada v6 é puramente aditiva.

## Alternativas rejeitadas

- **Mutar `PHASE_LABELS` para 7 in-place + mapa legado de leitura** (desenho literal do
  rascunho REL-04.4) — rejeitada: exige editar 100+ fixtures/testes v5 e destrói a suíte
  de eval v5 (paridade), violando ADR-067. O end-state (v6 escreve 7 / v5 lê 13) é o
  MESMO; a coexistência aditiva o atinge sem a demolição.
- **Deletar a suíte de eval v5 junto com a mutação** — perderia a prova de paridade antes
  do arquivamento; rejeitada.

## Consequências

**Positivas:** consolidação 13→7 entregue; compat de leitura v5 intacta; suíte de eval v5
preservada para a prova de paridade; zero teste estrutural quebrado. **Negativas:** dois
vocabulários coexistem temporariamente — dívida anotada no DEBT: quando os 3 projetos v5
forem sunset, a camada legada e o range `context_schema.fase_atual (le=12)` podem ser
removidos (ciclo futuro).

## Rollback

A camada v6 é aditiva e isolada (`PHASE_LABELS_V6`, `phase_dir_v6`,
`ensure_project_scaffold_v6`); removê-la reverte ao estado pré-C12 sem afetar a leitura v5.
Registrado em `CHANGELOG.md`.

## Critério de revisão

Revisar quando os projetos v5 (Slides/Videos/safetrip) forem formalmente aposentados:
então a camada legada `PHASE_LABELS` (13) e `fase_atual (le=12)` podem ser removidas e o
vocabulário v6 vira o único.

---

*ADR canonizado no ciclo `redesign-v600` (v6.0.0, REL-04.4 — commit C12).*
