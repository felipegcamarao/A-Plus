# Tarefas semânticas v6 (paridade — REL-04.8)

Este diretório recebe as ~21–24 tarefas de eval semântica geradas a partir das
**saídas reais do piloto v6** (C14) — ~3 por fase v6 (spec, threat, plan, execute,
verify, review, retrospective), nos MESMOS moldes das tarefas v5
(`../tasks/`): `task_id`, `phase`, `dimensao`, `source_project`, `input_source`,
`output_source`, `input_excerpt` (200–4000 ch), `output_excerpt` (200–5000 ch),
`expectativa`, `pipeline_version: "v6.0.0"`.

## Como rodar a paridade

```bash
# baseline v5 (controle) — offline, custo zero
python -m pytest tests/agents/_semantic/test_semantic_eval.py -q

# v6: aponta o harness para estas tarefas (mesma rubrica/judge)
PIPELINE_SEMANTIC_TASKS_DIR=tests/agents/_semantic/tasks-v6 \
PIPELINE_EVAL_MODE=claude-code \
python -m pytest tests/agents/_semantic/test_semantic_eval.py -q
```

## Condição de release (REL-04.8)

- pass-rate v6 **≥ 91.67%** (baseline v5 calibrado, ADR-068), E
- `agreement_with_anchors ≥ 0.80` (as rubricas não mudaram — os âncoras seguem válidos).

## Camadas (DR-08)

1. **Rules-based (camada 1):** as evals keyword-based por fase
   (`tests/agents/NN-*-eval/`) rodam determinísticas sobre as saídas ANTES do judge —
   é a absorção do GAP-NEW-114 (as 21 evals keyword são a camada 1 explícita).
2. **LLM-judge calibrado (camada 2):** este harness semântico, chamada única
   0.0–1.0 + pass/fail, offline-first.

> Populado no C14 (piloto). Enquanto vazio, o harness v6 lista as tarefas como
> NÃO-EXECUTADAS no skip-report (RS-TE-004 — nunca skip silencioso).
