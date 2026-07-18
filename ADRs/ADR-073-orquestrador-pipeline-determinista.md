# ADR-073 — Orquestrador determinístico `/pipeline` com estado persistido

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v6.0.0 (REL-04.3 do roadmap-self-improving, ciclo `redesign-v600`)
**Relaciona:** [[ADR-015]] (gates humanos), [[ADR-021]] (Claude Code como harness), [[ADR-060]] (STOP/GO), [[ADR-014]] (handoff), [[ADR-006]] (SafeLog)

> Fecha **EN-01** (zero runner; gates manuais; handoff copy-paste) e **DR-01**
> (workflows determinísticos para pipelines previsíveis) / **DR-07** (long-horizon).

---

## Contexto

A Pipeline A+ v5.x não tinha runner: `CANONICAL_12_GATES` era checklist manual, o handoff
entre fases era copy-paste de prompt entre sessões, e um gate esquecido falhava em
silêncio (EN-01). O mercado 2026 (DR-01) recomenda workflows determinísticos — código
dirige a sequência — para pipelines previsíveis; e long-horizon (DR-07) pede a tríade
compaction + notas estruturadas externas + subagents com janelas limpas.

## Decisão

Um **orquestrador determinístico** implementado como skill `/pipeline` + duas peças finas
de engine (aditivas, fora do lockstep de `PHASE_LABELS`):

1. **`schemas.cycle_state.CycleState`** — nota estruturada externa persistida em
   `<slug>/pipeline-state.json`. Vocabulário próprio de **7 fases v6**
   (`PHASE_SEQUENCE_V6`), retomável entre sessões. Não toca `PHASE_LABELS` (reconciliação
   é do ADR-069/REL-04.4).
2. **`helpers._cycle_gate`** (CLI + funções puras) — para cada fase: valida os artefatos
   contra o schema canônico (`validate_artifact`), aplica o gate, atualiza o estado e
   registra `ErrorCode` no SafeLog. É a **validação autoritativa ÚNICA** (fim da validação
   dupla intra-agente + pre-emit — REL-04.7m). Exit 0 = passou/awaiting_human; 3 = bloqueado;
   2 = erro de uso.
3. **Skill `/pipeline`** — o loop: ler estado → spawn do subagent → rodar o gate → avançar
   ou bloquear. `verify` spawna `verify-test` ∥ `verify-security` na mesma mensagem
   (paralelismo genuíno) e o gate faz **fan-in** (passa só com ambos válidos).

**Gates humanos preservados em exatamente 3 pontos (ADR-015):** spec (escopo), plan
(execução), retrospective (encerramento). O gate humano só passa com aprovação textual
persistida (`human_approval`); silêncio = STOP default-deny (ADR-060). Os outros 9 gates
viram verificação automática por código.

**Runner SDK programático (`engine/runner.py` via Agent SDK) fica explicitamente FORA
deste ciclo** — avaliar pós-v6.0 com dados do piloto.

## Alternativas rejeitadas

- **Manter checklist/handoff manual** — é o defeito EN-01; rejeitada.
- **Orchestrator-workers como padrão canônico** — refutado (DR-09); o orquestrador aqui é
  um workflow sequencial determinístico, não um roteador dinâmico de workers.
- **Runner SDK já neste ciclo** — escopo maior que o redesign; adiado com dados do piloto.

## Invariantes

- **INV-073-01** — A validação de artefato de fase é feita UMA vez, no gate (não repetida
  no subagent).
- **INV-073-02** — Nenhum gate humano é transposto sem aprovação textual persistida.
- **INV-073-03** — O gate falha FECHADO (bloqueia; nunca avança no escuro).
- **INV-073-04** — `cycle_state`/`_cycle_gate` são aditivos: não alteram `PHASE_LABELS`
  nem o lockstep da engine.
- **INV-073-05** — Fase `verify` só passa com fan-in de `test` E `security`.

## Consequências

**Positivas:** copy-paste 13→0; gate esquecido é impossível (código, não honra); ciclo
retomável; validação única. **Negativas:** o estado é uma superfície nova a manter íntegra
— mitigado por schema Pydantic (`extra=forbid`) + gate falha-fechado + resume idempotente
(testado no E2E `test_pipeline_chain_v6.py`).

## Rollback

Remover a skill `/pipeline` e voltar ao handoff `emit()` manual; `cycle_state`/`_cycle_gate`
são módulos novos e isolados (deletáveis sem afetar a engine). Registrado em `CHANGELOG.md`.

## Critério de revisão

Reavaliar quando houver dados do piloto para decidir sobre o runner SDK programático
(`engine/runner.py`), ou se a máquina de 7 fases precisar de ramificações não-lineares.

---

*ADR canonizado no ciclo `redesign-v600` (v6.0.0, REL-04.3 — commit C11).*
