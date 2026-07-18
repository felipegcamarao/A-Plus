# Arquivo B — Fixture Smoke Budget

Conteúdo neutro plain — sem secrets, sem PII, sem credenciais. Usado
para smoke real do `_context_budget.ContextBudget.record_read()`.

Texto sintético derivado de uma documentação genérica: a Pipeline A+
v4.3.0 introduz telemetria opt-in de janela LLM via helper canônico
stdlib-only. O trigger é `PIPELINE_CONTEXT_BUDGET=1` no `.env`. Quando
ausente, helper é no-op bit-a-bit idêntico a v4.2.0.

Heurística canônica: `len(text)//4` — herdada de `auto_handoff.py`.
Schemas Pydantic v2 com `extra=forbid` LITERAL rejeitam campos ad-hoc
(adversarial: prompt_content / api_key / output_text / secret).

Degradação graciosa: erros de I/O viram warning, nunca traceback.
