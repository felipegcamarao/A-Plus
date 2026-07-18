# auto_handoff_minimal_project — Fixture mínima Block 06

Fixture usada por `test_auto_handoff.py::test_smoke_real_in_fixture_project`
para validar smoke fim-a-fim do helper `auto_handoff`.

## Conteúdo

- `dummy_subagent.py` — script trivial invocável via Task tool quando
  `mode="auto"` e `harness=claude-code` com Anthropic SDK Agents
  disponível. Lê `sys.argv[1]` (handoff JSON path), valida estrutura
  básica do JSON e imprime "OK" em stdout. Usado como "próximo agente"
  no smoke `auto`.

## Como roda

- Modo `copilable` (sempre roda): `emit()` grava handoff JSON + renderiza
  prompt copilable; teste valida que prompt contém marcadores canônicos
  e que JSON é re-validável pelo `HandoffSchema`.
- Modo `auto` (skip-on-not-supported): apenas quando Task tool nativo
  está disponível (Claude Code com Anthropic SDK). Documentado em
  `test_smoke_real_in_fixture_project` via `pytest.skip(...)`.

## Polish-driven nota

O sub-plano original especificava também `expected_handoff_template.txt`
como snapshot bit-a-bit para test de idempotência. Block 06 implementa
idempotência via `test_render_copilable_template_zero_drift_across_calls`
(sha256 igual em 2 chamadas com mesma input) — equivalente semântico
sem precisar de snapshot textual (que ficaria frágil a mudanças de
timestamp/UUIDs do fixture).
