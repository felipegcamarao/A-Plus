# ADR-026 — Context Budget Runtime Opt-In (`PIPELINE_CONTEXT_BUDGET` + `ContextBudgetSnapshot`)

**Status:** Aceito | **Data:** 2026-05-26 | **Pipeline:** A+ v4.3.0
**Canonizado em:** v4.3.0 (Bloco 13 passo 13.1 — canonização retroativa cohort v4.3.0–v4.5.0; CO-PA-08-ADR-026)
**Refina / Replica:** [[ADR-021]] (Claude Code primário — telemetria opcional) · [[ADR-024]] (gate de confirmação — runtime observability complementar)
**Esboço original:** bloco `adrs` (id planejado `ADR-024`) do `plano-implementacao-pipeline-a-plus-v43-v45/00-INDEX.md` — **renumerado para ADR-026** (DEC-PA-13.02, bump +2; slots ADR-024/025 ocupados pela release v4.2.1 `handoff-confirmation-gate`/`fast-track-mode-brief`).

---

## Contexto

O Audit Sentinel #6 (2026-04-28, Dim 2.7 = 9.10) identificou o subscore 2.7.6
(LLM Observability) em **9.0** como gap residual. O `auto_handoff.py` faz tudo o
que pode em **pre-write** (validação de handoff, caps de token), mas **nada
monitora a janela LLM ativa em runtime** — uma sessão pode inflar sem aviso até
bater o limite do harness. `safelog.aggregate_run()` é **post-hoc** (lido após o
run). O operador não vê tokens consumidos em tempo real (EIXO A do escopo v4.3.0 —
gap G-CTX-01).

---

## Decisão

1. **`engine/helpers/_context_budget.py`** com a classe
   `ContextBudget(agent_name, max_tokens=100_000)` expondo
   `estimate_read` / `can_read` / `record_read` / `snapshot` / `emit_warning_if_over`.
2. **Schema novo `ContextBudgetSnapshot`** em `schemas/context_budget_schema.py`
   (Pydantic v2, `extra="forbid"` LITERAL).
3. **Trigger opt-in:** `PIPELINE_CONTEXT_BUDGET=1` no `.env` ativa; **ausente =
   no-op** (cláusula R-01 — pipeline nunca bloqueia por telemetria).
4. **Caps padrão por agente** (configuráveis via `_context_budget_caps.json`):
   `00=20k / 01=80k / 02=60k / 03=120k / 04=200k / 05=80k / 06=60k / 07=40k /
   08=40k / 09=100k / 10=80k`.
5. **`EmitResult`** ganha campo opcional `context_health: ContextHealthSummary |
   None` (default `None`) — populado quando a telemetria está ligada. O hook
   `PostToolUse` (F43-02) alimenta o SafeLog runtime (referenciado por [[ADR-030]]).

---

## Alternativas

### Sem ContextBudget (status quo)
- Zero código novo. **Rejeitado** — subscore 2.7.6 fica em 9.0; Audit não atinge meta ≥9.15.

### Bloqueio automático quando o budget excede
- Hard cap forçado. **Rejeitado** — quebra degradação graciosa (R-01); um **warning**
  é suficiente (o operador decide a ação).

### Persistência em SQLite (analytics cross-session)
- **Rejeitado** — deixado para v5.0.0 (que terá FTS5 de qualquer forma); agora é overkill.

### Estimativa token-exata por modelo (tiktoken / anthropic-tokenizer)
- Precisão absoluta. **Rejeitado** — adiciona dependência; a heurística `len(text)//4`
  herdada de `auto_handoff.py` é suficiente para um warning.

---

## Invariantes

- **INV-026-01** — Telemetria é **OPT-IN**: `PIPELINE_CONTEXT_BUDGET=1` ativa;
  ausente = **no-op** (R-01 — pipeline nunca bloqueia por observabilidade).
- **INV-026-02** — `ContextBudgetSnapshot` tem `ConfigDict(extra="forbid")` LITERAL
  (R-08 — schema Pydantic é a linguagem única de contrato).
- **INV-026-03** — Comportamento é **warning-only**, NUNCA hard-block (preserva
  degradação graciosa — R-01).
- **INV-026-04** — Caps por agente vivem em `_context_budget_caps.json`
  (configuráveis sem editar código); default do `#04` = 200k (generoso, evita
  false-positive).
- **INV-026-05** — `EmitResult.context_health` é **opcional** (default `None`);
  `HandoffSchema` cap 2500 tokens ([[ADR-014]]) permanece INALTERADO.

---

## Consequências positivas

- Operador vê `tokens_used_pct` em tempo real via `emit()`.
- Subscore 2.7.6 (LLM Observability) sobe de 9.0 para ≥9.5 (M43-C).
- Caps por agente documentam um contrato implícito de budget.
- `ContextBudgetSnapshot` é validável pre-emit (`extra=forbid` literal).

---

## Consequências negativas

- Novo helper (~150 LOC) + ≥15 testes pytest.
- Cap pode ser subestimado → false-positive warnings (mitigado por cap inicial
  generoso de 200k para o `#04`).

---

## Custo PD

- **Estimado:** EIXO A v4.3.0 (Blocos 01-02 da suíte v4.3-v4.5).
- **Real:** entregue nos Blocos 01-02 (v4.3.0). Este ADR é **canonização retroativa**
  (CO-PA-08-ADR-026) — documenta decisão já em produção; nenhum código novo neste passo.

---

## Rollback

1. **Desativar:** remover `PIPELINE_CONTEXT_BUDGET=1` do `.env` → no-op imediato
   (zero impacto funcional — opt-in).
2. **Remover a camada:** apagar `_context_budget.py` + `context_budget_schema.py` +
   `_context_budget_caps.json` + tornar `EmitResult.context_health` removido (campo
   opcional — sem quebra de `HandoffSchema`).
3. Decisão registrada em `CHANGELOG.md`.

---

## Critério de revisão

Reavaliar em **90 dias pós-v4.3.0** ou se:

- volume de warnings false-positive > 10/dia;
- subscore 2.7.6 cair abaixo de 9.0;
- Anthropic introduzir tokenizer oficial público que invalide a heurística `len//4`.

---

*ADR canonizado por: `04-Executor-Agent` em Bloco 13 passo 13.1 (retroativo) — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação textual operador: <operador> / 2026-05-29 (AskUserQuestion — "Canonizar ADR-026 agora"; fecha CO-PA-08-ADR-026).*
