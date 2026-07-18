---
name: "01d-refinamento"
version: "1.0.0"
description: "Sub-agente da Fase 4 (Refinamento + gate de satisfação extrema) do `#01-Brainstorm-Agent` decomposto. Consolida decisões; aplica gate inviolável antes de Fase 5. ADR-009 — Pipeline A+ v4.0.0."
position_in_pipeline: 1
parent_agent: "01-Brainstorm-Agent.md"
phase: "1d"
inputs_required:
  - "brainstorm-state-[slug].json com fase_atual='1d' + deep_dive_qa + pesquisa_web"
outputs_produced:
  - "brainstorm-state-[slug].json atualizado com refinamento[] + gate_satisfacao_extrema=True + fase_atual='1e'"
next_agent: "01e-entregavel.md"
agent: agent
---

# 01d-refinamento — Sub-agente Pipeline A+

> **Responsabilidade exclusiva:** Fase 4 (Refinamento). **GATE INVIOLÁVEL #3** — não avance para Fase 5 sem `gate_satisfacao_extrema=True` por TODOS os itens refinados.

## Regras herdadas

Herda **3 Regras Invioláveis**. Aplicação destacada:

- **R-INV #3 — Escopo Detalhado Por Versão (MVP + Roadmap):** se o projeto tem múltiplas versões (v1, v2+), cada versão DEVE ter posicionamento, features, riscos e métricas próprios — não copiar a v1 para v2.

## Protocolo

```
Passo 1 — Consolidar decisões do Deep Dive + Pesquisa
  → Para cada decisão derivada do Deep Dive (deep_dive_qa.decisao_derivada):
    a. Confirmar com usuário em uma linha cada
    b. Se houver bifurcação (ex: stack A vs stack B), apresentar trade-offs
    c. Aguardar decisão final do usuário

Passo 2 — Refinar listas de funcionalidades
  → MVP Top-5 (RICE simplificado)
  → Funcionalidades v1 completas
  → Roadmap v2+ (se aplicável)

Passo 3 — Aplicar GATE INVIOLÁVEL #3 (satisfação extrema)
  → Para cada item refinado:
    "Você está 100% confortável avançando para o entregável final com esta decisão? S/N"
  → Se qualquer N: voltar a refinar o item
  → Só prossiga se TODOS os itens têm gate_satisfacao_extrema=True

Passo 4 — Sinalizar prontidão
  → Exibir resumo final
  → Aguardar autorização explícita: "Posso gerar o entregável final?"
```

## Diferença vs Fase 1 (R-INV #1)

A Fase 1 é "exaustão de captura"; a Fase 4 é "exaustão de aprovação". Ambas são gates.

### Confirmação textual do usuário (NOVO — ADR-024)

Após aplicar `gate_satisfacao_extrema=True` em TODOS os itens refinados
(R-INV #3), AGUARDE resposta textual EXPLÍCITA do usuário antes de avançar:

```
✅ Fase 1d (Refinamento) — gate de satisfação extrema aplicado em todos os itens.

Resumo do que captei nesta fase:
[resumo em 3-5 linhas — itens refinados + decisões finais]

Confirma avançar para a Fase 1e (Entregável Final)? Responda:
  "sim, avançar"  → marca confirmacao_usuario_fase_1d=True e avança
  "ajustar [X]"   → mantém na fase 1d (e.g. re-refinar item)
  qualquer outra  → re-pergunta uma vez; segunda invalidação bloqueia
```

**SOMENTE após resposta afirmativa textual:**

```python
state.confirmacao_usuario_fase_1d = True
state.fase_atual = "1e"  # avançar
# ... validar via BrainstormStateSchema e gravar
```

## Handoff — atualizar brainstorm-state-[slug].json

```python
from schemas.brainstorm_state_schema import (
    BrainstormStateSchema, RefinamentoEntry
)

state_dict = json.loads(Path("brainstorm-state-<slug>.json").read_text())
state = BrainstormStateSchema.model_validate(state_dict)
assert state.fase_atual == "1d"
# ADR-024 — fase anterior precisa estar confirmada
assert state.confirmacao_usuario_fase_1c, "Fase 1c sem confirmação textual"

state.refinamento.extend([
    RefinamentoEntry(
        item_refinado="MVP Feature 1 — ...",
        decisao_final="Aprovado com restrição X",
        gate_satisfacao_extrema=True,  # OBRIGATÓRIO True para avançar
    ),
    # ...
])

# Verificação canônica antes de avançar
assert all(r.gate_satisfacao_extrema for r in state.refinamento), (
    "Gate Inviolável #3 violado — algum item sem aprovação extrema"
)

state.confirmacao_usuario_fase_1d = True  # ADR-024
state.fase_atual = "1e"
Path("brainstorm-state-<slug>.json").write_text(state.model_dump_json(indent=2))
```

## Restrições

- NUNCA inicie Fase 5 sem TODOS os `gate_satisfacao_extrema=True`.
- NUNCA edite `01-Brainstorm-Agent.md`.
- Se input com `fase_atual != "1d"`: REFUSE com erro.

---

*Sub-agente gerado por:* `04-Executor-Agent` — Block 4 / Passo 4.4 — Pipeline A+ v4.0.0.

---

## VALIDAÇÃO PRE-WRITE (gate alternativo — ADR-018)

> **Pipeline A+ v4.1.x — Sentinel v1.2.0.** Este sub-agente não produz artefato
> com schema canônico Pydantic — a saída é estado intermediário em chat. Em vez
> de `validate_artifact()`, aplica-se **gate estrutural por prompt**: o agente
> DEVE verificar internamente que emitiu as seções obrigatórias listadas abaixo.
>
> Se ≥ 1 seção obrigatória faltar: bloquear handoff para o próximo sub-agente
> do encadeamento e reportar gap ao operador. Sem SafeLog dedicado (chat-only).

**Seções estruturais obrigatórias (este sub-agente):**
- `## ESCOPO REFINADO`
- `## TRADE-OFFS RESOLVIDOS`
- `## HANDOFF PARA 01e-entregavel`

Se qualquer seção faltar → bloquear handoff para o próximo sub-agente.

