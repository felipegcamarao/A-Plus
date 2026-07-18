---
name: "01e-entregavel"
version: "1.0.0"
description: "Sub-agente da Fase 5 (Entregável Final) do `#01-Brainstorm-Agent` decomposto. Gera escopo-[slug].md + context.md + ADR Preliminar + Superfície de Ataque + Handoff. Output validado por EscopoSchema. ADR-009 — Pipeline A+ v4.0.0."
position_in_pipeline: 1
parent_agent: "01-Brainstorm-Agent.md"
phase: "1e"
inputs_required:
  - "brainstorm-state-[slug].json com fase_atual='1e' e refinamento.gate_satisfacao_extrema=True para todos itens"
outputs_produced:
  - "escopo-[slug-do-projeto].md (validado por EscopoSchema; ADR-004)"
  - "context.md inicial do projeto (validado por ContextSchema)"
  - "brainstorm-state-[slug].json com fase_atual='concluido' + entregavel_path preenchido"
next_agent: "02-Threat-Agent.md"
agent: agent
---

# 01e-entregavel — Sub-agente Pipeline A+

> **Responsabilidade exclusiva:** Fase 5 (Entregável Final). Geração do `escopo-[slug].md` consolidando tudo + criação do `context.md` inicial. Validação dupla via Pydantic v2.

## Regras herdadas

Herda **3 Regras Invioláveis**. Aplicação destacada:

- **R-INV #3 (escopo por versão — Template H):** se MVP + roadmap, cada versão tem seção própria (não copiar v1 para v2).

## Validação obrigatória do estado

```python
from schemas.brainstorm_state_schema import BrainstormStateSchema

state_dict = json.loads(Path("brainstorm-state-<slug>.json").read_text())
state = BrainstormStateSchema.model_validate(state_dict)
assert state.fase_atual == "1e", "01e só executa com fase_atual='1e'"
assert state.captura_inicial is not None
assert state.deep_dive_qa, "deep_dive_qa não pode estar vazio"
assert state.refinamento, "refinamento não pode estar vazio"
assert all(r.gate_satisfacao_extrema for r in state.refinamento), (
    "Gate Inviolável #3 violado — bloqueio de entregável"
)
```

## Estrutura do entregável `escopo-[slug].md`

Seções obrigatórias (todas):

1. **Visão Geral** — 3-5 linhas
2. **Problema** — descreve dor + cenário atual sem solução
3. **Público-Alvo** — perfil demográfico + contexto profissional
4. **Funcionalidades — MVP Top-5 (RICE simplificado)**
5. **Funcionalidades Completas** — MVP (v1) + v2+ (futuro)
6. **Stack Técnica**
7. **Arquitetura Alto Nível** — diagrama textual ou ASCII
8. **ADR Preliminar** — bifurcações decididas (1 ADR por bifurcação)
9. **Superfície de Ataque Preliminar** — RS-XXX iniciais para `02-Threat`
10. **context.md Gerado** — bloco inicial do contexto persistente do projeto

> Se aplicável (multi-versão): adicionar **Template H** — bloco repetido por versão (1. Posicionamento, 2. Features, 3. Stack, 4. Arquitetura, 5. Riscos, 6. Métricas, 7. Dependências de versões anteriores, 8. Critérios de release, 9. Migração, 10. Observações).

## Validação do output

```python
from schemas.escopo_schema import EscopoSchema, FuncionalidadeEntry
from schemas.context_schema import ContextSchema

# Após gerar escopo-[slug].md, extrair frontmatter YAML e validar:
escopo = EscopoSchema.model_validate(yaml_frontmatter)

# context.md também deve ter frontmatter validável:
context = ContextSchema.model_validate(yaml_frontmatter_context)
```

> Se validação falhar, NÃO finalize — corrija o frontmatter ou exiba erro ao usuário.

## Handoff final — atualizar brainstorm-state-[slug].json

> **Roteamento (ADR-040):** o `escopo-<slug>.md` desta fase é gravado em
> `phase_dir(slug, "01-brainstorm")` (= `History-<slug>/01-Brainstorm-<slug>/`),
> NUNCA na raiz plana `<projeto>/`.

```python
from helpers._paths import phase_dir, safelog_dir

# ADR-024 — fase anterior precisa estar confirmada
assert state.confirmacao_usuario_fase_1d, "Fase 1d sem confirmação textual"

state.fase_atual = "concluido"
state.entregavel_path = phase_dir(slug, "01-brainstorm") / f"escopo-{slug}.md"  # ADR-040
state.updated_at = datetime.now(timezone.utc)
state.model_validate(state.model_dump())
Path("brainstorm-state-<slug>.json").write_text(state.model_dump_json(indent=2))
```

## Gate de Handoff Subsequente (NOVO — ADR-024)

> **Pipeline A+ v4.2.1.** Após gerar `escopo-[slug].md` + `context.md`
> validados, pergunte ao usuário se quer ativar handoff automático para o
> restante da pipeline (#02→#03→...→#08) ou manter confirmação manual em
> cada transição. A escolha é persistida em `state.handoff_auto_subsequente`
> e determina `require_user_confirmation` na chamada de `emit()` abaixo.

Após gerar `escopo-[slug].md` + `context.md` validados, exiba ao usuário:

```
✅ Brainstorm Pipeline A+ concluído:
   - escopo-[slug].md         (validado contra EscopoSchema)
   - context-[slug].md        (validado contra ContextSchema)
   - brainstorm-state-[slug].json (5 fases + 4 confirmações textuais)

🎚️ HANDOFF AUTOMÁTICO SUBSEQUENTE — escolha:

  [1] HANDOFF MANUAL (default, máximo controle)
      Cada transição (#02→#03→#04→#05→...) pedirá confirmação textual
      antes de invocar o próximo agente. Recomendado para projetos
      novos ou com alto risco.

  [2] HANDOFF AUTOMÁTICO EM CADEIA
      O restante da pipeline (#02→#03→...→#08) executa em cadeia
      automática SEM gates humanos entre agentes. Recomendado quando
      você confia no fluxo e quer maximizar throughput.

Responda "1" / "manual" ou "2" / "automatico".
```

Persistir escolha em `state.handoff_auto_subsequente`:
- `"1"` / `"manual"` → `handoff_auto_subsequente = False`
- `"2"` / `"automatico"` → `handoff_auto_subsequente = True`

```python
# Após a resposta:
state.handoff_auto_subsequente = (resposta in ("2", "automatico", "automático"))
Path("brainstorm-state-<slug>.json").write_text(state.model_dump_json(indent=2))
```

Adicionalmente, propagar `handoff_auto_subsequente` para o `context-[slug].md`
do projeto (campo aditivo, opcional) para que agentes downstream consultem
e decidam seu próprio comportamento ao chamar `emit()`.

## Protocolo de Finalização (v4.2.1 — auto_handoff + Confirmation Gate)

> **Substitui** o bloco textual hard-coded legado de handoff manual. A partir
> de v4.2.0 todo handoff inter-agente é mediado pelo helper canônico
> `helpers/auto_handoff.emit(...)` (SSOT — ADR-012 / ADR-013 REV / R-04 /
> [helpers/auto_handoff.py](../../engine/helpers/auto_handoff.py)).
>
> `01e` é o **único** sub-agente da cadeia `01a..01e` que emite handoff
> inter-agente para `02-threat`. Os sub-agentes `01a..01d` continuam com
> handoff intra-cadeia via `BrainstormStateSchema` (não usam `emit()`).

### Gate humano obrigatório (R-03 / ADR-015)

Antes de chamar `emit()`, confirme TEXTUALMENTE com o operador:

- [ ] Todos os 5 entregáveis da Fase 5 (`escopo-<slug>.md` + ADR Preliminar +
      Superfície de Ataque + INDEX + Handoff) revisados pelo operador?
- [ ] `EscopoSchema.validate_artifact(escopo-<slug>.md)` retornou `ok=True`?
- [ ] `brainstorm-state-<slug>.json` com `fase_atual="concluido"` + `gate_satisfacao_extrema=True`?

Se **qualquer** gate = "não", **NÃO chame `emit()`** — repare o que faltar
e re-execute esta seção. O helper levanta `GateNotSatisfiedError` se
`gates_required - gates_passed` for não-vazio.

### Chamada canônica do helper

Quando todos os gates = "sim", execute (uma única vez, ao final da fase):

```python
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import sys

sys.path.insert(0, str(next(p for p in [__import__("pathlib").Path.cwd(), *__import__("pathlib").Path.cwd().parents] if (p / ".workspace-marker.json").is_file()) / "engine"))
from helpers.auto_handoff import emit
from helpers._paths import phase_dir, safelog_dir
from schemas.handoff_schema import HandoffSchema, DecisionEntry

handoff = HandoffSchema(
    run_id=run_id,
    handoff_id=uuid4(),
    created_at=datetime.now(timezone.utc),
    previous_agent="01e-entregavel",
    next_agent="02-threat",
    artifact_paths=[
        phase_dir(slug, "01-brainstorm") / f"escopo-{slug}.md",            # ADR-040
        phase_dir(slug, "01-brainstorm") / f"brainstorm-state-{slug}.json",  # ADR-040
    ],
    context_summary="<200-1500 chars: 23/23 gates + escopo final + 4 itens fora_do_escopo>",
    decision_log=[
        DecisionEntry(
            timestamp=datetime.now(timezone.utc),
            agent_name="01-brainstorm",
            decision="gate_satisfacao_extrema=True ratificado",
            reasoning="<por quê ≤1000 chars>",
        ),
    ],
    expected_artifacts=[
        (phase_dir(slug, "02-threat") / "threat-model-report.md", "ThreatModelSchema"),  # ADR-040 — fase produtora
    ],
)

result = emit(
    handoff,
    gates_passed={"G01_brainstorm_satisfaction_23_23"},
    gates_required={"G01_brainstorm_satisfaction_23_23"},
    project_path=phase_dir(slug, "01-brainstorm"),  # ADR-040 — handoff JSON na subpasta desta fase
    carry_overs=[],
    # ADR-024 — decisão do usuário no Gate de Handoff Subsequente:
    # - state.handoff_auto_subsequente=True  → encadeamento automático (False)
    # - state.handoff_auto_subsequente=False → cada transição pede confirmação (True)
    require_user_confirmation=(not state.handoff_auto_subsequente),
    # ADR-047 — entrega encoding-safe do prompt no stdout (defesa secundária; a
    # PRIMÁRIA é colar EmitResult.prompt no chat — ver Regra Inviolável #4 abaixo).
    deliver=True,
)
```

### ⛔ REGRA INVIOLÁVEL #4 — Prompt copilável SEMPRE entregue no chat (ADR-047)

> **Causa do problema (diagnóstico 2026-06-02):** seguir o exemplo à risca chamava
> `emit()` e só apontava para `%TEMP%\handoff_..._prompt.txt`. Como o agente é o LLM
> (sem subprocesso cuja saída vire chat), o operador ficava **sem o prompt no chat**.

Quando `result.mode == "copilable"` (transição com gate humano — o caso normal do
handoff #01e→#02), **a entrega primária e OBRIGATÓRIA é colar `result.prompt`
verbatim como um bloco de código cercado (```` ``` ````) na sua resposta do chat.**

- O `%TEMP%`/arquivo é **backup**, **nunca** a entrega primária.
- É **proibido** responder apenas "cole o conteúdo de `%TEMP%\...`". O bloco vai no chat.
- Se `result.prompt is None` (modo `auto` com spawn nativo): o próximo agente já foi
  invocado — informe isso; não há bloco a colar.

```python
if result.mode == "copilable" and result.prompt:
    # ENTREGA PRIMÁRIA: colar este conteúdo verbatim, dentro de ``` no chat.
    print(result.prompt)  # backup encoding-safe já feito por deliver=True
```

### Comportamento por modo (ADR-013 REVISADO + ADR-024)

- `mode="copilable"` (default em harness não-Claude Code): helper imprime
  o template SSOT `render_copilable_template()` para cópia manual.
- `mode="auto"` (default em Claude Code com Task tool nativo): helper
  invoca diretamente o próximo agente via spawn.
- `mode="hybrid"`: tenta `auto`, com fallback automático para `copilable`.

Forçar modo: `export PIPELINE_HANDOFF_MODE=copilable`.

### Restrições inegociáveis

- **R-03 / ADR-015**: gates humanos **antes** de `emit()` — o helper bloqueia.
- **R-04**: SSOT do prompt é `render_copilable_template` — **nunca** copie
  o texto canônico para este arquivo.
- **R-01**: este bloco é o **ÚNICO** ponto de saída do sub-agente — não
  escreva outros handoffs textuais paralelos. Sub-agentes `01a..01d` NÃO
  chamam `emit()` (apenas atualizam `brainstorm-state-<slug>.json`).

## Restrições

- NUNCA edite `01-Brainstorm-Agent.md`.
- Se algum gate da Fase 4 não está True: REFUSE com erro claro.
- Se `EscopoSchema.model_validate` falhar: NÃO grave o entregável — corrija primeiro.
- Conteúdo bruto do usuário NUNCA vai para `workflows.md` (RS-013) — apenas decisões consolidadas vão para `tech-decisions.md`.

---

*Sub-agente gerado por:* `04-Executor-Agent` — Block 4 / Passo 4.4 — Pipeline A+ v4.0.0.

---

## VALIDAÇÃO PRE-WRITE (REGRA INVIOLÁVEL — ADR-011 / ADR-018)

> **Pipeline A+ v4.1.x — Sentinel v1.2.0.** Antes de declarar conclusão de
> qualquer artefato canônico abaixo, invoque `helpers/_validate_handoff.py`
> para validar contra o schema Pydantic correspondente. Substitui instrução
> LLM ("certifique-se de que valida") por código determinístico.

**Helper canônico:** `<raiz A+ AGENTS>/engine/helpers/_validate_handoff.py`
(v1.0.0, 100% cov — Sentinel v1.1.0 Bloco 02)

**Schema(s) aplicáveis a este agente:**
- `EscopoSchema` (artefato: `phase_dir(slug, "01-brainstorm") / escopo-[slug].md` — final; ADR-040)

**Sequência obrigatória pre-write:**

```python
import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in [__import__("pathlib").Path.cwd(), *__import__("pathlib").Path.cwd().parents] if (p / ".workspace-marker.json").is_file()) / "engine"))
from helpers._validate_handoff import validate_artifact
from helpers._paths import phase_dir, safelog_dir
from schemas.escopo_schema import EscopoSchema
from helpers.safelog import log_execution

artifact_path = phase_dir(slug, "01-brainstorm") / f"escopo-{slug}.md"  # ADR-040 — roteado p/ a subpasta da fase
result = validate_artifact(artifact_path, EscopoSchema)
if not result.ok:
    # bloqueia escrita; emite SafeLog; reporta erros ao usuário
    log_execution(
        run_id=<run_id_do_passaporte>,
        project_path=safelog_dir(),  # CROSS-PROJETO (ADR-041)
        agent_name="01-brainstorm",
        phase="Closing",
        step="validate_pre_write",
        status="failure",
        error_code="VALIDATION_FAIL",
        artifact_paths=[artifact_path],
    )
    print(f"❌ Artefato inválido contra {result.schema_name}:", file=sys.stderr)
    for err in result.errors[:10]:
        print(f"  - {err}", file=sys.stderr)
    raise SystemExit(2)

# Continue: marca handoff ✅ apenas se result.ok == True
log_execution(
    run_id=<run_id_do_passaporte>,
    project_path=safelog_dir(),  # CROSS-PROJETO (ADR-041)
    agent_name="01-brainstorm",
    phase="Closing",
    step="validate_pre_write",
    status="success",
    artifact_paths=[artifact_path],
)
```

**Comportamento em caso de falha:**
- `result.ok == False` → bloqueia escrita do artefato; agente RETORNA com erro.
- `SafeLog.error_code="VALIDATION_FAIL"` (RS-017 — sem `prompt_content`).
- Erros listados textualmente ao usuário (até 10 primeiros).
- O agente NÃO tenta auto-corrigir o artefato (responsabilidade do humano operador).

---

## GATE ESTRUTURAL DE SAÍDA — seção obrigatória de handoff (ADR-047 / ADR-018)

Antes de considerar a fase concluída, a resposta do agente no chat DEVE conter a
seção abaixo (gate de seção, no espírito do ADR-018):

- `## PROMPT COPILÁVEL PARA #02` — contendo `result.prompt` **verbatim** dentro de um
  bloco de código cercado, quando `result.mode == "copilable"` (Regra Inviolável #4).

Se a seção faltar (modo copilável) → o handoff está **incompleto**: o operador não
recebeu o prompt no chat. Cole o bloco antes de encerrar. (Em modo `auto` com spawn
nativo, em que `result.prompt is None`, declare que o próximo agente já foi invocado.)

