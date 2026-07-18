# ADR-077 — Pesos do score de processo por fase × tipo de projeto: canonizados na SSOT `docs/scoring-engine.md`

**Status:** Aceito | **Data:** 2026-07-04 | **Pipeline:** A+ v6.2.0 (REL-06 do roadmap-self-improving, ciclo `engine-v620`, bloco MB-5)
**Relaciona:** [[ADR-055]] (enum `tipo_projeto` unificado — a chave de seleção da coluna), [[ADR-069]] (consolidação 7 fases v6 — o mapeamento fase v5 → fase v6 usado pela tabela), [[ADR-072]] (arquivamento dos agents v5 — o prompt onde a tabela vivia é texto CONGELADO), [[ADR-075]]/[[ADR-076]] (precedentes do ciclo: decisão canonizada NO commit da implementação com sentinela migrada)

> Fecha **PROC-03** (DEBT.md §7, decisão Q2 da curadoria v6.1.0): a fórmula do
> score de processo da retrospective era referenciada como "ponderada por fase
> (SSOT `docs/scoring-engine.md`)", mas a tabela de pesos NÃO estava lá — vivia
> apenas no prompt v5 ARQUIVADO (`History/agents-v5.3.0/12-retrospective/`,
> GAP-IMPL-001). As retrospectives v6 (`apoio-c3`, `memoria-v610`) precisaram
> declarar *fallback* a cada ciclo. Canonização do EXISTENTE, não redesign.

---

## Contexto

- `docs/scoring-engine.md` é a fonte canônica de TODAS as fórmulas de score
  (v5.5.0/REL-02.2, fecha PR-21/PR-28): "os agentes referenciam este documento
  e nunca redefinem fórmula ou peso". O subagent v6 `retrospective` aponta para
  lá — mas a seção do score de processo não existia (o doc cobria #06, #10
  Dim 2.7, #11 A–F e #08).
- A tabela vigente (pesos por fase × 4 tipos de projeto + renormalização
  proporcional para fases omitidas + Coerência RS 5%) estava só no prompt do
  `12-Retrospective-Agent` v5, arquivado como texto congelado ([[ADR-072]]) —
  um SSOT de fato inacessível como norma viva.
- Sem a seção, cada retrospective v6 registrou "fallback declarado (tabela
  v5)" — funcionou (nunca inventou peso), mas a proveniência exigia arqueologia
  e o risco de drift entre ciclos crescia a cada release.

## Decisão

1. **Canonizar a tabela na SSOT** — `docs/scoring-engine.md` ganha a seção
   "§5 `#12-Retrospective` — Score de processo" com os pesos VERBATIM da tabela
   v5 (GAP-IMPL-001): colunas CLI/Script, API Backend, SaaS Full-stack e
   Ferramenta Interna/Agente; 8 fases pesadas (spec 10/10/10/15 · threat
   10/15/20/5 · plan 18/18/13/22 · execute 23/18/13/22 · test 13/13/13/8 ·
   security 8/8/13/8 · review 8/8/8/8 · Sentinel 10/10/10/12) somando 100%
   por coluna. **Zero mudança de valor.**
2. **Mapeamento explícito para o vocabulário v6** ([[ADR-069]]): fase v5 →
   fase v6 (01→1-spec, 02→2-threat, 03→3-plan, 04→4-execute, 05→5-verify/test,
   06→5-verify/security, 07→6-review; Sentinel → skill opcional na v6). A
   seleção de coluna usa o enum `tipo_projeto` do passaporte ([[ADR-055]]):
   `FerramentaInterna` e `AgenteIA` compartilham a 4ª coluna.
3. **Regras acessórias preservadas:** renormalização PROPORCIONAL quando uma
   fase é omitida por decisão consciente (nunca inventar peso — precedente
   executado pela retro `memoria-v610`, /0.90 na omissão do Sentinel);
   Coerência RS com peso adicional de 5% renormalizado (GAP-NEW-017); fase 7
   (retrospective) sem peso — avaliadora, não avaliada.
4. **Governança:** mudanças futuras de qualquer peso SÓ por ADR novo (regra
   geral do scoring-engine — baseline comparativo entre ciclos quebra sem
   registro). A retrospective referencia a §5 e nunca redefine.

## Alternativas rejeitadas

### Redesenhar os pesos "aproveitando a viagem"

- Sem dados que sustentem valores novos: o baseline comparativo v5→v6 (scores
  de processo 9.2/9.3 dos ciclos fechados) perderia comparabilidade. O mandato
  do REL-06/MB-5 é canonização do existente; recalibração é decisão futura com
  medição própria (e ADR próprio).

### Tabela em código executável (dict em `engine/`) em vez de doc

- Hoje NENHUM código consome os pesos — o consumidor é o subagent
  `retrospective` (prosa). Criar módulo sem consumidor de código seria
  parametrização especulativa (mesmo critério D-04/L3 do [[ADR-075]]); as
  demais fórmulas do scoring-engine já vivem como doc-SSOT com lockstep de
  citação (`tests/test_scoring_lockstep.py`). Se um dia o score de processo
  for calculado por helper, promover a tabela a código será um ADR de
  implementação — os valores continuam os daqui.

### Manter o fallback declarado por ciclo

- Funcionou 2 ciclos, mas é proveniência por arqueologia (prompt arquivado) e
  re-declaração manual a cada retro — exatamente a classe de drift que o
  scoring-engine existe para matar (PR-21).

## Invariantes

- **INV-077-01** — Cada coluna da tabela soma exatamente 100%; renormalização
  proporcional preserva a soma em 100% sobre as fases executadas.
- **INV-077-02** — Canonização ≠ recalibração: os valores são os do prompt v5
  (GAP-IMPL-001) verbatim; qualquer mudança de valor exige ADR novo.
- **INV-077-03** — A retrospective consome a §5 sem redefinir peso nem
  recalcular score de outra fase (regra de consumo da §6 do scoring-engine).

## Consequências

**Positivas:** proveniência dos pesos vira norma viva (1 lugar, versionado,
com governança por ADR); retrospectives v6 param de declarar fallback; o
mapeamento v5→v6 de fases fica explícito ao lado dos valores; comparabilidade
entre ciclos preservada por construção.

**Negativas:** a tabela existe em DOIS textos (prompt v5 arquivado congelado +
SSOT viva) — aceito porque o arquivado é read-only por definição ([[ADR-072]])
e a SSOT declara a origem; rótulo "Sentinel (09)" do prompt v3/v5 foi
normalizado para a numeração linear real (10-sentinel) sem mudança de valor.

## Rollback

Reverter o commit do MB-5b remove a §5 e este ADR — as retrospectives voltam
ao fallback declarado (comportamento dos ciclos `apoio-c3`/`memoria-v610`);
nenhum score já publicado muda (os valores são os mesmos).

## Critério de revisão

Recalibrar pesos SÓ com medição acumulada de ciclos v6 (ex.: divergência
sistemática entre score de processo e veredito humano R-03 em N≥3 ciclos) —
em ADR novo, com os baselines de comparabilidade explicitamente re-ancorados.

---

*ADR canonizado no ciclo `engine-v620` (v6.2.0, REL-06 — MB-5), com a
sentinela do gate G-a migrada no mesmo commit (histórico 050→060→070→074→
075→076→077→próximo id livre).*
