# Retomada do ciclo — `/pipeline resume` (ADR-073)

O ciclo é retomável entre sessões porque o estado vive em `<slug>/pipeline-state.json`
(tríade long-horizon: compaction + nota estruturada externa + subagents com janelas
limpas). A retomada NÃO reexecuta fases já concluídas.

## Protocolo

1. **Carregue** `pipeline-state.json` (`CycleState`). Leia `fase_atual` e `status`.
2. Decida pelo `status`:
   - `running` → continue o loop normal na `fase_atual` (spawn do subagent + gate).
   - `awaiting_human` → o ciclo parou num gate humano (spec/plan/retrospective). Apresente
     o artefato ao operador e AGUARDE o **GO textual**. Só então re-rode o gate da fase com
     `--approval "<texto do operador>"`. Com GO, o estado avança; sem (STOP/silêncio),
     registre as pendências e encerre — **nunca** "alerta e segue" (ADR-060).
   - `blocked` → houve falha de gate (artefato inválido / subresultado faltando). Leia o
     `error_code` e o `detail` do último `PhaseResult` em `results`, corrija com o subagent
     da fase, e re-rode o gate. O estado não avança até o gate passar.
   - `done` → ciclo encerrado; nada a retomar.
3. **Idempotência:** re-rodar o gate de uma fase já passada é seguro (o gate é função pura
   dos artefatos + aprovação). O `advance_state` só avança quando o resultado é `passed` e,
   em gate humano, há aprovação textual.

## Memória de sessão — tríade de retomada (REL-05.2)

A reconstrução de contexto numa sessão nova lê a tríade: `<slug>/progress-<slug>.md`
(última atualização: fase corrente, bloqueios e o **próximo passo único**) +
`<slug>/features-<slug>.json` (CAs pendentes, `pending_ids`) + `git log` (blocos MB-N
já commitados — convenção CONTRIBUTING §13). O trilho do gate escreve o progress a cada
avaliação (ver `gates.md`); o `implementation-log` é narrativa auditável, **não** fonte
de progresso. Progress inválido/truncado → fail-closed (`ProgressFormatError`): caia no
fallback git + features e re-rode o gate da fase — **nunca** retome de arquivo
corrompido.

## Invariante

O `resume` **exige que a aprovação humana esteja registrada no estado** (`human_approval`)
para transpor um gate humano — não há caminho que avance um gate humano sem o GO textual do
operador persistido.
