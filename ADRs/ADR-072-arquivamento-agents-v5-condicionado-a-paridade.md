# ADR-072 — Arquivamento de `agents/` v5 condicionado à paridade provada

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v6.0.0 (REL-04 C15 do roadmap-self-improving, ciclo `redesign-v600`)
**Relaciona:** [[ADR-039]] (arquivar, nunca deletar), [[ADR-036]] (camadas lógica/física), [[ADR-069]] (coexistência 13→7), [[ADR-068]] (eval semântica — instrumento da paridade), [[ADR-071]] (subagents v6), [[ADR-073]] (orquestrador `/pipeline`)

> Operacionaliza o ADR-039 para o redesign v6: a árvore de prompts v5 só sai do
> caminho vivo DEPOIS de a v6 provar paridade semântica — e sai por `git mv`,
> nunca por delete.

---

## Contexto

O REL-04 reconstruiu a pipeline como cidadã nativa do harness (subagents em
`.claude/agents/`, skills, hooks, orquestrador `/pipeline`). O guardrail do ciclo exigia:
"`agents/` v5 NÃO é deletada: permanece até paridade provada, depois é arquivada".
A paridade foi provada em 2026-07-02 (`docs/paridade-semantica-v6.md`): pass-rate v6
91.67% = baseline v5 91.67% (22/24, mesmo judge/rubrica fixada no gate R-03),
score médio v6 0.8542 > v5 0.8404, agreement×âncoras 1.00 ≥ 0.80, sobre as saídas
reais do piloto TERMINAL `apoio-c3` (C14, 3 gates humanos com GO textual).

## Decisão

1. **`git mv agents/ History/agents-v5.3.0/`** — texto v5 CONGELADO, história git
   preservada (ADR-039; camada física do ADR-036).
2. **`agents_dir()` (e a delegação `pipeline_dir()`) reapontada** para o arquivamento e
   rebaixada a **camada de LEITURA** do texto congelado: consumidores legítimos
   (prompt_lint caps v5, lockstep de scoring, testes de decomposição/compat, manifest de
   tokens v5) seguem funcionando sem edição de conteúdo. **Nenhum caminho de ESCRITA v6
   usa `agents_dir()`** — a v6 vive em `.claude/agents/` (cap ≤300, ADR-071) e nos skills.
3. **Gates de texto-vivo saem do escopo do arquivamento** (por desenho pré-existente:
   `History/` top-level é excluído das varreduras):
   - Freeze de ADRs lógicos (`LEGACY_LOGICAL_ADR_PROVENANCE`): **9 → 0** (dívida real ∅;
     disposição registrada em `docs/burn-down-adrs-logicos.md`; óbitos de ADR-008/010 no
     CHANGELOG v6.0.0; princípios vivos 004/012/020 embodied no código).
   - Baseline de prefixos efêmeros (ADR-057): **73 → 9** (só README/manual permanecem).
   - Controle negativo fortalecido: com o freeze vazio, ex-legados (ex.: ADR-004) voltam
     a MORDER se citados em texto vivo sem arquivo físico.
4. **`_banco-perguntas.md`**: a casa definitiva é a skill
   `.claude/skills/protocolos-aplus/references/` (cópia byte-idêntica desde o C3, agora
   SSOT); a cópia arquivada permanece como texto congelado da v5.

## Consequências

- (+) Superfície viva de instrução cai para a v6 (~19K tokens/ciclo vs 106-142K da v5);
  a v5 permanece auditável e reproduzível (evals v5 e medição de tokens rodam contra o
  arquivamento).
- (+) Baselines FreezingArchRule encolheram (só podem diminuir — INV-057-02/RS-TE-002).
- (−) Consumidores que compunham `root/"agents"` literalmente foram reapontados no mesmo
  commit (zero-órfã); novos consumidores DEVEM usar `agents_dir()`/`pipeline_dir()`.
- (~) `artifact_inventory.agent_count` passa a contar 0 sob o segmento legado; a
  contagem da árvore v6 (`.claude/agents/`) é decisão de um ciclo futuro (anotado).
- Rollback: `git mv` reverso + reverter o reaponte de `agents_dir()` (1 commit).
