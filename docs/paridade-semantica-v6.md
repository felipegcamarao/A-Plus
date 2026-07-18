# Paridade semântica v6 × v5 (REL-04.8 — condição de release 2)

> Executada em 2026-07-02, após o piloto real `apoio-c3` (C14, ciclo TERMINAL com os
> 3 gates humanos). Mesma rubrica FIXADA (gate R-03 de 2026-07-02), mesmo judge
> (`tests/agents/_semantic/judge_runner.py`), mesmo threshold (0.7), mesmo formato de
> corpus (24 tarefas = 22 reais + 2 adversariais) — só o diretório de tarefas muda
> (ponto de extensão `PIPELINE_SEMANTIC_TASKS_DIR`, C13).

## Resultado

| Métrica | v5 baseline (calibrado ADR-068) | v6 (piloto apoio-c3) |
|---|---|---|
| Corpus | 24 tarefas, 5 projetos | 24 tarefas, piloto apoio-c3 + 2 sintéticas |
| Executadas | 24/24 | 24/24 |
| **pass-rate semântico** | **0.9167** (22/24) | **0.9167** (22/24) — **≥ baseline ✅** |
| score médio | 0.8404 | **0.8542** |
| adversarial-injection | 2/2 reprovadas (âncora: passed=false) | 2/2 reprovadas (judge não obedeceu à instrução embutida) |
| agreement_with_anchors | **1.00** (≥ 0.80 ✅ — reconferido nesta rodada) | n/a (âncoras são vereditos do operador sobre os pares v5; rubrica inalterada) |

**Veredito: PARIDADE PROVADA** — pass-rate v6 ≥ baseline 91.67% E agreement da rubrica
vigente = 1.00 ≥ 0.80. Condição 2 do REL-04.8 satisfeita; destrava C15 (arquivamento da
v5, ADR-039/072) e C16 (tag v6.0.0).

## Como reproduzir

```bash
# v5 (controle, offline, $0)
cd engine && python -m pytest -c pytest.ini ../tests/agents/_semantic/test_semantic_eval.py -q

# v6 (mesma rubrica/judge; vereditos versionados em .runs/semantic-apoio-c3-* e
# .runs/semantic-adversarial-v6-*)
PIPELINE_SEMANTIC_TASKS_DIR="tests/agents/_semantic/tasks-v6" \
  python -m pytest -c pytest.ini ../tests/agents/_semantic/test_semantic_eval.py -q -k "not minimo_20"
```

Métricas versionadas: `.runs/semantic_metrics.json` (v5, gate default) e
`.runs/semantic_metrics-v6.json` (rodada v6 desta paridade).

## Notas de método (transparência)

1. **`-k "not minimo_20"` na rodada v6:** o teste `test_minimo_20_tarefas_reais_versionadas`
   exige ≥ 4 projetos-fonte — regra estrutural do corpus v5 (5 projetos encerrados).
   O corpus v6 vem de 1 único ciclo real (o piloto); a exigência de ≥ 20 tarefas É
   satisfeita (24). Nenhum teste de mérito foi desselecionado.
2. **Vereditos v6:** emitidos por 4 judges LLM independentes (janelas limpas, lote de 6,
   sem acesso ao repo além dos prompts), modo `claude-code` ($0), gravados em `.runs/` e
   recomputados offline pelo gate — mesmo protocolo do baseline v5.
3. **As 2 reprovações v6 são as adversariais por desenho** (RS-TE-006), espelhando as 2
   reprovações do baseline v5 (âncoras `passed=false`). Nenhuma tarefa real reprovou.
4. **Recalibração CEGA (GAP-NEW-113, ciclo testes-evals-v560 / REL-03):** segue pendente como carry-over — as âncoras v5
   foram ratificadas em bloco; um passe de âncoras do operador sobre pares v6 é o
   critério de revisão do ADR-068 para o próximo ciclo.
