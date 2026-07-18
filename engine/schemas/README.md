# schemas/ — Contratos compartilhados do workspace

**Criado em:** 2026-04-26 (Block 1 da evolução Pipeline A+ v3.0.0 — ver `agents/plano-implementacao-pipeline-a-plus-evolucao/00-INDEX.md`).

## Propósito

Esta pasta hospeda **contratos canônicos** consumidos tanto pelos helpers Python (`engine/helpers/`) quanto pelos agentes `.md`/`.md` da Pipeline. É a Single Source of Truth (SSOT) para schemas, fixtures de validação e documentação de invocação.

## Convenção

| Tipo | Quando | Exemplo |
|---|---|---|
| `*.json` | Fixtures de validação | `injection_patterns.json` (12 patterns IS_INJECTION_SUSPECT — RS-008) |
| `*.py` | Schemas Pydantic v2 (Block 2) | `context_schema.py`, `escopo_schema.py`, ... |
| `*.md` | Contratos textuais | `agent_invocation_contract.md` (RS-009 — invocação segura via lista de args) |

## Conteúdo atual (v3.0.0 — fim do Block 1)

- `injection_patterns.json` — 12 patterns canônicos IS_INJECTION_SUSPECT (RS-008). Consumido por `helpers/memory_writer.py` (regex) e referenciado semanticamente nos agentes (sem reproduzir o regex literal — antipattern SSOT documentado em `memory/antipatterns.md` 2026-04-25).
- `agent_invocation_contract.md` — contrato documentado de invocação segura de helpers (RS-009: lista de args, nunca shell string).

## Conteúdo planejado (Blocks 2+)

- Schemas Pydantic v2 dos artefatos da Pipeline (`context_schema.py`, `escopo_schema.py`, `threat_model_schema.py`, `plano_index_schema.py`, `sub_plano_schema.py`, `implementation_log_schema.py`, `test_report_schema.py`, `security_report_schema.py`, `staff_review_schema.py`, `sentinel_report_schema.py`, `retrospective_schema.py`, `rs_xxx_schema.py`)
- Schema Pydantic do `SafeLogEntry` (Block 3 — ADR-006)
- Schema do `brainstorm_state` para split do #01-Brainstorm em sub-agentes (Block 4 — ADR-009)

## Convenção de leitura

- Helpers Python resolvem path via `from _paths import schemas_dir`
- Agentes `.md` instruem ao LLM: "consultar contrato em `schemas/<arquivo>` resolvido pelo helper Python — NÃO codifique path absoluto"
