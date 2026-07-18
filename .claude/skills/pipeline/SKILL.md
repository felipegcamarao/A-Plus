---
name: pipeline
description: Orquestrador determinístico do ciclo da Pipeline A+ v6. Dirige as 7 fases (spec → threat → plan → execute → verify → review → retrospective) — spawna cada subagent, valida o gate executável, avança ou bloqueia. Preserva 3 gates humanos (escopo, execução, encerramento). Estado retomável entre sessões. Use para rodar um ciclo A+ completo.
---

# Skill `/pipeline` — orquestrador determinístico do ciclo A+ v6

Você dirige o ciclo da Pipeline A+ v6 como um **workflow determinístico** (código dirige a
sequência; ADR-073). Para cada fase: spawn do subagent → ao retornar, rode o gate
executável → avance ou bloqueie. Sem copy-paste manual entre fases (o defeito EN-01 da v5).

## Máquina de estados (7 fases)

| # | Fase | Subagent | Artefato / schema | Gate humano? |
|---|---|---|---|---|
| 1 | spec | `spec` | escopo (EscopoSchema) + context | **SIM — escopo** |
| 2 | threat | `threat` | threat-model (ThreatModelSchema) | não |
| 3 | plan | `plan` | 00-INDEX (PlanoIndexSchema) | **SIM — execução** |
| 4 | execute | `executor` | implementation-log (ImplementationLogSchema) | não |
| 5 | verify | `verify-test` ∥ `verify-security` | TestReport ∥ SecurityReport | não (fan-in) |
| 6 | review | `review` | StaffReview + ReviewReport | não |
| 7 | retrospective | `retrospective` | Retrospective (RetrospectiveSchema) | **SIM — encerramento** |

Estado em `<slug>/pipeline-state.json` (`schemas.cycle_state.CycleState`) — retomável
entre sessões (`/pipeline resume`). Memória de sessão (REL-05.2): o gate escreve
`<slug>/progress-<slug>.md` a cada avaliação; a retomada lê progress +
`features-<slug>.json` + git log (o implementation-log é narrativa auditável, não fonte
de progresso). Ver `references/gates.md` e `references/resume.md`.

## Loop por fase

1. **Leia o estado** (`pipeline-state.json`; se ausente, inicialize em `fase_atual=1`,
   `status=running`).
2. **Spawn do subagent** da fase corrente (Task tool), passando os artefatos das fases
   anteriores. Na fase 5, spawne `verify-test` e `verify-security` **na mesma mensagem**
   (2 Task calls paralelas, janelas limpas, insumos disjuntos). Passe também o
   `cycle_run_id` do ciclo (`helpers._cycle_gate.cycle_run_id`): a fase que ler memória
   emite `memory_surfaced` via `memory_reader --emit-telemetry --run-id <cycle_run_id>`
   (mandato OBS-REV-01 — ver `protocolos-aplus/references/memoria.md`).
3. **Rode o gate executável** ao retorno:
   ```
   python -m helpers._cycle_gate --project-dir <projeto> --phase <N> \
       --artifact <nome>=<caminho> [--artifact ...] [--approval "<GO textual>"]
   ```
   - exit 0 → a fase passou; o estado avançou (ou entrou em `awaiting_human`).
   - exit 3 → BLOQUEADO: leia o `error_code` e o diagnóstico no stderr/estado, corrija com
     o subagent, e re-rode o gate. **Nunca avance no escuro.**
   - exit 2 → erro de uso (fase/estado inválido).
4. **Repita** para a próxima fase até `status=done`.

O gate valida o artefato contra o schema canônico (`validate_artifact`) — é uma ÚNICA
validação autoritativa (fim da validação dupla intra-agente + pre-emit — REL-04.7m).

## Os 3 gates humanos (ADR-015 / ADR-060)

Nas fases spec, plan e retrospective, o gate só passa com **aprovação textual** do
operador (`--approval "<GO>"`). Sem ela, o gate bloqueia com `GATE_NOT_SATISFIED` e o
estado vira `awaiting_human`: **grave o estado, apresente o STOP/GO ao operador e ENCERRE
o turno**. Só retome com `/pipeline resume` após o GO textual (silêncio = STOP,
default-deny). Os outros gates são verificação automática por código.

## Segurança

Os subagents carregam só 3-5 linhas de invariante + referência à skill `protocolos-aplus`;
o enforcement anti-injeção/segredo é do hook (ADR-070). O orquestrador nunca ecoa payload.
