# VALIDAÇÃO PRE-WRITE + HANDOFF (ADR-011/ADR-018 + ADR-014)

> SSOT do padrão de validação e handoff (REL-04.1). Na v6, a validação
> autoritativa é executada UMA vez pelo orquestrador `/pipeline` via
> `helpers._cycle_gate` (fim da validação dupla — REL-04.7m). Este arquivo
> documenta o contrato para uso standalone/ad-hoc e para a skill `review`.

## Pre-write (`validate_artifact`)

Nenhum artefato-de-fase é considerado válido sem passar pelo schema canônico:

```python
from helpers._validate_handoff import validate_artifact
from helpers._paths import phase_dir  # ADR-040
result = validate_artifact(
    phase_dir(slug, "<fase-id>") / f"<artefato>-{slug}.md", <SchemaCanonico>
)
if not result.ok:
    raise SystemExit(2)  # bloqueia; SafeLog registra VALIDATION_FAIL
```

- `validate_artifact` é result-pattern (nunca levanta por conteúdo inválido;
  retorna `HandoffValidationResult(ok, errors, warnings, error_code)`).
- Respeita `quarantine: true` e bloqueia campos proibidos (anti-leak).
- No fluxo `/pipeline`, quem executa esta chamada é o gate da fase
  (`python -m helpers._cycle_gate --project-dir <dir-do-projeto> --phase N
  --artifact <nome>=<caminho>`) — o subagent produz o artefato e NÃO repete a
  validação por conta própria.

## Handoff (`emit` / `emit_terminal`)

Transições entre fases são emitidas por `helpers.auto_handoff.emit()`
(HandoffSchema, cap 2500 tokens — ADR-014), SEMPRE após os gates exigidos:

```python
from helpers.auto_handoff import emit
# gates_required ⊆ CANONICAL_12_GATES; falta ⇒ GateNotSatisfiedError
```

- Gate humano (ADR-015/ADR-060): `emit` só dispara após **GO textual** do
  operador nos 3 pontos canônicos (fim-Spec, fim-Plan, Retrospective);
  silêncio = STOP (default-deny).
- `block_next_phase=True` ⇒ `BlockedNextPhaseError` — nada é gravado nem
  invocado ("alertar e seguir" é proibido).
- A fase TERMINAL usa `emit_terminal()` (sem handoff JSON, só SafeLog
  `terminal_event` — ADR-018); JAMAIS `next_agent` no terminal.
- Sub-spawns internos de um subagent NÃO emitem handoff top-level próprio.
