# Gates por fase — orquestrador `/pipeline` (ADR-073)

O gate executável (`helpers._cycle_gate`) valida os artefatos da fase contra o schema
canônico e aplica os gates. Mapa fase → artefatos → gate.

| Fase (idx) | Artefato(s) `--artifact nome=path` | Schema | Gate CANONICAL_12 / extra | Humano |
|---|---|---|---|---|
| spec (1) | `escopo=` | EscopoSchema | G01 (satisfação) | **escopo** |
| threat (2) | `threat=` | ThreatModelSchema | G02 (signoff) | — |
| plan (3) | `plan=` | PlanoIndexSchema | G03 (DoD) | **execução** |
| execute (4) | `impl_log=` | ImplementationLogSchema | G04 (block DoD) + G10 (log por passo) | — |
| verify (5) | `test=` **e** `security=` | Test ∥ Security | G05 + G07 (fan-in: ambos) | — |
| review (6) | `staff=` **e** `review=` | Staff + Review | G06 (score) | — |
| retrospective (7) | `retro=` | RetrospectiveSchema | G08 (publicação) | **encerramento** |

Notas:
- `CANONICAL_12_GATES` é **position-agnostic** (não renumera) — o mapa fase→gate é feito
  aqui, não na engine.
- **Fan-in da fase 5:** o gate só passa com AMBOS `test` e `security` válidos; um lado
  faltando/ inválido → `blocked` (`VALIDATION_FAIL`). A ordem de término dos dois spawns é
  irrelevante — o gate é idempotente.
- **G10 executável (execute):** o `ImplementationLogSchema` é validado aqui — o gate
  "uma entrada por passo" deixa de ser honra (REL-04.7e).
- **ErrorCode** em bloqueio: `VALIDATION_FAIL` (artefato) ou `GATE_NOT_SATISFIED` (gate
  humano sem aprovação) — registrado no SafeLog cross-projeto.
- **Progress file (REL-05.2):** TODA avaliação de gate (pass OU bloqueio) escreve/atualiza
  `<slug>/progress-<slug>.md` pelo próprio trilho (`helpers._progress_file`), com as 4
  seções obrigatórias (Feito / Falta / Bloqueios / Proximo passo unico — Q3) e timestamp
  do relógio do orquestrador (PROC-02) — nunca por honra do agente. `--feito`/`--falta`
  (repetíveis) enriquecem as seções. Fonte de progresso do ciclo = features-[slug].json +
  progress file + git log; o implementation-log é narrativa auditável, NÃO fonte de
  progresso.
