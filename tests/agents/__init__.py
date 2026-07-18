"""tests/agents — Eval suite framework formal por agente (ADR-010).

Pipeline A+ v4.0.0 (Block 4 / Passo 4.2-4.3).

Cada agente da Pipeline (#00..#10 + 01a..01e quando split for aplicado)
recebe uma pasta `[NN]-[nome]-eval/` com:
- `fixtures/inputs/`   — contextos simulados (Markdown), 1 por cenário
- `fixtures/expected/` — golden outputs (Markdown ou JSON), 1 por cenário
- `test_eval.py`       — pytest invocando `_eval_runner.py`
- `eval_metrics.json`  — registro de pass rate, latency, tokens, custo USD

A execução real consome a Anthropic API. Sem ANTHROPIC_API_KEY definido no
ambiente, os testes são SKIPPED (tag `requires_api`) — cenário CI público
e workspace sem credenciais. A estrutura permanece validável (schemas
das fixtures continuam testados pelo eval_runner em `dry_run=True`).
"""
from __future__ import annotations

__version__ = "1.0.0"
