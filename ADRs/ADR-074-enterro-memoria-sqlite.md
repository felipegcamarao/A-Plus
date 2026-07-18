# ADR-074 — Enterro definitivo da memória SQLite: estado em texto versionado + git, reabertura somente por telemetria

**Status:** Aceito | **Data:** 2026-07-03 | **Pipeline:** A+ v6.1.0 (REL-05.6 do roadmap-self-improving, ciclo `memoria-v610`)
**Relaciona:** [[ADR-056]] (sepultamento formal da v5.1.0 — INV-056-03), [[ADR-007]] (memória procedural em arquivos `.md`), [[ADR-041]] (SafeLog cross-projeto — trilho da telemetria que fiscaliza este ADR)

> Fecha **GV-09** (v5.1.0 "fantasma" reservada para "memória híbrida SQLite FTS5"
> e nunca lançada): a camada de armazenamento da memória deixa de ser dívida
> recorrente de debate e vira decisão registrada com critério de reabertura
> **auditável por dado**, não por preferência.

---

## Contexto

- A v5.1.0 foi **reservada no CHANGELOG para "memória híbrida (SQLite FTS5)"** e
  nunca lançada. O [[ADR-056]] sepultou o número formalmente (INV-056-03) e
  **cancelou a reserva por decisão** — mas remeteu a decisão FINAL da camada de
  armazenamento da memória ao REL-05 (este ADR fecha essa pendência, GV-09).
- A análise de governança de 01/07/2026 e o **padrão validado 3-0** (features
  JSON com campo `passes` + progress file + commits git descritivos) mostram que
  arquivos texto versionados cobrem os casos de uso REAIS medidos: surfacing via
  `memory_reader` (5 filtros, orçamento por tipo), estado por projeto em JSON com
  guard toggle-only, recovery e reversibilidade por git (`git revert` restaura
  memória deletada legível — provado por teste no ciclo `memoria-v610`).
- O REL-05.4 (MB-4 do ciclo `memoria-v610`) criou a **telemetria de uso da
  memória** — eventos `memory_surfaced`/`memory_applied` confinados a
  ids/contadores/score + SLI applied/surfaced no `aggregate_run` — a fonte de
  DADO que permite decidir (e um dia reabrir) **por medição**.

## Decisão

1. **Memória cross-projeto e estado por projeto permanecem em arquivos texto
   versionados por git:** `memory/*.md` mutados SOMENTE via `memory_writer`
   (write/delete/rehabilitate — 1 linha de audit por operação, RS-015);
   `features-[slug].json` + `progress-[slug].md` via helpers com escrita atômica
   (temp no mesmo volume + `os.replace`).
2. **SQLite — e qualquer banco embutido — fica DEFINITIVAMENTE enterrado** como
   camada de memória/estado da pipeline. A reserva da v5.1.0 fantasma não deixa
   herdeiros.
3. A decisão só pode ser reaberta pelo **critério objetivo de reabertura**
   definido abaixo (métrica + limiar + janela, medidos pela telemetria
   REL-05.4/`aggregate_run`), **nunca por preferência, analogia ou "seria mais
   elegante"**.

## Critério de reabertura (OBJETIVO — métrica + limiar + janela + fonte)

Reabrir SOMENTE se a telemetria do `aggregate_run` provar limite concreto por
**3 ciclos consecutivos**:

- **p95 de latência do surfacing do `memory_reader` acima de 2000 ms** na escala
  real; **OU**
- **memória canônica acima de 200 entradas ativas COM `skipped_low_relevance`
  acima de 50 por ciclo** (surfacing degradado na escala projetada no REL-03.6).

**Fonte da métrica:** eventos `memory_surfaced`/`memory_applied` no SafeLog
cross-projeto ([[ADR-041]]) agregados pelo `aggregate_run`
(`helpers/safelog.py`, REL-05.4). A medição applied/surfaced é publicada no
CHANGELOG de cada release — um pedido de reabertura sem esses números é
**inválido por construção**.

## Alternativas rejeitadas

### SQLite FTS5 (a reserva da v5.1.0 fantasma)

- Nenhum caso de uso medido exige query relacional/full-text; arquivo binário
  reduz auditabilidade (audit trail legível + `git diff` são as defesas
  RS-012..015); custo de migração sem ganho demonstrado.

### Vector store / embeddings / RAG de memória

- Anti-escopo explícito do ciclo `memoria-v610`; complexidade não ganha na
  escala atual; reavaliar somente com a telemetria REL-05.4 em mãos — sob o
  MESMO critério objetivo deste ADR.

## Invariantes

- **INV-074-01** — nenhuma camada de banco (SQLite ou equivalente) entra na
  pipeline como armazenamento de memória/estado sem ADR novo que CITE a medição
  do critério de reabertura (3 ciclos consecutivos acima do limiar).
- **INV-074-02** — a reabertura é decidida por dado do `aggregate_run`
  (telemetria REL-05.4), nunca por preferência; o CHANGELOG de cada release
  publica a medição que mantém este ADR fiscalizável.
- **INV-074-03** — as defesas RS-012/013/014/015 (hash, quarantine, filtering,
  audit) permanecem definidas sobre texto versionado; qualquer proposta de
  migração precisa preservá-las com paridade provada por teste.

## Consequências

**Positivas:** defesas RS-012..015 permanecem exatamente como estão (texto +
hash + quarantine + audit); recovery e reversibilidade continuam sendo git
(revert restaura memória deletada legível); a decisão GV-09 fecha com critério
de reabertura auditável em vez de debate recorrente.

**Negativas:** a busca na memória permanece linear por arquivo — aceitável na
escala medida, e é exatamente o que o critério de reabertura monitora
(latência de surfacing + taxa de low_relevance).

## Nota de numeração (anti-colisão, registrada para evitar confusão futura)

O plano do piloto `apoio-c3` propôs ADRs **"plan-local"** com ids 074/075 que
NUNCA foram canonizados — vivem apenas na History do produto `apoio-c3` e em
fixtures de teste semântico, fora das fontes varridas pelo gate G-a. A numeração
canônica da engine segue por esta árvore `ADRs/`: **este arquivo é o ADR-074
canônico**. A sentinela de controle negativo do gate G-a
(`tests/test_adr_canonization.py`) migrou 074→075 no MESMO commit desta
canonização, continuando o histórico 050→060→070→074→075.

## Rollback

Não há código a reverter (decisão de arquitetura): o caminho de reversão é um
ADR futuro que satisfaça o critério de reabertura acima, com plano de migração
que preserve RS-012..015 e a auditabilidade por git.

## Critério de revisão

O critério de reabertura objetivo (seção própria acima) É o critério de revisão
deste ADR. Recalibrar os limiares (2000 ms / 200 entradas / 50 skips / 3 ciclos)
exige ADR novo com a série histórica do `aggregate_run` em anexo — nunca edição
deste arquivo (RS-PA-010).

---

*ADR canonizado no ciclo `memoria-v610` (v6.1.0, REL-05.6 — MB-6), com a
sentinela do gate G-a migrada no mesmo commit.*
