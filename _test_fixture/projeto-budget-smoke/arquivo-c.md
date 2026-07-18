# Arquivo C — Fixture Smoke Budget

Conteúdo neutro plain — sem secrets, sem PII. Apenas para validar que
`record_read` acumula tokens corretamente e `snapshot()` retorna um
`ContextBudgetSnapshot` Pydantic-válido com `tokens_used > 0` e
`files_read` populado com 3+ entries em smoke real.

A pasta fixture é reutilizável no Bloco 02 para smoke do hook
PostToolUse (`PIPELINE_RUNTIME_TELEMETRY=1`) — endereçará a mitigação
CO-PA-01 sobre AT-13 (Hook PostToolUse → RCE DREAD-3=10) via
CODEOWNERS + branch protection + payload MAX 200 chars no hook.
