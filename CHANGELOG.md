# Pipeline A+ — CHANGELOG

> Histórico de releases da Pipeline A+. Linha do tempo: v3.0.0 → v4.0.0 → v4.1.0 → v4.2.0 → v4.2.1 → (v4.3.0 fundação) → v4.4.0 → v4.5.0 → **v5.0.0 → v5.2.0 → v5.2.1 → v5.3.0 → v5.4.0 → v5.5.0 → v5.6.0 → v6.0.0 → v6.1.0 → v6.2.0**.
> O formato é baseado em [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e o projeto adere a [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
> **SSOT invertida:** as entradas v5.x são derivadas dos `implementation-log-<slug>.md` (Fase 4 — `#04-Executor`); os docs **LÊEM** o impl-log e **NUNCA** escrevem nele.
> A v5.1.0 foi SEPULTADA formalmente na v5.4.0 (`ADR-056` — a reserva "memória híbrida SQLite FTS5" foi cancelada por decisão; o número jamais será usado).

---

## [Unreleased]

### Fixed

- **Trilha SafeLog do security-hook (ADR-070):** `"security-hook"` adicionado ao
  Literal `AGENT_NAMES` do `SafeLogEntry` (extensão ADITIVA — precedente do campo
  `deselected` do TestReportSchema, engine-v620; fora do lockstep com
  `_CANONICAL_AGENT_PREFIXES`, que cobre só os 13 agentes de ciclo). Antes, TODA
  escrita de trilha do hook falhava validação e degradava em RuntimeWarning
  best-effort (R-01) — o bloqueio de segredo funcionava (exit 2), mas o ADR-070
  não deixava rastro no safelog. Contrato de exit codes (0/2) e anti-eco
  INALTERADOS (T1H/T5H verdes sem edição). +3 testes
  (`tests/eval/test_security_hook_safelog.py`); fixture autouse
  `crossproject_safelog_dir` estendida a `helpers._paths.safelog_dir` para a
  suíte seguir hermética (a trilha agora persiste de verdade).

## [6.2.0] - 2026-07-04 — Engine enxuta + observabilidade operacional: a maior remoção da história da engine, com SLO real e recalibração cega (REL-06)

**Sexto e ÚLTIMO ciclo do roadmap-self-improving (`roadmap-self-improving/REL-06-engine-observabilidade-v6.2.0.md`), slug `engine-v620` — 3º ciclo completo da v6, 2º dogfooding (a engine como produto) e FECHAMENTO do roadmap inteiro (REL-01..REL-06; matriz 99 auditada a 100%).** 7 fases TERMINAL via `/pipeline` (`status=done`); **3 gates humanos canônicos + 2 gates EXTRA com GO textual** (gate 4 de aposentadorias/sanitização; gate 5 da recalibração cega); 26 commits todos R-01 verde POR COMMIT (`bb24f80`..fechamento). Ciclo de **SUBTRAÇÃO**: 1.413 linhas de produto arquivadas + 3.053 linhas de teste deletadas ATRELADAS, com o trilho fail-closed recusando conclusão prematura sob pressão máxima de encerramento (CA-24 mantido `false` até o desvio R-03 aprovado). Nota de modo: as 7 fases em fallback general-purpose por referência; skills A+ registradas nativamente pelo harness a partir do meio do ciclo (pós-MB-7), subagents seguiram fallback (Q6 permanece carry-over).

> **Números de release:** suíte **1337/31/4 → pico 1432/31/4 (+95 testes) → 1265 passed / 21 skipped / 4 deselected** (redução 100% atrelada a lotes aprovados no gate 4 — nunca poda silenciosa), cov **89,90% → 91,39%**; CI local **6 → 8 gates, 8/8 VERDE** (novos: gate SLO com teste negativo + report SLO real a cada CI); verify-security **9.6** (14 RS: 13 plenos + RS-BLD-008 PARCIAL honesto; defesas RS-012..015 **diff 0 bytes** vs v6.1.0); review **9.2/10 APROVADO COM RESSALVAS** (staff 9.1); retrospectiva **9.2/10 — 1º uso da tabela CANÔNICA de pesos (`ADR-077`)**.
> **Mudança de base do score de processo:** a série histórica muda de base NESTE release — o 9.3 do `memoria-v610` foi computado no fallback v5; este 9.2 usa a coluna canônica FerramentaInterna da SSOT `docs/scoring-engine.md` §5 (pelos pesos antigos seria ~9.24, mesma banda). Comparar séries exige a nota.
> **SLI applied/surfaced:** acumulado **0,60** (1ª medição, v6.1.0: 5→3) + **0,67 deste ciclo** (6 surfaced → 4 applied declarados na retrospective; 2 NÃO declarados por honestidade do SLI); emissão de `memory_surfaced` em TODAS as fases leitoras (mandato OBS-REV-01 cumprido — F01/F02/F03/F04/F07 no safelog com o run_id determinístico do ciclo).

### Added

- **REL-06.3 — `engine/config.py` (SSOT de layout, `ADR-075`):** única fonte de `PHASE_LABELS` (13, leitura v5), `PHASE_LABELS_V6` (7), prefixo `History-` e segmentos do arquivo `agents/`; consumo em tempo de chamada por `_paths`/`_zero_poluicao`; mapa nome-curto v6 vira DERIVAÇÃO (fim da 2ª tabela em lockstep manual). Renomear fase/prefixo propaga sem edição dupla — provado por teste com oráculo INDEPENDENTE (testes-oráculo proibidos de importar a config, guard executável anti-tautologia RS-CFG-006) + portabilidade REL-03.8 9/9. Sentinela G-a migrada no MESMO commit (`69b93dd`).
- **REL-06.4 — Safelog multi-processo (`ADR-076`):** fila por PID + merge determinístico com `os.rename` como ponto de commit, decidido por **benchmark de critério PRÉ-FIXADO antes de rodar** (S0 status-quo REPROVADO com 563 perdas medidas — a ameaça EN-06 provada com dados; S2 vence S1 por ~10x no p95: 0,948 ms vs 10,104 ms, reproduzido em 3 rodadas); stress permanente com **6 processos REAIS** que ENCONTROU corrida real do NTFS antes de nascer verde (retry EACCES confinado ao caminho de fila); append-only e cadeia anti-leak preservados por construção + teste (RS-SLG-004); rotação exige o mesmo lock (`d9a6074`).
- **REL-06.5 — `python -m helpers.slo_report` + gate de SLO na CI:** p50/p95/p99, custo por agente/ciclo, failure-rate vs SLO 2%, completeness vs SLO 95% (SSOT `ADR-054`), SLI applied/surfaced acumulada e tendência entre ciclos — saída confinada a agregados (RS-TEL-003, teste adversarial prova AUSÊNCIA de payload). CI local 6→8 gates: [7/8] teste NEGATIVO permanente (fixture sintética violada ⇒ exit 1 ⇒ CI vermelha — alarme que MORDE, com evidência real de CI vermelha durante o ciclo) + [8/8] report `--report-only` sobre o safelog real a cada CI (`a87692c`). `_DASHBOARD.md` ganhou as lentes 7 (cadência SLO) e 8 (pós-sanitização) — GV-14 fechado.
- **MB-5 — `engine/scoring.py` + `ADR-077` (PROC-03):** tabela de pesos por fase × tipo de projeto canonizada na SSOT `docs/scoring-engine.md` §5 com lar vivo em código (`PESOS_DIM_27_CANONICOS` realocada no MESMO commit do lote A); gate lockstep doc↔código verde sem afrouxamento. 1º uso real na retrospective do próprio ciclo.
- **MB-5 — miúdos de schema/trilho:** `TestReportSchema.deselected` (extensão aditiva); relógio de frontmatter monotônico no cycle-gate (`evaluate_frontmatter_clock`, **opt-in** — mandato de uso → DEBT §8 OBS-REV-04); guards executáveis do `_docs_generator` (`KNOWN_PLACEHOLDERS` + saída sem placeholder órfão — decisão REL-04.7j IMPLEMENTADA, PR-26); glob do `artifact_inventory` corrigido p/ `docs-report.md` plano (carry-over ENGINE do Videos Agent, CA-16).
- **+95 testes novos** (MB-1 +14 leak-superset · MB-2 +10 layout-config · MB-3 +4 stress multi-processo · MB-4 +16 slo_report · MB-5 +51 curadoria/reader/pesos/relógio/simetria).

### Changed

- **`context_schema.fase_atual`: le=12 → le=7** (Q3 do gate 1), precedido de grep-prova de que nenhum artefato vivo v6 escreve fase > 7; teste negativo com `fase_atual=8` rejeitado (`164677e`).
- **`_curation_gate` endurecido (OBS-REV-02/03):** semântica da ÚLTIMA linha `Status` DOCUMENTADA no docstring com justificativa pelo caso real (backlog acumula Status por APPEND) + confinamento provado por teste; `_semver_key` falha FECHADO com `VALIDATION_FAIL` em versão malformada (fim do ValueError cru) (`dd1f972`).
- **Cobertura do `memory_reader`: 76% → 90%** (L1 do REL-05) com 29 testes de CLI/caminhos de erro, zero mudança de comportamento (defesas RS-014 verdes SEM edição).
- **CONTRIBUTING §13.4 (OBS-REV-05):** trilha G10 passa a valer para TODO bloco do ciclo, INCLUSIVE os executados pelo orquestrador — artefatos + commit não substituem o log; trilha retroativa do MB-7 gravada no fechamento.
- **Base do score de processo:** fim do fallback v5 declarado — a coluna canônica da tabela `ADR-077` passa a ser a base da série (nota de comparabilidade acima).

### Removed / Archived (pós-GO do gate 4 EXTRA — tabela única íntegra, SEM vetos; 4 lotes staged revertíveis, suíte verde POR commit, delta 100% atrelado)

- **Lote A (`1177226`):** aposentadoria TOTAL dos 3 orchestrator-states v5 com uso ZERO medido DUPLO (telemetria all-time + grep com a régua "teste do próprio schema não conta") — `plan_orchestrator_state` (268 linhas) + `threat_orchestrator_state` (342) + `sentinel_orchestrator_state` (390) = **1.000 linhas → `History/schemas-orquestradores-v5/`** (descarte híbrido `ADR-039`/`ADR-072`, identidade git preservada); `PESOS_DIM_27_CANONICOS` realocada p/ `engine/scoring.py` no MESMO commit; **154 testes atrelados** (152 passed + 2 skipped documentados dentro de arquivos aprovados) — suíte 1432/31/4 → 1280/29/4. `brainstorm_state` MANTIDO — o uso medido duplo o salvou do default (uso vivo: harness T2 da eval congelada + re-export; gate de profundidade `ADR-050` é código de segurança vivo). Snapshot virou ASSERÇÃO executável (`_RETIRED_ARCHIVED_MODULES` frozen-que-só-encolhe).
- **Lote B (`d9239dd`):** 4 helpers órfãos (uso zero nas 2 pernas) — `_smoke_subplanos` (96 linhas, drift documental provado) + `_migrations` (69, migração concluída por vacuidade) + `migrate_v3_to_v4` (109, zero projeto v3.x) + `otel_genai` (139, **EN-08**: semconv GenAI segue Development/instável com `gen_ai.system` depreciado; `ADR-054` permanece registro histórico com caminho de retorno) = **413 linhas → `History/helpers-aposentados-v620/`**; **14 testes atrelados** (5+6+3); 2 edições em Templates + mensagem de erro do `context_schema` reescrita p/ não apontar script inexistente — suíte 1280/29/4 → 1266/29/4.
- **Lote C (`0274be8`):** sanitização de regeneráveis gitignored (28 `__pycache__`, `.pytest_cache` raiz+engine, `.coverage` raiz+engine, `sentinel-memory/` ÓRFÃO da raiz — os 2 vivos de `engine/` conferidos INTACTOS) + comentário `.gitignore` órfão-vs-vivo sem esconder consumo real + **Q6: os 8 skips FILE_NOT_FOUND removidos como lote único** (as 8 entradas eram 100% da HISTORICAL_MATRIX de `test_full_pipeline_validation.py`; paths confirmados inexistentes; arquivo INTEIRO sai p/ não quebrar por vácuo: **-8 skipped E -1 passed**, exceção controlada declarada) — suíte 1266/29/4 → **1265/21/4**.
- **Lote D (`3908e6e`, governança pura — delta 0):** sunset item-a-item das 104 entradas renovadas em bloco no REL-05 (GV-19): **64 renovar → v6.4.0** (com consumidor nomeado por entrada) + **23 aposentar por status** (INV-058-02: zero deleção física — 108 entradas antes == depois) + **1 reescrita** (RS-PA-012 desamarrada do 02d arquivado); catálogo fecha em **83 ativas + 25 aposentadas**; `entries_due_for_review('v6.2.0') = []` — dívida de sunset ZERADA.
- **Piso da suíte: 1337/31/4 → 1265/21/4, 100% atrelado a lotes com GO** — reconciliação aritmética exata por lote; reversibilidade PROVADA por `git revert` de amostra; zero item de `memory/`, `ADRs/`, `apoio-c3/`, `memoria-v610/` ou `History/agents-v5.3.0` tocado (RS-SAN-001).

### 1º relatório SLO com dados REAIS (condição de release 5 — linha de base honesta)

`slo-report-v530-v610.md` (720 entradas válidas, 564 ciclos, snapshot 2026-07-03): **failure-rate 26,11% VIOLADO** vs SLO 2% (dominado por `cycle-gate-*-blocked` de execuções da SUÍTE — gates mordendo, não falha real de pipeline) e **telemetry-completeness 20,83% VIOLADO** vs SLO 95% (mai=0% pré-instrumentação; poluição de ~8 entradas/rodada de pytest caracterizada — ACH-03). Latência p50=0/p95=3/p99=6 ms; custo total USD 2,136 concentrado em 03-plan (~70%). **A violação histórica é ESPERADA e declarada como linha de base** — por necessidade MEDIDA o gate 8/8 nasce `--report-only` (imprime a violação a cada CI, exit 0 por design) e quem MORDE é o teste negativo permanente sobre fixture sintética (RS-SLO-007). O que falta — janela `--since` + critério objetivo de flip-to-enforcing — está REGISTRADO com dono e alvo (OBS-REV-06, DEBT §8, v6.3.0): gate report-only sem critério de flip é o decorativo de amanhã (antipadrão canonizado na retrospective).

### Recalibração cega (GAP-NEW-113 — gate 5, MB-7) — EXECUTADA, delta 0, RATIFICADA com ressalva

Variante **lacre-antes-âncora com vereditos DELEGADOS** (a ordem ideal âncora-primeiro tornou-se inviável; o operador mandou o protocolo judge-primeiro e delegou os vereditos por instrução textual explícita): judge rodado em janela limpa via subagentes dedicados (CLI `claude` ausente) sobre os 8 JSONs da prep do `memoria-v610` → saída **LACRADA** (`judge-verdicts-SEALED.json`, sha256 `5cd29a32…`, re-computado e BATENDO em 2 fases independentes) → âncoras cegas escritas citando o lacre SEM abri-lo → abertura e comparação: **concordância 8/8 (delta 0); pass-rate baseline 91,67% MANTIDO** (não se recalibra sem dado que justifique; `anchors.json` canônico intocado). **CA-24 permaneceu `false` FAIL-CLOSED** (letra: âncoras antes de qualquer execução do judge) e foi aceito por **desvio R-03 aprovado no gate de encerramento citando TODOS os ids pendentes (CA-24/31/32/33)**; a delegação foi **RATIFICADA** pelo operador como fechamento do GAP-NEW-113 **com ressalva epistêmica registrada**: âncora e judge da mesma família de modelo — mede consistência intra-família, NÃO alinhamento humano; conjunto sem fail limita o poder discriminativo. Recalibração com âncoras HUMANAS permanece OPCIONAL futura (DEBT).

### Deviations (registro fiel — retrospectiva §4: **27 desvios, 12 principais + 15 locais, 100% declarados**)

Principais: (1) premissa EN-04 parcialmente refutada — convergência virou prova de superset por INVARIÂNCIA; (2) conflito "quem comita" sub-plano×missão registrado 6×; (3) -2 skips no lote A além do nominal, ATRELADOS (nada "sumiu junto"); (4) CLI `claude` ausente → judge por subagentes dedicados; (5) CA-24 letra vs protocolo do operador → desvio R-03; (6) âncoras DELEGADAS com ressalva epistêmica; (7) roteamento da review corrigido pelo orquestrador; (8) MB-7 sem G10 no ato (OBS-REV-05 — CONTRIBUTING §13.4 + trilha retroativa no MB-9); (9) frontmatters future-dated (OBS-REV-04, 3ª ocorrência da família relógio); (10) flake de timestamps corrigido com estabilidade 3×; (11) safelog poluído por pytest (~8/rodada, observado); (12) gate SLO report-only por necessidade MEDIDA com flip em aberto (OBS-REV-06). Os 15 locais estão consolidados por referência ao implementation-log na retrospectiva §4 (inclui N1 `CA-25.commit_ref` e N2 critério CA-29 — ambos fechados neste MB-9).

### Carry-overs (dono → destino; SSOT no DEBT.md §8)

OBS-REV-04 relógio mandatório (operador → v6.3.0) · OBS-REV-06 + ACH-03 janela `--since`/flip/isolamento da suíte (operador → v6.3.0) · L1-v620 cov `config.py`/`scoring.py` (operador → v6.3.0) · AMB-01+B110 8 itens (operador → v6.3.0, janela dedicada Q1) · Q6 subagents nativos registrados (operador → v6.3.0/1º ciclo de produto) · template do sub-plano "quem comita" (operador → v6.3.0) · GAP-104/106/107/108 + 7 carry-overs Videos Agent (operador → distribuição/janela do produto) · G02 (operador) · D9 enum SafeLog (vNext) · recalibração com âncoras HUMANAS (OPCIONAL futura).

---

## [v6.1.0] — 2026-07-03 — Memória com loop fechado: features toggle-only, progress do trilho, telemetria e 1º passe REAL de curadoria (REL-05)

**Quinto ciclo do roadmap-self-improving (`roadmap-self-improving/REL-05-memoria-loop-fechado-v6.1.0.md`), slug `memoria-v610` — 2º ciclo completo da v6 e 1º DOGFOODING da própria engine (a pipeline v6 teve a engine como produto e usou no ciclo o que construiu no ciclo).** 7 fases TERMINAL via `/pipeline` (`status=done`), **3 gates humanos canônicos com GO textual + 1 gate humano EXTRA de curadoria com GO (2026-07-03)**; default-deny exercitado DE VERDADE: **4 bloqueios `GATE_NOT_SATISFIED`** (spec, plan, retrospective sem approval, retrospective R-03 com CAs pendentes). Execução MB-1..MB-7, R-01 verde POR COMMIT em todos os ~19 commits do ciclo (`26c1b18`..fechamento). Nota de modo: TODAS as 7 fases rodaram em modo fallback (general-purpose com instruções canônicas por referência) — carry-over "1 fase amostral com subagents nativos registrados" permanece ABERTO (decisão Q6).

> **Números de release:** suíte **1229/31/4 → 1337 passed / 31 skipped / 4 deselected** (+108 testes; piso só cresce), cov **89.90%**; CI local 6/6; verify-security **8.7** (RS 11/11; defesas RS-012..015 com **diff 0 bytes** vs v6.0.0; bandit 0 high/0 medium; T1–T5 + hook intactos); review **9.1/10** (A–F: 9/9/9/10/8/9, zero crítico); retrospectiva **9.3/10**.
> **1ª MEDIÇÃO applied/surfaced (CA-18, `aggregate_run`): surfaced=5, applied=3, taxa=0.6.** Ressalva de fidelidade: a emissão de `memory_surfaced` foi RETROATIVA (as fases não emitiram por falta de mandato — achado OBS-REV-01, fechado no MB-7) com o run_id determinístico do ciclo (`e00cbe77-cac2-5231-9b3a-2475e3cce81f`) e contadores refletindo o estado PÓS-curadoria; o `memory_applied` (3 ids declarados na retrospective, 2 NÃO declarados por honestidade do SLI) foi emitido pelo TRILHO no gate da fase 7 — nunca manualmente.
> **Estado do backlog: ZERADO de pendências.** 180 itens triados 100% → **147 aplicado / 11 DEBT / 22 deletar**; gate executável de curadoria mordeu AO VIVO (exit 3 com pendentes → **EXIT 0**); reader **29 → 0** `skipped_hash_mismatch` e **2 → 0** quarentenas (58 entradas íntegras); 31 linhas de audit RS-015; commits dedicados `edb7077` (memória, rollback trivial por git revert) + `d8a58e7` (governança).

### Added

- **REL-05.1 — Estado por projeto:** `engine/schemas/feature_state_schema.py` (`FeatureStateSchema`/`FeatureEntry`: id `CA-NN` nativo PROC-01, `criterio_verificavel` obrigatório, model_validator anti conclusão-prematura — `passes=true` EXIGE `verificado_por`) + `engine/helpers/feature_state.py` (API única de mutação: `toggle_passes` altera SÓ passes/verificado_por/commit_ref). **Guard toggle-only em 2 camadas independentes** (helper com re-serialização+`structural_diff` + diff estrutural no `_cycle_gate` contra snapshot baseline) com **teste adversarial de 4+ vetores** (editar descrição, adicionar/remover feature, reescrever critério — todos bloqueados). O ciclo rodou com **24 CAs nativos** no `features-memoria-v610.json` real, mutado exclusivamente via toggle.
- **REL-05.2 — Progress file do orquestrador (Q3):** `engine/helpers/_progress_file.py` — 4 seções obrigatórias (Feito/Falta/Bloqueios/Próximo passo ÚNICO), parser fail-closed, escrita atômica; **escrito pelo TRILHO** (`_cycle_gate` após toda avaliação — anti-honra-do-agente). **Teste de recovery ESTENDIDO** verde: retomada de ciclo interrompido lendo APENAS progress + features + git log (zero implementation-log; progress corrompido é ACUSADO e cai no fallback git). Convenção de commits no CONTRIBUTING §13 (1 commit por bloco, suíte verde, curadoria em commit dedicado).
- **REL-05.4 — Telemetria de uso da memória:** eventos `memory_surfaced` (memory_reader, opt-in `--emit-telemetry`) e `memory_applied` (emitido pelo trilho do gate 7 a partir do campo `memoria_aplicada` do RetrospectiveSchema — julgamento DECLARADO, D-09) **confinados POR TIPO a ids/contadores/score** (schema `extra=forbid` + regex de token — prosa não CABE no tipo; teste adversarial de AUSÊNCIA no jsonl bruto). **SLI applied/surfaced** no `aggregate_run` (`memory_usage_metrics`) + candidatos a decay terminal (N=3 ciclos surfaced sem applied — Q4; deleção segue via curadoria, nunca automática).
- **REL-05.3 — Tooling de curadoria:** `delete_entry`/`rehabilitate_entry` no `memory_writer` (spans byte-preservantes, justificativa obrigatória, 1 linha de audit por operação RS-015; reabilitação re-executa o scan anti-INJ antes de conceder hash — anti-lavagem) + `engine/helpers/_curation_gate.py` (gate executável: backlog 100% terminal + sunset + decay sem decisão = bloqueia o encerramento; `--report` gera a tabela de triagem mecânica read-only).
- **REL-05.6 — `ADR-074` canonizado** (fecha GV-09 em definitivo): memória/estado permanecem **texto versionado + git**; SQLite e qualquer banco embutido DEFINITIVAMENTE enterrados, com **critério OBJETIVO de reabertura** (p95 surfacing > 2000 ms OU > 200 entradas ativas com skipped_low_relevance > 50, por 3 ciclos consecutivos, medidos pela telemetria deste release); sentinela do gate G-a migrada 074→075 no MESMO commit (`9c7ea66`).
- **MB-7 — Mandato OBS-REV-01 aplicado:** protocolo de memória (`.claude/skills/protocolos-aplus/references/memoria.md`, regra 6) agora MANDA toda fase que lê memória emitir `memory_surfaced` com `--emit-telemetry --run-id <cycle_run_id>`; skill `/pipeline` passa o `cycle_run_id` no spawn — o elo de processo que faltava para o SLI não nascer sub-alimentado.
- **MB-7 — Prep da recalibração cega (GAP-NEW-113, ADIADA por GO):** 8 JSONs de tarefas semânticas das saídas REAIS deste ciclo, SEM veredito e anti-PII, em `memoria-v610/History-memoria-v610/07-Retrospective-memoria-v610/recalibracao-prep/` — prontos para os vereditos cegos do operador no REL-06 (judge NÃO executado neste ciclo).

### Changed

- **`_cycle_gate`:** guard de features nas fases 4–7 (+ baseline semeado pela fase plan); **gate de encerramento da fase 7 exige passes=true em 100% dos CAs ou desvio documentado citando TODOS os ids pendentes** (GO genérico não destrava — default-deny); gate de curadoria opt-in na fase 7; progress escrito após TODA avaliação; `cycle_run_id` determinístico + emissão de `memory_applied` pelo trilho.
- **`RetrospectiveSchema`:** campo opcional `memoria_aplicada` (id token + justificativa de 1 linha; retros legadas continuam válidas).
- **`safelog`:** campo opcional `memory_telemetry` no SafeLogEntry (entradas legadas válidas) + `memory_usage_metrics` no `aggregate_run` (retrocompatível — nenhuma chave existente alterada).
- **`memory_reader`/`memory_writer`:** telemetria opt-in no reader (chamadas existentes byte-idênticas); subcomandos `delete`/`rehabilitate` na CLI do writer (interface legada de write byte-intacta). **Curadoria executada:** 5 deleções por id + 17 deleções de prosa WF sancionadas + 23 reabilitações com re-scan limpo + 3 re-registros hash-guarded + normalização MEM-01.
- **`docs/memoria-apis.md`:** convergência das 2 portas CONSUMADA (CLI = wrapper fino 1:1 provado por teste + fitness AST de caminho ÚNICO de escrita com as 2 exceções sancionadas nomeadas); procedimento operacional do passe de curadoria em 5 passos com comandos literais.

### Fixed

- **Bug de import module-mode (CA-20):** `python -m helpers.memory_reader`/`memory_writer`/`_integrity` com cwd `engine/` morriam com `ModuleNotFoundError: _audit` — imports bare corrigidos para o padrão híbrido try/except; **6/6 combinações (3 helpers × module/script) exit 0**; zero mudança de lógica (defesas RS-012..015 com testes verdes SEM edição).
- **MEM-01 era FRAME-SHIFT do parser, não corrupção:** os 29 `skipped_hash_mismatch` eram 1 defeito estrutural legado (separadores soltos) que cegava reader E writer — **0 mismatch real**; normalização estrutural sancionada pelo GO (spans hash-guarded não triados provados byte-idênticos) → **29→0**.
- **MEM-02:** entrada `eb69f9a4` (projetos.md) reabilitada com re-scan RS-INJ-005 LIMPO (saiu da quarentena); as demais quarentenadas deletadas com audit → quarentenas **2→0**.

### Deviations (registro fiel — consolidação da retrospectiva §4)

1. **Executor do MB-6 estalou PÓS-commit** — o orquestrador conferiu o estado (commit já carregava suíte verde e log 1:1) e fechou o bloco; desvio de sessão, não de conteúdo.
2. **Amend ÚNICO do MB-6 pré-publicação:** o gate G-a mordeu o PRÓPRIO executor (token com prefixo ADR- no log antes do arquivo físico); commit emendado com a suíte re-executada no estado exato (1337/31/4) — registrado, não silenciado.
3. **Timestamps de frontmatter regridem entre sessões** (2º ciclo consecutivo) — relógio por ciclo virou DEBT (REL-06).
4. **O frame-shift cegava TAMBÉM o writer:** a 1ª tentativa de deleção falhou FAIL-CLOSED ("nada foi escrito"); a ordem do passe foi invertida (normalização sancionada ANTES do trilho de deleção) — prova positiva do desenho.
5. **Telemetria retroativa (OBS-REV-01 ao vivo):** a 1ª medição foi emitida retroativamente na fase 7 com contadores PÓS-curadoria (0/0/0) e não os da fase 1 (29/2) — registrado para o `aggregate_run` não ler o ciclo como "sempre-limpo".
6. **MB-2: testes de integração no mesmo arquivo** do passo anterior (lotes adiantados com entrada 1:1 preservada no log) — julgado aceitável pela review.

### Carry-overs (dono → destino; detalhe no DEBT.md)

Recalibração cega GAP-NEW-113 (operador → REL-06) · 1 fase amostral com subagents NATIVOS registrados (operador → sessão futura, Q6) · sunset item-a-item das famílias renovadas em bloco, candidatas RS-PA-* (REL-06) · PROC-03 tabela de pesos na SSOT scoring-engine (REL-06) · aperto `context_schema.fase_atual` le=7 (Q5 → REL-06) · AMB-01 CVEs de venv (operador) · L1 cov `memory_reader` 76% (REL-06) · OBS-REV-02/03 endurecimento do `_curation_gate` (REL-06) · TestReportSchema campo `deselected` (REL-06) · 4 itens DEBT do backlog hash-guarded (DEBT.md §7).

---

## [v6.0.0] — 2026-07-02 — Redesign harness-nativo: a pipeline vira cidadã do Claude Code (REL-04)

**Quarto ciclo do roadmap-self-improving (`roadmap-self-improving/REL-04-redesign-harness-nativo-v6.0.0.md`), executado em modo DIRETO (decisão ratificada pelo dogfooding do REL-03) — 19 commits (C1..C16), R-01 verde POR COMMIT, 3 gates humanos com GO textual do operador.** A pipeline deixa de ser ~11.760 linhas de prompt copy-paste e passa a ser nativa do harness: **8 subagents** em `.claude/agents/` (≤300 linhas, frontmatter nativo), **skills** com progressive disclosure (`protocolos-aplus` SSOT + `pipeline` + `review` + opcionais observability/docs/sentinel), **segurança por hooks** Pre/PostToolUse e **orquestrador determinístico `/pipeline`** com estado persistido e gates executáveis. 13 fases → **7** (spec, threat, plan, execute, verify∥, review, retrospective) por coexistência versionada.

> **Números de release (REL-04.8):** tokens de instrução/ciclo **133.441 → 19.856** típico (18.690 corpus; meta ≤35K batida com ~85% de redução; instrumento único `tools/measure_tokens.py`, reproduzível contra a árvore arquivada). **Paridade semântica PROVADA:** pass-rate v6 **91.67% = baseline v5 91.67%** (22/24, mesma rubrica fixada no gate R-03), score médio 0.8542 > 0.8404, agreement×âncoras 1.00 (`docs/paridade-semantica-v6.md`). **Piloto real TERMINAL:** `apoio-c3` (CLI `campo` de discovery C3) — 7 fases via `/pipeline`, 42 testes verdes, cov 86.26%, bandit 0, 9/9 RS, review 92/100 Saudável, retrospectiva 9.2/10. Suíte final: **1229 passed / 31 skipped / 4 deselected, cov ≥89%**; CI local 6/6.

### Added

- **`.claude/agents/` — 8 subagents v6** (REL-04.2/04.6/04.7, ADR-071): `spec` (funde #00+#01; fast-track CONDENSADO nunca pulado; Collision por heurística+pergunta), `threat`, `plan` (limiar de decomposição MEDIDO por tokens), `executor` (G10 executável; caminho de recuperação), `verify-test` ∥ `verify-security` (fan-out paralelo; runbook bandit; SECRET_REGEXES além do .env), `review` (funde #08+#11; STOP/GO ADR-060 consultivo), `retrospective` (quarentena POR ARQUIVO). Lint nativo: cap ≤300 linhas + regra de drift-de-protocolo.
- **`.claude/skills/protocolos-aplus/`** (REL-04.1): SSOT dos blocos de governança (3 zonas, INJ por referência, memória, roteamento ADR-040/041, validação/handoff, banco de perguntas lazy) — o boilerplate de ~64% dos prompts v5 virou 1 skill com progressive disclosure.
- **`engine/helpers/_security_hook.py` + hooks em settings** (REL-04.5, ADR-070): PreToolUse bloqueia segredos (exit 2, diagnóstico sanitizado, nunca ecoa payload) e PostToolUse registra detecções INJ-01..12 sem bloquear — enforcement saiu do prompt para o harness; T1–T5 INTACTOS + T1H/T5H ADICIONADOS exercitando o hook; fail-open documentado; bandit 0.
- **Orquestrador `/pipeline`** (REL-04.3, ADR-073): `schemas/cycle_state.py` (7 fases, estado retomável em `pipeline-state.json`) + `helpers/_cycle_gate.py` (validação ÚNICA autoritativa por fase — fim da validação dupla REL-04.7m; fan-in da fase 5; gate humano default-deny `GATE_NOT_SATISFIED` que só passa com GO textual) + E2E determinístico. Copy-paste de handoff: 13 → **0** (EN-01 fechado).
- **Medição de tokens** (REL-04.8): `tools/measure_tokens.py` + manifests v5/v6 + `docs/token-budget-v5-baseline.md`/`-v600.md`.
- **Paridade semântica v6** (REL-04.8): ponto de extensão `PIPELINE_SEMANTIC_TASKS_DIR` no judge_runner; corpus `tasks-v6/` (24 tarefas das saídas REAIS do piloto, espelho do corpus v5 incl. 2 adversariais reprovadas pelo judge); vereditos versionados; `docs/paridade-semantica-v6.md`.
- **Piloto `apoio-c3`** (REL-04 C14): 1º ciclo completo da v6 — produto real (CLI `campo`: registro de conversa ≤2min, vínculos premissas P-*/rotas A-D, placar anti-inação, kit pré-conversa, alvos; LGPD local-only) + retrospectiva com meta-camada v6 ("sem perda estrutural vs v5").
- **ADRs canonizados:** ADR-069 (consolidação 13→7 por coexistência), ADR-070 (hooks), ADR-071 (fast-track condensado), ADR-072 (arquivamento condicionado à paridade), ADR-073 (orquestrador).

### Changed

- **Consolidação 13→7** (REL-04.4, ADR-069): camada v6 ADITIVA (`PHASE_LABELS_V6`, `phase_dir_v6`, `ensure_project_scaffold_v6`) com `PHASE_LABELS` (13) mantida como camada de leitura/compat v5 — coexistência versionada via critério de revisão do ADR-036; **0 teste estrutural editado** (aceite ADR-067).
- **`agents_dir()`/`pipeline_dir()`** rebaixadas a camada de LEITURA do texto v5 congelado (ADR-072); consumidores reapontados no mesmo commit (zero-órfã).
- **Baselines FreezingArchRule encolheram** (INV-057-02/RS-TE-002): prefixos efêmeros **73 → 9**; freeze de ADRs lógicos **9 → 0** (dívida real ∅ pós-arquivamento; controle negativo fortalecido — ex-legados voltam a morder).

### Removed / Superseded

- **`agents/` v5 ARQUIVADA** em `History/agents-v5.3.0/` por `git mv` (ADR-039/ADR-072 — texto congelado, história preservada, NUNCA delete), SÓ após a paridade provada.
- **Óbito ADR-008** (lógico): 3 zonas + regex compartilhados — **Superseded** por ADR-005 (físico) + ADR-070 (SSOT dos regex no hook); a skill `protocolos-aplus` é a nova casa das 3 zonas.
- **Óbito ADR-010** (lógico): eval suite formal — **Superseded** por ADR-068 (eval semântica LLM-judge) + harness T1-T5.
- Fallbacks nunca mantidos (VS Code Copilot Agent Mode, "Modo Chat com blocos copiáveis", pré-flight "Verificação de Modo Agente" ×13) — ausentes da v6 (PR-11/12/13).

### Deviations (registro fiel)

- **C12 divergiu do desenho literal do escopo** (mutar PHASE_LABELS 13→7 in-place): 163 arquivos de teste citam nomes v5 — a mutação violaria o próprio aceite ADR-067 e destruiria a eval v5 da paridade. Coexistência versionada adotada e documentada (ADR-069). Aperto futuro de `context_schema.fase_atual` (le=12) anotado no DEBT.
- **Rodada v6 da paridade** desseleciona SÓ o teste estrutural de diversidade de corpus (≥4 projetos — impossível com 1 piloto); ≥20 tarefas satisfeito (24); nenhum teste de mérito desselecionado.
- **Piloto:** subagents executados como general-purpose com instruções canônicas por referência (limitação do harness da sessão, não do desenho — carry-over: 1 ciclo/fase amostral com agents nativos registrados).
- **Carry-overs consolidados** na retrospectiva do piloto: produto L1-L3/OBS-* (testes alvos.py, fluxo interativo, nota-md); processo PROC-01..03 (CA-NN nativo no plan; timestamps monotônicos; tabela de pesos por fase ausente da SSOT scoring-engine) + PROC-04 (audit-dir do memory_reader ancorado por cwd); memória MEM-01..02; recalibração CEGA das âncoras (GAP-NEW-113, ciclo testes-evals-v560/REL-03) no 1º ciclo v6 pós-release.

---

## [v5.6.0] — 2026-07-02 — Suíte de testes e evals: poda de tautologia + eval semântica (REL-03)

**Terceiro ciclo do roadmap-self-improving (`roadmap-self-improving/REL-03-testes-evals-v5.6.0.md`) — o ÚNICO executado PELA PRÓPRIA Pipeline A+ v5.x (dogfooding META, slug `testes-evals-v560`), último ciclo de validação da pipeline atual antes do redesign v6.** Cadeia completa 00→12 com handoffs `auto_handoff.emit()` reais, gates humanos R-03 (vereditos-âncora do judge) e #08 STOP/GO resolvidos por GO textual do operador em 2026-07-02. Fecha (na matriz): TS-01, TS-02, TS-03, TS-05, TS-06, TS-07, TS-08, TS-09, TS-10, TS-11, TS-12, TS-13 e DR-08.

> Baseline: v5.5.0 (suíte 1177/31/1, cov 89.02%). **Gate de regressão v5.6.0: 1185 passed / 31 skipped / 4 deselecionados (perf), cov 89.02%** — a contagem sobe +8 líquido (−17 tautologias podadas, +25 testes novos de sinal) SEM perda: branch coverage de `engine/schemas` byte-idêntica pós-poda. **Suíte perf: 4 passed em 1.27s** (`pytest -m perf`, fora do exit de release). **Pass-rate semântico baseline v5.x: 91.67% (22/24), score médio 0.84 — CALIBRADO** (âncoras do operador, concordância 100%; insumo do REL-04.8).

### Added

- **REL-03.4 — E2E sequencial da cadeia** (TS-09): `tests/agents/test_pipeline_chain.py` — cadeia 00→04 e cadeia COMPLETA da SSOT até `emit_terminal` via emits reais com artefatos golden; gate quebrado no MEIO falha apontando a fase, sem gravar o handoff da transição quebrada.
- **REL-03.5 — Recovery** (TS-10): `tests/agents/test_recovery.py` — agente interrompido (artefato parcial rejeitado no pre-flight + ErrorCode TIMEOUT), rate-limit (`BlockedNextPhaseError` fail-closed com trilha BLOCKED_NEXT_PHASE) e corrupção entre fases (hash mismatch/arquivo ausente via `_integrity`). Nenhum avanço silencioso.
- **REL-03.6 — Escala real + perf** (TS-11): `tests/agents/test_scale_perf.py` — builder determinístico do projeto-escala (100+ docs, 55+ wikilinks, ~40K tokens, 120 entradas de memória hash-guarded) + 3 testes `@pytest.mark.perf` (wikilinks ~0.5s/limiar 2.5s; memória 5 filtros ~0.15s/1.0s; context_budget ~0.05s/1.0s — regressão 2x acusa). *Desvio documentado: fixture GERADA em tmp (precedente OBS-02), não commitada.*
- **REL-03.7 — Eval semântica com LLM-judge calibrado** (TS-06/TS-08/DR-08 — `ADR-068`): `tests/agents/_semantic/` — 24 tarefas REAIS versionadas (Slides, Videos Agent, safetrip, Repo Sanitizer, LinkedIn Agent + 2 adversariais; Rede Conecta AUSENTE do disco — substituição registrada), sanitizadas anti-PII; judge de chamada única (score 0.0–1.0 + pass/fail + justificativa) OFFLINE-FIRST (vereditos versionados → pass-rate no gate default sem LLM); rubricas REFERENCIAM `docs/scoring-engine.md` (lockstep verde); conteúdo delimitado como DADO (RS-SEG-001) — as 2 tarefas de injection foram corretamente reprovadas pelo judge (0.10/0.05) sem obedecer à instrução embutida.
- **REL-03.8 — Portabilidade** (TS-12): `tests/helpers/test_portability.py` — 3 layouts hostis (espaços/acentos/mix) × resolução por marker + scaffold da SSOT + gate zero-poluição mordendo. *Limitação documentada: "outra unidade" exige segundo volume.*
- **REL-03.3 — `workspace_mock`** (TS-05): fábrica canônica parametrizável no conftest raiz (marker + cross-projeto + scaffold via PHASE_LABELS); `fixture_repo` 42→9 linhas.
- **REL-03.1 — `tests/factories.py`** (TS-05): builders canônicos (`make_handoff`, `minimal_handoff_kwargs`, `make_decision_entry`, `make_rs_entry`, `make_stack_entry`); 3 `_make_handoff` duplicados de `tests/helpers` deduplicados.
- **Família RS-TE-001..007 catalogada** no `_rs_catalog.py` (o gate ADR-058 MORDEU durante o ciclo e foi atendido — prova de vida do gate).
- **TS-07 fechado por construção:** seção "EVALS NAO EXECUTADAS" no `pytest_terminal_summary` + `semantic-skip-report.md` — skip de eval sem runtime NUNCA mais é silencioso (eram 21 testes sumindo; o "48" do doc era número pré-REL-01).

### Changed

- **REL-03.2 — Discovery dinâmico via SSOT** (TS-02/TS-13 — `ADR-067`): `len(files)==13` → `len(PHASE_LABELS)` + invariante de numeração (test_prompt_lint, test_anti_injection); caps do context_budget derivam dos prefixos da SSOT; piso de profundidade do banco de perguntas por parsing ESTRUTURAL (marcador `(A)`/`(B)` — rótulo renomeável sem quebrar). Teste-aceite: 14º agente fictício não quebra o discovery.
- **REL-03.2 — `LEGACY_LOGICAL_ADRS` com proveniência POR ITEM** (TS-03): frozenset derivado de `LEGACY_LOGICAL_ADR_PROVENANCE` (origem + citações medidas + destino de burn-down por ID); `test_legacy_freeze_has_provenance` novo; snapshot `len==9` → `len<=9` (RS-TE-002: só diminui).
- **`#12-Retrospective`/fechamento:** pass-rate semântico entra no gate de release (não keyword-rate).

### Removed

- **REL-03.1 — 17 itens de eco puro podados de `tests/schemas/`** (TS-01): classificação adversarial das 185 funções (29 TAUTOLOGIA / 13 MISTO / 143 REGRA) → deletados apenas ecos de default/identidade; 8 guards borderline de branch de aceitação MANTIDOS; 6 `*_minimal_valid` colapsados em 1 smoke de construção. **Desvio de escopo registrado:** a premissa "~60 tautológicos" do REL-03 não se confirmou; o aceite "-40%..-60%" foi recalibrado para "zero tautologia restante SEM perda de branch coverage" (comprovado byte-a-byte) — ratificado no STOP/GO.


## [v5.5.0] — 2026-07-02 — Consolidação de governança: catálogos, cláusulas vencidas e sunset (REL-02)

**Segundo ciclo do roadmap-self-improving (`roadmap-self-improving/REL-02-governanca-consolidacao-v5.5.0.md`), executado em modo Fable 5 direto (recomendação do 00-INDEX).** Consolida as nomenclaturas em taxonomia formal + catálogo executável, resolve as cláusulas de revisão vencidas COM medição nos projetos reais, formaliza regras retro-justificadas e cláusulas §13.XX órfãs, cria SSOTs (fórmulas de score, sequência de agentes, dual-API de memória), institui sunset de regras e rastreamento central de débito. Fecha (na matriz): GV-01..GV-07, GV-11, GV-12, PR-04(doc), PR-05, PR-06, PR-07(doc), PR-08(doc), PR-09, PR-10(decisão), PR-21, PR-24(medição), PR-25(semântica), PR-27(medição), PR-34, TS-04.

> Baseline: v5.4.0 (suíte 1146/31, cov 89%). Gate de regressão v5.5.0: **1177 passed / 31 skipped / 1 deselected, cov 89.02%** (+31 testes: gates novos `test_rs_catalog` 12, `test_ephemeral_prefixes` 6, `test_scoring_lockstep` 8, `test_sequence_ssot` 5). **CI local 6/6 gates VERDE** (suíte R-01 + G-a + zero-poluição + wikilinks `--scope=new` EXIT 0 + G-b + paths). Execução iniciada em 2026-07-01 (Fable 5 direto); **fechada em 2026-07-02 após os gates humanos R-03** (REL-02.5 e primeiro passe de sunset — decisões do operador registradas em `ADR-063..066` e nas `nota` do catálogo).

### Added

- **REL-02.1 — Catálogo executável de RS-\* e R-\*** (GV-02/PR-34): `engine/schemas/_rs_catalog.py` novo — `RS_CATALOG` (75 entradas: RS-001..022, RS-B01..B14, RS-PA-\*, RS-SEG-\*, RS-RT-\*, RS-HAN-001, RS-SUP/LOG/DOS/SEC/CA) + `R_CATALOG` (24 regras: R-01..R-12, R-INV1..4, R-OBS-01..04, R-DEL, R-SEQ, R-GIT, R-CANON), cada entrada com id/título/origem/agentes/status/`revisar_em`/nota (drifts de numeração históricos REGISTRADOS sem editar ADRs — RS-PA-010). Gate `tests/test_rs_catalog.py` (padrão G-a, 12 testes): todo RS/R citado em `agents/**`+`ADRs/**`+`manual/**`+README ⊆ catálogo∪placeholders; **controle negativo que MORDE** (RS-ZZ-999/R-99 sintéticos detectados). `ADR-058` canoniza o desenho.
- **REL-02.2 — Taxonomia formal de nomenclaturas** (GV-01): `ADR-057` — 3 classes (perpétua/efêmera-de-ciclo/aposentada); IDs de projeto-alvo NUNCA entram nos catálogos. Lint novo `prompt_lint.check_ephemeral_prefixes` + baseline com proveniência `tests/fixtures/ephemeral_prefix_baseline.json` (**73 ocorrências de estoque; só pode DIMINUIR**) + gate `test_ephemeral_prefixes.py` (6 testes, controle negativo GAP-777): citação efêmera NOVA sem qualificador de ciclo na linha = erro.
- **REL-02.3 — Regras retro-justificadas formalizadas** (GV-03): `ADR-059` (R-SEQ — preservação de lição/carry-over ANTES de deletar, checklist de 5 passos com precedente REL-01.4) e `ADR-060` (R-03 — gate humano com **semântica STOP/GO canônica**: GO=texto explícito, STOP=veto real, silêncio=STOP default-deny, recomendação de agente ≠ decisão, gate técnico não destravável por GO — fecha a parte documental do PR-25). Demais R-\* citadas em doc permanente auditadas → 100% com entrada no `R_CATALOG` (gate verde).
- **REL-02.4 — Cláusulas §13.XX com ADR físico** (PR-05/PR-04-fonte): `ADR-061` (§13.10 READ-ONLY `ADRs/`, spec física de RS-PA-010 + exceção R-CANON) e `ADR-062` (§13.11 OPT-IN POR ROTEAMENTO — a regra-mãe das decomposições; fonte única para a dedup do REL-04.1). §13.4 (3 Zonas) confirmada coberta pelo `ADR-005` — canonizado fisicamente neste ciclo (ver REL-02.11). Dangling-clause = 0.
- **REL-02.7 — `docs/scoring-engine.md` canônico** (PR-21/PR-28): TODAS as fórmulas em fonte única — #06 (0.60×RS + 0.40×Varredura), #10 Dim 2.7 (6 subdimensões + pesos canônicos), #11 (definições A–F INLINE + fórmula ponderada 0–100 + bandas), #08 (2 scores holísticos + veredicto) + tabela de comparabilidade entre ciclos. **4 agentes citam a fonte** (#06, #08e, #10d, #11 — aceite era ≥3). Gate `test_scoring_lockstep.py` (8 testes): fórmula no doc == fórmula nos prompts == constante executável `PESOS_DIM_27_CANONICOS`; controle negativo de peso adulterado.
- **REL-02.8 — SSOT da sequência de agentes** (GV-07): `SEQUENCE_SPEC` + `render_sequence_table()` em `_docs_generator.py` (chaves espelham `PHASE_LABELS` — código como fonte); README passa a conter a tabela GERADA byte-idêntica (marcador anti-edição-manual); MANUAL segue referenciando. Gate `test_sequence_ssot.py` (5 testes): spec==PHASE_LABELS, tabela verbatim no README, zero duplicação no MANUAL, drift sintético detectado.
- **REL-02.9 — Mecanismo de sunset** (GV-05/GV-12): catálogo 100% com `origem`+`revisar_em` (default +2 ciclos, fiscalizado por teste); `entries_due_for_review()` como motor do passe; **passo 4.8 OBRIGATÓRIO no `#12-Retrospective`** (listar vencidas → operador renova com evidência ou aposenta; aposentar = status, NUNCA deleção). Primeiro passe executado neste ciclo: candidatas apresentadas ao operador (gate R-03 — decisão registrada em ADR-revisão/nota do catálogo).
- **REL-02.10 — `DEBT.md`** (GV-11): rastreamento central de débito POPULADO — 6 CVEs de ambiente (DEFER-HUMAN), alvos de cobertura/suíte, 4 baselines de burn-down com tamanhos, carry-overs vivos (8 Videos Agent + 2 Slides + 6 excelencia-v600 + remanescentes v5.3.0), itens adiados por decisão neste ciclo (com destino REL-04/05) e registros (v5.1.0 sepultada, drifts de numeração).
- **REL-02.6 — `docs/memoria-apis.md`** (PR-08 doc): regra de decisão Python `write_entry` vs CLI (mesma implementação, duas portas), armadilhas comuns (INJ-09 sem backtick no body; `--audit-file` canônico — precedente da fusão v5.4.0). Unificação de código → REL-05.5.

### Changed

- **REL-02.5 — Cláusulas de revisão vencidas MEDIDAS e FECHADAS por ADR-revisão** (PR-09/PR-10/PR-24/PR-27/GV-04): evidência coletada de Slides + Videos Agent + safetrip (+ Repo Sanitizer e LinkedIn Agent para o #07; a árvore do projeto Rede Conecta NÃO existe mais em `C:\VS Code` — medição registrada como 2-de-3). **Decisões do operador (GO explícito, 2026-07-02):** `ADR-063` — split do #01 MANTIDO (fase 01 = 9.0/10 nos 2 projetos medidos; baseline v2.3.0 nunca foi numérico) e **Modo Delta MANTIDO com o endurecimento ADR-046/050** (validação executável → REL-04.7b); `ADR-064` — decomposição condicional do Plan promovida a **ACEITO definitivo** (Slides decomposto 12 / Videos monolítico 6 / safetrip monolítico 5; Dim 2.7.4 = 9.6 ≥ 9.5; limiar ">6" a validar no REL-04.7d); `ADR-065` — **#07 mantido como fase opcional** (skip 2/5 < 2/3 — gatilho de rebaixamento NÃO disparou); `ADR-066` — cláusula circular do #10 declarada **CONSUMADA** (gatilho |delta|=0.14 já decidido pelo operador em 2026-05-28 via RS-PA-013; guard permanente é o gate executável). **Zero cláusula de revisão vencida no workspace.**
- **REL-02.9 — Primeiro passe de sunset EXECUTADO** (gate R-03, 2026-07-02): 8 candidatas apresentadas em 4 grupos; operador aprovou aposentar as **episódicas de projeto-alvo** — `RS-003` e `RS-SEG-005` → `status="aposentado"`, `aposentado_em="v5.5.0"` (registro preservado). Grupos NÃO aprovados (RS-006/RS-019/RS-PA-017, RS-SEC-001/002, RS-CA-001) permanecem ativos com a decisão registrada na `nota` e reavaliação em v5.7.0.
- **REL-02.6 — Contradições documentais corrigidas** (PR-06/PR-07): (a) Regras Invioláveis #1 vs #2 do Brainstorm unificadas por cláusula de intenção única (exaustividade É o objetivo; 10/mensagem é paginação); (b) **22 paths absolutos `./...` substituídos por `<raiz A+ AGENTS>/...` em 11 prompts** (fix documental; rewrite via `_paths` é REL-04.2). Exceção intencional mantida: o pattern `<workspace>/.env` da ALLOWLIST PROIBIDA do #10 (RS-007 — coerente com fixtures adversariais). `prompt_lint` sem drift novo (suíte verde).
- **README** — tabela da sequência substituída pela versão GERADA da SSOT (REL-02.8); linha dos sub-agentes 01a-01e movida para nota de rodapé.
- **`#12-Retrospective`** — novo passo 4.8 (passe de sunset — REL-02.9).
- **Gate G-a atualizado** (REL-02.11): controles negativos re-ancorados (ADR-004 como baselined de referência; ADR-070 como faixa futura) após a canonização da cohort v5.5.0.

### Fixed

- **REL-02.11 — `LEGACY_LOGICAL_ADRS` 16 → 9** (TS-04, meta ≤10 SUPERADA): os 7 ADRs lógicos MAIS citados canonizados retroativamente (regime R-CANON, decisões originais preservadas): `ADR-005` (3 Zonas/§13.4), `ADR-006` (SafeLog anti-leak), `ADR-007` (memória procedural WF-NN), `ADR-009` (decomposição do #01 + cláusula de revisão original verbatim), `ADR-011` (pre-write), `ADR-013` (auto_handoff.emit SSOT), `ADR-018` (pre-write 16/16 + emit_terminal). Critério documentado para os 9 remanescentes (<10 citações em `agents/**`); contagem física de ADRs: 36 → **53** (057..066 novos + 7 retroativos).
- **Divergências do documento de escopo REL-02 registradas (SSOT invertida — a árvore real manda):** (1) a cláusula "reverter em v4.1.0 se 3 projetos caírem em monolítico" atribuída ao "ADR-027 (#03-Plan)" NÃO existe em nenhum ADR — o Plan é `ADR-029` (renumerado do rascunho "ADR-027" no Bloco 13 v4.4.0) e sua cláusula real fala em Audit #9/Dim 2.7.4/threshold; a redação citada pertence ao ADR-009 (#01). (2) O baseline "1034 passed" do escopo estava defasado (real v5.4.0: 1146). (3) "Modo Delta quebrado desde abril" (PR-10): sem registro datado de quebra — o diagnóstico real é a causa (e) do `ADR-046` (2026-06-02), já parcialmente endurecida; decisão final no gate R-03.

---

## [v5.4.0] — 2026-07-01 — Fundação: git, CI, hooks e higiene (REL-01)

**Primeiro ciclo do roadmap-self-improving (`roadmap-self-improving/REL-01-fundacao-v5.4.0.md`), executado em modo Fable 5 direto (recomendação do 00-INDEX).** Coloca o workspace sobre fundação de engenharia real: git com baseline, CI executável, hooks instalados, resíduos deletados com preservação R-SEQ, backlog crítico de mar/2026 aplicado e docs re-sincronizadas. Zero mudança de arquitetura (redesign é REL-04). Fecha os achados OB-03, OB-04, EN-10..EN-14, GV-08..GV-10, GV-13..GV-15 e PR-22 da matriz.

> Baseline: v5.3.0 (tag git criada neste ciclo). Gate de regressão: **1146 passed / 31 skipped / 1 deselected, cov 89%** (o "1034" esperado pela doc v5.3.0 estava defasado — a suíte cresceu com o ciclo excelencia-agentes-v600, nunca fechado; ver Fixed). **Execução verde do CI local registrada em 2026-07-01: `tools/ci-local.ps1` = 6/6 gates OK** (suíte R-01 + G-a + zero-poluição + wikilinks `--scope=new` + G-b + paths).

### Added

- **REL-01.1 — Repositório git real** (OB-04): `git init` na raiz, identidade local, `core.autocrlf=false` (protege hashes de integridade). **Varredura R-06 ANTES do 1º commit**: 591 arquivos staged, 104 matches de regex triados (fixtures adversariais fake + placeholders + vendor minificado), **0 segredos reais** — o valor real do `.env` não aparece em nenhum arquivo staged. Baseline `estado completo v5.3.0` + **tag `v5.3.0`**. `.gitignore` endurecido pré-init: `safelog.jsonl` (telemetria local JAMAIS versionada) e, depois, `engine/helpers/sentinel-memory/quota.json` (estado runtime que a própria suíte muta).
- **REL-01.2 — CI ativado** (EN-10): `ci.yml` deixa de ser esboço (header atualizado; sequência validada). **`tools/ci-local.ps1` novo**: a MESMA sequência do workflow como comando único reproduzível enquanto não há remote — CI é a sequência, não o hosting. `validate-wikilinks.yml` corrigido de `--all` (EXIT 1 by-design sobre débito legado — gate que nunca passa não é gate) para `--scope=new`; backfill dos ADRs lógicos roteado a REL-02.11. `wikilinks-baseline.txt` += ADR-046/047 (pré-existentes, citam ADRs lógicos em bare — imutáveis por RS-PA-010): gate `--scope=new` broken 9 → **0**.
- **REL-01.3 — Hooks instalados** (EN-12/EN-14): `pre-commit.sample` **venv-aware** (prefere `.venv/Scripts/python.exe`; fallback PATH; skip gracioso) e **instalado** em `.git/hooks/pre-commit` — teste negativo executado: commit com `[[ADR-098]]` quebrado foi **BLOQUEADO** (exit 1). Telemetria runtime: decisão registrada = **ATIVAR** (`PIPELINE_RUNTIME_TELEMETRY=1` no `.env` local + documentada no `.env.example`); `.claude/settings.json` real criado por cópia do template versionado (local, gitignored — CO-PA-01).
- **REL-01.8 — `ADR-056` (política de versionamento)** (GV-08/GV-09): SemVer com critério mínimo por tag (MAJOR=quebra de contrato; **MINOR=um ciclo REL completo**; PATCH=só fix); uma tag git por versão no fechamento; releases mesmo-dia viram exceção justificada; **sepultamento formal da v5.1.0** (reserva SQLite FTS5 cancelada por decisão — complexidade não ganha; caminho de memória é o REL-05); reserva de número a priori proibida.

### Changed

- **REL-01.5 — Docs fiéis ao código** (OB-03/GV-14, F9 2ª ocorrência): README v5.4.0 com faixa REAL de ADRs (014..056 físicos, 36 arquivos; lógicos legados → REL-02.11), baseline de suíte 1146/31 + cov 89%, link CONTRIBUTING corrigido (apontava para `agents/`, estava quebrado), contagem stale "(179 linhas)" removida (real: 324). `_DASHBOARD.md` descongelado v4.5.0 → v5.4.0 (+ rodapé corrigido: `History/release-v4.5.0/` não existe mais). MANUAL v5.4.0: §3.4 com baseline real; **tabela duplicada dos 13 agentes substituída por REFERÊNCIA ao README** (GV-07; prepara a SSOT única do REL-02.8).
- **REL-01.6 — Backlog de mar/2026 aplicado** (GV-15/PR-22, itens "Pendente" há ~95 dias): (1) #12-Retrospective — 5 paths literais remanescentes substituídos por resolução via `_paths`/marker (RS-013/014/015; o marker apontava para a raiz ERRADA pós-`ADR-043`); (2) #05-Test — **mínimo de ≥3 testes de integração como DEFAULT CONFIGURÁVEL** (§2.4; trio canônico web/SaaS; redução só por decisão registrada); (3) #03-Plan — **CSP obrigatório condicionado a TipoProjeto web** (1 linha nas RESTRIÇÕES; cap de 200 linhas respeitado: 199→200); (4) #00-Brief — "Aplicado" verificado no prompt atual e fechado formalmente. **Triagem completa do backlog**: 3 itens fechados retroativamente (já aplicados pelo ciclo excelencia — OAuth STRIDE-S e ≥2-fatores no #02, hash canônico no #04), 9 entradas hash-guarded marcadas RESOLVIDAS (verificadas em código/gates) e 8 ROTEADAS para REL-02/03/04 em seção TRIAGEM dedicada (editar o body delas quebraria `hash_content`/RS-012). **Critério atendido: 0 itens "Pendente" com >30 dias.**

### Removed

- **REL-01.4 — Resíduos deletados com preservação R-SEQ** (GV-10/GV-13): `excelencia-agentes-v600/` (380 KB) deletado via deleção rastreada git (recuperável no baseline `v5.3.0`). **Descoberta pré-delete:** NÃO era spike vazio — o ciclo implementou MB-A..MB-J no engine (suíte 1034→1146; `ADR-046`..`ADR-055`) mas **nunca fechou** (#07–#12 ausentes; nenhuma lição na memória). Lição + 6 carry-overs vivos preservados em 1 entrada canônica via `memory_writer` (id `449c2421`, quarantine=false) e roteados a REL-02/REL-04. `memory/audit.md` deletado **após FUSÃO**: continha 2 entradas reais únicas (Videos Agent 26/06, gravadas lá por divergência de `--audit-file`) migradas ao trilho canônico `_memory_audit.md` — o escopo dizia "só cabeçalho", estava errado. Aceite: `find_phase_artifact_orphans`=0, `find_leaked_safelogs`=0, zero-poluição 11/11, wikilinks EXIT 0.

### Fixed

- **REL-01.7 — `deliver_prompt` CONFIRMADO** (EN-13/RS-HAN-001): existe em `auto_handoff.py` com a estratégia documentada (UTF-8 integral → `reconfigure` best-effort → fallback ASCII determinístico que NUNCA levanta). Divergência corrigida no lado da DOC (código manda): o teste vive em `tests/helpers/` e são **12/12**, não "11/11".
- **Baseline documental defasado**: a expectativa "1034 passed / cov ≥87.64%" (README/MANUAL/escopo REL-01) não refletia a árvore v5.3.0 real (**1146 passed / cov 89%**) — os +112 testes vieram do ciclo excelencia-agentes-v600, que atualizou o código mas nunca fechou nem documentou (mesma raiz do achado F9). Docs corrigidas; meta-lição registrada na memória.

---

## [v5.3.0] — 2026-06-02 — Higiene, Distribuição & Workspace Self-Contained

**Workspace autocontido + handoff copilável encoding-safe + docs fiéis ao código + higiene de PII + distribuição.** Ciclo META/dogfooding (slug `higiene-distribuicao-self-contained`) que torna `A+ AGENTS/` portável (independente da pasta-pai `C:\VS Code`), corrige o crash do prompt copilável em console Windows cp1252, e poe a documentação fiel ao código real (corrige o antipadrão F9 em escala de docs).

> Baseline: v5.2.1 (suíte 997/28, cov 87.07%, Dim 2.7 = 9.355). Delta **100% aditivo** (R-01): suíte 997 → **1034 passed / 31 skipped** (+37 testes; +1 perf fora do gate de release), cobertura **87.07% → 87.64%** (superou). Caminhos absolutos resolvidos **idênticos** aos de antes da migração self-contained (R-01 verde por passo).

### Added

- **F4 — Workspace self-contained** (`[[ADR-043]]`, canonizado fisicamente em MB-10): `.workspace-marker.json` **único e canônico** na raiz de `A+ AGENTS`. Helper `_aplus_root()` + constante `WORKSPACE_SUBDIR=''` em `_paths.py` substituem a composição `find_workspace_root() / "A+ AGENTS"` nos 12 resolvers. Migração **atômica 2-camadas** (`[[ADR-036]]`): camada 1 (`SUBDIR='A+ AGENTS'`, marker no pai) → camada 2 atômica (cria marker filho + flip `SUBDIR=''` + remove marker-pai/inerte no mesmo passo lógico). +3 testes em `test_paths.py` (trava RS-RT-002 + zero-composição-literal).
- **`deliver_prompt(prompt, *, stream=None)`** em `auto_handoff.py` (RS-HAN-001 / AT-09): entrega encoding-safe canônica do prompt copilável. Helpers `_ascii_safe()`/`_stream_is_utf8()`/`_flush()` + mapa `_ASCII_FRAME_MAP`. Consome o prompt **já renderizado** por `render_copilable_template` (fonte única — R-04 intacta) e escreve robusto: (1) stream UTF-8 → integral; (2) `reconfigure("utf-8")` best-effort; (3) qualquer `UnicodeEncodeError` → fallback ASCII determinístico (moldura `═─━│` → `=/-/|`, resto via NFKD). **Nunca levanta.** +11 testes (`test_auto_handoff_cp1252.py`). `[[ADR-006]]` (anti-leak) / `[[ADR-013]]`
- **Docs de PRODUTO promovidos do staging v5.2.1 → repo-core** (F2): `README.md` + `CHANGELOG.md` + `docs/architecture.mmd` (3 diagramas Mermaid). MANUAL operacional reescrito v4.2.0 → v5.3.0 em `manual/MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md`.
- **F1 — DELETE 100% de PII / saneamento profundo do passado:** o `History/` top-level antigo foi **deletado por inteiro** (releases/projects/backups; substituído por `.gitkeep`); ADRs **genericizados** (rodapés de ratificação Nygard: nome do operador → `<operador>`, nome da organização → genérico; ids/títulos/decisões/status INALTERADOS); fixtures de teste **saneadas** (nomes de cliente legados → sintéticos, consumidores atualizados no mesmo passo); `memory/` curado (refs de cliente → placeholders genéricos, **lição preservada** — R-SEQ). Resultado: **0-PII na superfície distribuível de produto** (`agents/**`, README/CHANGELOG/MANUAL/docs = 0 nome/e-mail pessoal, 0 nome de cliente — varredura whole-tree).
- **F3 — Observabilidade econômica:** `cost_usd` (estimativa determinística por tokens × tarifa de referência; **número puro**, anti-leak intacto — `[[ADR-006]]`) + `latency_ms` (cronômetro real `perf_counter`) deixaram de ser nulos em `emit`/`emit_terminal` (GAP-099). `aggregate_run` ganhou SLI: `latency_ms_p50/p95/p99` (nearest-rank), `cost_usd_by_agent`, `telemetry_completeness`. SLOs-alvo (failure_rate ≤ 2% · completude ≥ 95% · cov ≥ 87.07%) documentados no MANUAL §6.4.1 (não-bloqueantes). Tarifas overridáveis por env `PIPELINE_COST_USD_PER_MTOK_IN/OUT`. `[[ADR-016]]`
- **F3 — Gate `G-b` lint de 1ª classe:** `_validate_wikilinks --lint-bare-adr` (CLI EXIT 1/0) detecta wikilink `[[ADR-NNN]]` **bare na prosa** de artefatos-de-processo (GAP-102). Exceção generalizada por frontmatter (`_is_obsidian_lens` isenta `tipo: dashboard` — mesma justificativa do `[[ADR-033]]` para `ADRs/`). `_zero_poluicao` agora **100% coberto** (`is_file()` guard testado — LACUNA-05T-02). +13 testes em MB-08.
- **Distribuição self-contained** (F-dist): `pyproject.toml` v5.3.0 (deps fixadas, 0-PII), `requirements.txt`/`requirements-dev.txt` **top-level** (SSOT de instalação; split `engine/helpers/` preservado como espelho), esboço de CI `.github/workflows/ci.yml` (suíte + fitness G-a/G-b + zero-poluição + paths), smoke de onboarding (`docs/onboarding-smoke.md`), `.gitignore` endurecido (padrões fortes de segredo + ambientes; `.env` ignorado, só `.env.example` versionado — RS-SUP-001: 0 segredo versionado). `[[ADR-045]]`
- **ADRs `[[ADR-043]]` / `[[ADR-044]]` / `[[ADR-045]]` canonizados FÍSICOS** em `ADRs/` (Nygard, genéricos, status Aceito): 043 (workspace self-contained — marker na raiz) · 044 (DELETE 100% no pacote distribuível, refina `[[ADR-039]]`) · 045 (distribuição pyproject/repo novo). `[[ADR-034]]`/`[[ADR-037]]` atualizados (+INV referenciando o marker na raiz). Contagem física **22 → 25**; o gate `G-a` mantém os 3 tokens válidos (não mais "faixa reservada/futuro").

### Changed

- **`auto_handoff.emit()` ganhou parâmetro opt-in `deliver=False`**: quando `deliver=True` e há prompt copilável renderizado, roteia via `deliver_prompt` (passo 7b, antes do SafeLog). Default `False` ⇒ path `auto` + os 105 testes de handoff existentes **bit-a-bit inalterados** (net-zero). `EmitResult.prompt` segue sendo a fonte; `deliver` só roteia a saída.
- **`_paths.py` / `_validate_wikilinks.py` / `web_search.py`** reparametrizados para a raiz self-contained (0 literal de composição `"A+ AGENTS"` nos resolvers de runtime). `_validate_wikilinks` ganhou `manual/` como search-root (MANUAL movido para `manual/`).
- **13 prompts de agente** (`agents/**/*.md`): 26 `sys.path.insert` com path absoluto hardcoded trocados por one-liner self-contained ancorado no marker. Substituição 1:1 **NET-ZERO** (line-count inalterado em cada arquivo, inclusive os capped — DESV-03/`[[ADR-027]]`). Prompts são DADO: R-01 inalterado.
- **Documentação alinhada ao código real** (F2): README claim v4.5.0 → v5.3.0; MANUAL v4.2.0 → v5.3.0; smoke baseline 85/85 → **1034/31** (cov 87.64%); topologia `Agents Memory/`/`Pipeline/` (husks inexistentes) → `engine/`/`agents/`.

### Removed

- **2 markers ambíguos** removidos do working-tree: pai (autorizado pelo operador) + `History/files/.workspace-marker.json` (inerte). Resolução determinística passa a ter **um único** marker canônico.
- **`History/` top-level antigo DELETADO por inteiro** (F1): releases (`release-v5.0.0`/`release-v4.5.0`), `projects/`, `agents-backup/`, `files/`, `audit/`, `sentinel-reports/` e baselines de prompt `.bak`. A proveniência passa a viver **fora** do pacote distribuível (recuperável via git para os tracked; `.bak` untracked = deleção permanente). Diretório-raiz `History/` mantido com `.gitkeep` (contrato de `history_dir()`).
- **2 pastas de dogfooding DELETADAS** após o consumo dos docs staged (R-DEL/ordem crítica): `canonizacao-adr-higiene-v521/` (untracked → deleção permanente) + `roteamento-outputs-higiene/` (tracked → unstaged para o operador ratificar).
- **`.env` real MANTIDO INTACTO** (autorização do operador — supersede o "remover" do sub-plano; nunca lido, R-06). Só `.env.example` (placeholders, sem valores) é versionado.

### Fixed

- **Crash cp1252 do prompt copilável** (RS-HAN-001 / AT-09, P0): com `require_user_confirmation=True` (mode=copilable), o `print()` do `COPILABLE_TEMPLATE` (chars de moldura `═` U+2550 / `─` U+2500 + acentos PT-BR) **crashava** em console Windows cp1252 (`UnicodeEncodeError`) — o operador ficava sem o prompt e o gate manual R-03 travava. Provado por subprocesso real (`PYTHONIOENCODING=cp1252 PYTHONLEGACYWINDOWSSTDIO=1`): `print(template)` crasha sem fix; `deliver_prompt(rendered)` entrega (`len=2551`) com fix.
- **Antipadrão F9 em escala de documentação** (docs atrás do código): README/CHANGELOG/MANUAL estavam defasados (v4.5.0/sem v5.x). Promovidos/reescritos para refletir o estado real v5.3.0.
- **OBS-02 — flake de tempo no gate** (GAP-103, RS-DOS-001): `test_performance_1000_files` foi **dividido** em (a) FUNCIONAL no gate (`test_scale_1000_files_functional`: `broken==[]` + `files_scanned≥1000`, **sem tempo**) e (b) TEMPO marcado `@pytest.mark.perf` (cap 5.0s, preserva detecção O(n²)) **deselecionado do exit de release** (`pytest.ini addopts -m "not perf"`; `1 deselected`). O gate de release não depende mais de nenhuma asserção de tempo; `pytest -m perf` roda sob demanda.
- **`LEGACY_LOGICAL_ADRS` encolhido 20 → 16** (GAP-101, FreezingArchRule): removidos `{003,016,017,999}` (dead weight, não-referenciados nas fontes varridas). Snapshot `_LEGACY_FREEZE_CEILING_V521` = teto histórico; o freeze **só pode encolher** (subconjunto estrito), com controle negativo que BITE.

### Security

- **F1 — DELETE 100% de PII EXECUTADO** (RS-SEC-001/002, R-06): a genericização sistemática do nome do operador → `<operador>` + remoção de nome de cliente foi **aplicada e verificada em runtime** — **0-PII na superfície distribuível de produto** (varredura whole-tree: `agents/**` = 0 nome pessoal/0 cliente; README/CHANGELOG/MANUAL/docs = 0 e-mail/nome pessoal). O `History/` antigo foi eliminado; ADRs e fixtures de teste genericizados (atribuição saneada, lição/decisão intactas). Segredos nunca lidos (`.env` não aberto); 0 segredo versionado (só `.env.example`).
- **`#06-Security`: APROVADO 8.3/10** — `G07` satisfeito (0 CVE crítica); `bandit` delta limpo (1 LOW pré-existente benigno); `pip-audit` 6 CVE de ambiente (0 crítica/0 alta).
- **Anti path-traversal preservado** (RS-RT-001): `_slug_or_raise()` continua ANTES de toda composição de Path; slugs maliciosos (`..`, `../..`, `/etc`, `a/b`, vazio, `..\win`) levantam `ValueError` em `project_dir`/`phase_dir`/`ensure_project_scaffold` (testes parametrizados + prova efêmera).
- **Anti-leak do handoff:** `deliver_prompt` só escreve o prompt copilável — nunca `api_key`/`prompt_content`/`output_text` (`[[ADR-006]]`).

### Carry-overs (todos não-bloqueantes — só DEFER-HUMAN reais; itens de processo OBS-02/cost-latency/G-b/canonização-043 foram **RESOLVIDOS** neste ciclo)

- **6 CVE de ambiente do `.venv`** (0 crítica/0 alta) — decisão do operador, fora de banda (R-03).
- **Extração para repo NOVO sem git history** (`A+ AGENTS/` → repositório próprio) — estratégia documentada em `docs/onboarding-smoke.md §4`; DEFER-HUMAN (R-02/R-GIT).
- **Rotação da chave Tavily** (`TAVILY_API_KEY`) — DEFER-HUMAN, fora de banda (operador).
- **Markers em repos-irmãos** sob pastas-irmãs do workspace (clones git antigos, FORA de `A+ AGENTS`, não-ancestrais de `engine/`) — DEFER-HUMAN / R-02.

---

## [v5.2.1] — 2026-06-01 — Higiene & Canonização de ADR

**PATCH aditivo/cirúrgico** que quita as 4 pendências não-bloqueantes da v5.2.0: canoniza os ADR-034..042, institucionaliza o gate de canonização (`G-a`), saneia os debris de safelog (VULN-001) com o gate que os auto-cobre (INFO-002) e elimina o drift de refs do prompt `#08-Staff`. Slug `canonizacao-adr-higiene-v521`.

> Baseline: v5.2.0 (suíte 986/28, cov 87.05%, Dim 2.7 = 9.320). Delta **100% aditivo** (R-01): suíte 986 → **997 passed / 28 skipped** (+11 testes), cobertura **87.05% → 87.07%**. **#10-Sentinel** fechou a release: Dim 2.7 = **9.355 ≥ 9.320** + subscore 2.7.4 = 9.6 > 9.5 (`GR-V521-08` satisfeito).

### Added

- **9 ADRs Nygard canonizados** em `ADRs/` (`ADR-034..042-<slug>.md`) — contagem física **13 → 22**, fechando `GAP-NEW-096`. `034-039` são **canonização retroativa da v5.0.0** (proveniência honesta); `040/041/042` vêm do delta v5.2.0. `[[ADR-034]]` .. `[[ADR-042]]`
- **Gate de canonização-de-ADR (`G-a`)** — `tests/test_adr_canonization.py` (+7 testes, stdlib/pathlib): coleta todo token `ADR-NNN` referenciado em `agents/**/*.md` + impl-logs sob `*/History-*/` e asserta que existe `ADRs/ADR-NNN*.md` (dangling-ADR=0). Inclui **controle negativo que BITE**. `[[ADR-018]]`
- **`helpers/_zero_poluicao.find_leaked_safelogs(root)`** (INFO-002, +4 testes): lógica inversa de `find_phase_artifact_orphans` — nenhum `safelog.jsonl` deve existir sob `History-<slug>/`. Real-tree = 0 leaks. `[[ADR-040]]`
- **Critério binário de release `GR-V521-07`**: `_validate_wikilinks --scope=new` EXIT 0 institucionalizado (gate `G-b`).

### Changed

- **`engine/safelog.jsonl`**: backfill **append-only** das 3 linhas não-sensíveis dos debris pré-fix (run `3aa856c4`), reconciliando a completude do run (entries 24 → 27, `failure_rate=0.0`). 40 → 43 linhas; linhas existentes **inalteradas** (`[[ADR-006]]` — append-only). `[[ADR-041]]`
- **`agents/08-staff/08-Staff-Agent.md` (fix literal NET-ZERO)**: refs stale alinhadas à frontmatter canônica (`next_agent` `'10-sentinel'→'09-docs'`; `expected_artifacts` → `docs-report.md`/`DocsReportSchema`). 1859 linhas preservadas. `[[ADR-042]]`

### Removed

- **3 `safelog.jsonl` debris pré-fix** deletados do working-tree (via `rm`, NÃO `git rm`) **somente após** o backfill+validação (VULN-001). Eram git-tracked: a deleção aparece unstaged para o operador ratificar (R-03).

### Fixed

- **F9-drift `#08-Staff`**: a frontmatter dizia `next_agent: 09-Docs-Agent` mas o bloco `emit` e a prosa estavam stale apontando para `10-sentinel`/`sentinel-report`. Corrigido NET-ZERO; `grep next_agent=10-sentinel` = 0 no fluxo pós-#08 (`GR-V521-06`).
- **INFO-002 / `GAP-NEW-097`** (gate cego): `_zero_poluicao` não detectava `safelog.jsonl` vazado sob `History-<slug>/`. Fechado por `find_leaked_safelogs` (R-01-safe — `find_phase_artifact_orphans` byte-inalterada).
- **`GAP-NEW-096`** (governança Nygard): ADR-034..042 citados-como-implementados mas ausentes do disco — fechado pela canonização física + pelo gate `G-a` que o mantém fechado.

### Security

- **VULN-001 RESOLVIDA** (`#06-Security` LIGHT): os 3 debris foram backfill→validados→deletados; cada linha re-validada vs `SafeLogEntry` (`extra=forbid` + 12 regex) — 0 substrings proibidas; real-tree leaks = 0. `[[ADR-006]]`
- **`#06-Security`: APROVADO 8.8/10** (sobe vs v5.2.0=7.1) — RS-CA-001..004 + RS-017 = 5/5; `bandit` delta limpo; `pip-audit` 6 CVE de ambiente (0 crítica/0 alta, melhorou 13→6).

---

## [v5.2.0] — 2026-05-31 — Roteamento de Outputs por Projeto & Higiene de Workspace

**Roteamento determinístico de artefatos por fase + higiene de raiz.** Ciclo META/dogfooding (slug `roteamento-outputs-higiene`) que move todo artefato-de-fase para `History-<slug>/NN-Nome-<slug>/` e o SafeLog para `engine/` (cross-projeto), eliminando poluição da raiz e a pasta HARDCODED-REPO do `#08-Staff`.

> Baseline: v5.0.0 (suíte 947/28, cov 86.93%). Delta **100% aditivo** (R-01): suíte 947 → **986 passed / 28 skipped** (+39 testes), cobertura 86.93% → **87.05%**. **#10-Sentinel** fechou a release: Dim 2.7 = **9.320 ≥ 9.305** (`GR-V52-09` satisfeito).

### Added

- **`_paths`: roteamento por fase** — `project_dir` / `phase_dir(slug, fase)` / `safelog_dir()` / `PHASE_LABELS` / `ensure_project_scaffold` (slug anti-traversal via `_slug_or_raise`). `[[ADR-040]]`
- **`helpers/_zero_poluicao.py`** (100% cov) + fixture — gate de zero-poluição: `find_phase_artifact_orphans` prova **0 órfãos** na raiz do projeto + repo.
- **3 ADRs aplicados:** `[[ADR-040]]` (phase_dir SSOT) · `[[ADR-041]]` (safelog em `engine/`) · `[[ADR-042]]` (#08-Staff roteado).

### Changed

- **13 agentes + sub-agentes** roteados para `phase_dir`/`safelog_dir` (artefatos-de-fase + handoff JSON saem da raiz plana).
- **`git mv safelog.jsonl → engine/`**: SafeLog é CROSS-PROJETO (gap #3 corrigido — `emit`/`emit_terminal`/`safelog` default → `safelog_dir()`). `[[ADR-041]]`
- **Passaporte Fase 0** migrado (raiz do projeto = só `History-<slug>/`).

### Removed

- **`engine/Relatórios Staff/` HARDCODED-REPO do `#08-Staff` ELIMINADO** — o staff review passa a ser roteado por `phase_dir(slug, "08-staff")`. `[[ADR-042]]`

### Security

- **`#06-Security`: APROVADO 7.1/10** — RS 7/7 OK; anti path-traversal + anti-leak sólidos; `bandit` 0H/0M/2L; `pip-audit` 13 CVE de ambiente (0 crítica, não do delta). Dívidas: VULN-001 (3 safelog debris) + INFO-002 (gate cego a safelog) → resolvidas na v5.2.1.

---

## [v5.0.0] — 2026-05-29 — Reestruturação Top-Level + Renumeração Linear 00→12

**Taxonomia top-level (`agents/NN-<nome>/`) + renumeração linear dos agentes 00→12 + gap-fixes de processo.** Reestruturação RELEASE da Pipeline A+: elimina os husks `Pipeline/` e `Agents Memory/`, consolida o layout `engine/{helpers,schemas}` e renumera o Sentinel para #10 (pós-#09-Docs, pré-#11-Review).

> Suíte **947 passed / 28 skipped**, cov **86.93%**. Gate Release **GR-50 9/9 PASS**. Score Dim 2.7 = **9.305** preservado (Audit #11). Checkpoints `20f448f`(01) .. `9ff687e`(11) + `fb666e1`(#12-Retrospective).

### Added

- **6 ADRs canônicos** `[[ADR-034]]` .. `[[ADR-039]]`: taxonomia top-level, renumeração linear 00-12, migração atômica 2-camadas, `_paths` SSOT marker, doc-vs-schema `extra=forbid`, descarte híbrido DELETE-vs-ARCHIVE.
- **Gate G10** (log-por-passo, NÃO-BATCH) explícito e verificável no prompt `#04-Executor` (gap-fix F9 do escopo v5.0.0).
- Enum `ErrorCode` no engine + `SEG-MIG-04` anti-leak.

### Changed (BREAKING — layout)

- **Layout v5:** `engine/{helpers,schemas}` · `agents/NN-<nome>/` (00..12, `12-retrospective` TERMINAL) · `memory/` · `tests/` · `Templates/` · `ADRs/` · `History/`.
- **Sentinel renumerado** de #09 para **#10** (`[[ADR-035]]`) — posicionado pós-#09-Docs e pré-#11-Review.

### Removed

- **Husks `Pipeline/` e `Agents Memory/` ELIMINADOS** — não existem mais no layout v5.

---

## [v4.5.0] — 2026-05-29 — RELEASE FINAL

**Lente Obsidian: vault navegável + templates Templater + dashboard Dataview + wikilinks — fecha a suíte v4.3→v4.5.**

> Obsidian é **LENTE de visualização, não SSOT** (ADR-032): os arquivos `.md` canônicos permanecem a
> fonte da verdade. A lente é aditiva (R-01) e não altera o fluxo canônico da Pipeline.

### Added

- **Vault Obsidian versionado (ADR-032).** `.obsidian/` com `community-plugins.json` (whitelist 3 IDs) + `community-plugins-checksums.json` (SHA-256 reais de `main.js`+`manifest.json` + provenance registry oficial). Plugins: dataview 0.5.68 + templater-obsidian 2.20.5 + tag-wrangler 0.6.4. RS-PA-006 hardening (`enableDataviewJs:false` + `enableInlineDataviewJs:false` LITERAL). RS-PA-007 (`.obsidiansyncignore` 6 patterns — segredos não sincronizam).
- **5 templates Templater** canônicos em `Templates/` (passaporte/escopo/sub-plano/threat-model/retrospective) — captura de passaporte <2min via hotkey (M45-A).
- **`_DASHBOARD.md`** com 6 queries Dataview DQL (READ-ONLY, sem JS) — render <3s; observabilidade navegável do harness.
- **Convenção wikilinks `[[..]]` opt-in (ADR-033)** + helper `helpers/_validate_wikilinks` (13 testes) + git pre-commit hook + CI (RS-PA-011). Gate canônico `--scope=new` (exit 0). CONTRIBUTING.md (CO-PA-03 fechado).
- **2 ADRs canônicos** `ADR-032` (obsidian-lente) + `ADR-033` (wikilinks-pre-commit), template Nygard 9 seções — flipados `Proposto → Aceito` no passo 14.8 após Audit #10, respeitando cronologia §13.
- **ADR-026** (context-budget-runtime) canonizado Status=Aceito (retroativo v4.3.0; CO-PA-08 fechado).

### Validated

- **Sentinel Audit #10 (decomposto, self-target):** Dim 2.7 = **9.305** 🟢 (≥9.25 ✅) + subscore 2.7.4 (Meta-Harness Maturity) = **9.5** (≥9.5 ✅). 12 queries WebSearch reais (fontes 2026 datadas). Delta vs Audit #9 (9.24) = +0.065 (melhoria). Relatório `History/sentinel-reports/sentinel-report-pipeline-a-plus-2026-05-29.md`.
- **10/10 GR-45-XX verdes** (4 determinísticos + 4 smokes GUI reais do operador + 1 canonização ADR + 1 Audit). Relatório `History/release-reports/release-v4.5.0.md`.
- **4/4 métricas M45:** M45-A captura <2min (×0.07) · M45-B onboarding ≤5 cliques · M45-C subscore 2.7.4 = 9.5 · M45-D 100% (13/13 ADRs com ≥1 backlink resolvível).
- **Invariantes:** ADR-014 cap 2500 tokens INALTERADO; ADR-015 `CANONICAL_12_GATES` len=12 LITERAL; SafeLog R-06 zero leak; baseline pytest 434 passed + 21 skipped (1 perf flaky não-lógico) + handoff_e2e/adversarial 59 + _smoke_subplanos 15/15.

### Carry-overs

- CO-V45-12-LEGACY: ~56 wikilinks legados em ADR-027..031 (`[[ADR-006/009/010/018/025]]`) — **aceitos como legado documentado** (gate canônico `--scope=new` verde; decisão do operador 2026-05-29); carry-over #08-Retrospective / Audit #11.
- CO-PA-08-MANUAL-ADRs (refs ADR-024..031 → ADR-026..033); M44-C/D wall-time + GR-44-05/06 (Task-tool em projeto-alvo); 6 CVE tooling ambiental (CO-PA-14-PIPAUDIT); pre-commit ao vivo + CODEOWNERS (quando `git init`); Audit #11 em 30 dias; Memória Híbrida v5.0.0 (R-10).

### Handoff

- **`emit_terminal()` chamado** — handoff TERMINAL #14-release-gates → #08-Retrospective (ADR-018). Fecha a suíte v4.3.0→v4.5.0.

---

## [v4.4.0] — 2026-05-28 — RELEASE FINAL

**Decomposição de agentes pesados + agentes opcionais #11/#12 + cadência Sentinel Audit #9.**

> Fundação v4.3.0 (context-budget runtime opt-in + telemetria — Blocos 01-02): entregue como camada
> base; release gates formais GR-43-XX (passos 14.1-14.3) ficam para sessão futura. Esta entry consolida
> o cohort v4.4.0 (Blocos 03-08 + 13 + 14.4/14.5).

### Added

- **Sentinel #09 DECOMPOSTO (ADR-027).** Orquestrador `09-Sentinel-Agent.prompt.md` (173 linhas ≤200) + 4 sub-agentes `<5KB`: `09a-inventario` / `09b-web-search` (3-12 queries Tavily paralelas) / `09c-gap-analysis` / `09d-score-dim27`. Schema-bridge `SentinelOrchestratorState` (≤1500 tokens). HandoffSchema externo INALTERADO (ADR-014). Topologia `09a → 09b‖09c → 09d`.
- **#02-Threat DECOMPOSTO (ADR-028).** `02a-stride` / `02b-owasp` / `02c-dread` / `02d-rs-consolidation`. Modo Simplificado (8) preservado monolítico; Modo Completo (12) decompõe — OPT-IN POR ROTEAMENTO (§13.11).
- **#03-Plan DECOMPOSTO CONDICIONAL (ADR-029).** `03a-wbs` / `03b-rs-adr-matrix` / `03c-gate-release`. Roteador `total_milestone_blocks > 6` dispara decomposição; ≤6 preserva fluxo monolítico (override `PIPELINE_PLAN_FORCE_MONOLITHIC`).
- **#11-Observability-Agent (ADR-030, OPCIONAL).** Gera esqueletos `otel_config.yaml` + `prometheus.yml` + `grafana-dashboard.json`. Custo zero (R-02); opt-in por roteamento.
- **#12-Docs-Agent (ADR-031, OPCIONAL, READ-ONLY).** Gera README + CHANGELOG + diagrama Mermaid. Zero escritas em `ADRs/` (RS-PA-010).
- **5 ADRs canônicos** `ADR-027..031` (template Nygard 9 seções + INV-NNN-01..05) — numeração pós-bump DEC-PA-13.02 (preserva v4.2.1 ADR-024/025).
- **Schemas Pydantic v2 novos** com `extra="forbid"`: `SentinelOrchestratorState`, `ThreatOrchestratorState`, `PlanOrchestratorState`, `ObservabilityReportSchema`, `DocsReportSchema` (28 ocorrências `forbid`).
- **Eval suites + handoff E2E:** `test_handoff_e2e.py` 26→45 (transições intra-orquestrador) + `test_adversarial_inj_suite.py` 14/14 + 12 suites de agente (148 testes). Baseline pytest **422 passed + 21 skipped**.

### Validated

- **Sentinel Audit #9 (decomposto, self-target):** Dim 2.7 = **9.24** 🟢 (≥9.20 ✅) + subscore 2.7.1 = **9.5** (≥9.5 ✅). 12 queries Tavily reais. Relatório `History/sentinel-reports/sentinel-report-pipeline-a-plus-2026-05-28.md`.
- **RS-PA-013 ACEITO (gate R-03, operador 2026-05-28):** drift estrutural sobre input idêntico (`test_09d_score_comparativo` 6/6) ≤0.1 ✅ vinculante; delta-absoluto vs Audit #6 (9.10) = 0.14 registrado como artefato de substituição de baseline (Audit #7 monolítico nunca executado), na direção de melhoria.
- **Release Gates:** 9/11 GR-44 verde hard (GR-44-05/06 wall-time de agente diferidos). Relatório `History/release-reports/release-v4.4.0.md`.
- **Invariantes:** ADR-014 cap 2500 tokens INALTERADO; ADR-015 `CANONICAL_12_GATES` len=12 LITERAL; SafeLog R-06 zero leak; pip-audit 0 CVE de deps v4.4.0 (6 CVE de tooling ambiental fora de escopo).

### Carry-overs

- GR-44-05/06 wall-time smokes (harness Task-tool em projeto-alvo); métricas M44-C/D/F (passo 14.6); 6 CVE tooling ambiental (CO-PA-14-PIPAUDIT); GR-43-XX/v4.3.0 release gates formais (14.1-14.3). `emit_terminal` final diferido para Bloco 14.8 (fim v4.5.0).

---

## [v4.2.1] — 2026-05-25

**Pipeline A+ Hardening — Handoff Confirmation Gate + Modo Fast-Track.**

### Added

- **ADR-024 — Handoff Confirmation Gate.** Parâmetro `require_user_confirmation: bool = False` em `helpers/auto_handoff.emit()`. Quando `True`, força `mode='copilable'` independente das capabilities do harness, exigindo que o usuário invoque manualmente o próximo agente. Precedência canônica: `require_user_confirmation > mode_override > env > caps > default`.
- **ADR-025 — Modo Fast-Track no #00-Brief-Agent.** Nova Fase 4 do Brief pergunta `modo_execucao_pipeline ∈ {"completo", "fast_track"}`. Em Fast-Track, o `#01-Brainstorm-Agent` é pulado e um `escopo-[slug].md` sintético é gerado pelo novo helper `_synth_escopo.py`.
- **Gates de progressão por fase no `#01-Brainstorm`.** Sub-agentes `01a..01d` agora marcam `confirmacao_usuario_fase_1X=True` apenas após resposta textual afirmativa explícita do usuário. O orquestrador `01-Brainstorm-Agent.md` bloqueia progressão entre fases sem essas confirmações via `SystemExit`.
- **Gate de handoff subsequente no `#01e-entregavel`.** Pergunta canônica ao usuário se quer encadeamento automático (`handoff_auto_subsequente=True`) ou manual nas transições restantes da pipeline. A resposta é propagada para `require_user_confirmation` no `emit()`.
- **Verificação de modo Fast-Track no orquestrador `#01-Brainstorm`.** Se invocado em projeto onde `modo_execucao_pipeline == "fast_track"`, aborta com `SystemExit` explicativo (defesa em profundidade — handoff do `#00-Brief` em Fast-Track aponta direto para `#02-Threat` ou `#03-Plan`).
- **Schemas aditivos:**
  - `ContextSchema.modo_execucao_pipeline: Literal["completo", "fast_track"] = "completo"`.
  - `BrainstormStateSchema`: `confirmacao_usuario_fase_1a/1b/1c/1d: bool = False` + `handoff_auto_subsequente: bool = False` (5 campos novos).
  - `HandoffSchema.skip_brainstorm: bool = False`.
- **`helpers/_synth_escopo.py`** — gera `escopo-[slug].md` sintético em modo Fast-Track. Coverage 92%. Frontmatter estritamente `EscopoSchema`-compatível (R-08 preservado); markers synth (`is_synthetic: true`, `synth_source`, `synth_timestamp`) ficam no corpo do markdown.
- **16 testes novos**: 5 unitários da flag `require_user_confirmation` (`test_auto_handoff_user_confirmation.py`), 7 do helper sintético (`test_synth_escopo.py`), 4 E2E dos dois modos (`test_handoff_user_confirmation_e2e.py`).

### Changed

- `auto_handoff.emit()` ganhou parâmetro `require_user_confirmation` (default `False` — backwards-compat 100%). Quando conflita com `mode_override="auto"`, emite `RuntimeWarning` citando ADR-024.
- `#00-Brief-Agent` — Fase 3 (Confirmação) agora desemboca na nova **Fase 4** (Escolha de Modo); Protocolo de Finalização tem chamada de `emit()` condicional por modo.
- `#01-Brainstorm-Agent` (orquestrador) — gates de progressão por fase + verificação Fast-Track entre fases.
- `#01a..#01d` — bloco "Confirmação textual do usuário (NOVO — ADR-024)" antes do handoff intra-cadeia.
- `#01e-entregavel` — novo gate de handoff subsequente + `require_user_confirmation=(not state.handoff_auto_subsequente)`.

### Backwards-compat

- **100% aditivo (R-01).** Todos os defaults preservam comportamento v4.2.0.
- Projetos existentes sem os 5 campos novos do `BrainstormStateSchema` continuam carregando (Pydantic aceita defaults).
- Projetos existentes sem `modo_execucao_pipeline` no `context.md` continuam carregando (default `"completo"`).

### Polish-driven divergences (vs PLANO-IMPL-handoff-confirmacao-v4.2.1)

- Helper `_synth_escopo.py`: frontmatter gerado é estritamente `EscopoSchema`-compatible (slug, nome_projeto, mvp, funcionalidades_completas, tamanho_classificado, decisoes_aprovadas, created_at). Markers synth (`is_synthetic: true`, `synth_source`, `synth_timestamp`) ficam no corpo do markdown — não no frontmatter (como o plano propunha) — para preservar R-01 (zero schema change em EscopoSchema) e R-08 (extra=forbid intacto). Os 4 testes do plano (incluindo `test_synthesize_validates_against_escopo_schema`) continuam passando com essa estrutura.
- 3 testes adicionais robustez (`test_synthesize_raises_on_missing_slug`, `test_synthesize_raises_on_no_frontmatter`, `test_synthesize_large_project_classification`) levam cov 87% → 92% (≥90% meta).

---

## [v4.2.0] — 2026-05-15

**Pipeline A+ Pós-v4 / Block 08 — Reorganização pasta minimalista (ADR-017) + Auto-Handoff Operacional (Blocks 05/06/07).**

### Added

- **`helpers/auto_handoff.py`** (Block 06) — helper canônico SSOT para handoff inter-agente. 92% cov, 38/38 testes. Suporta 3 modos: `copilable` (default fora de Claude Code), `auto` (default em Claude Code + Anthropic Agent SDK), `hybrid` (auto com fallback).
- **`schemas/handoff_schema.py`** (Block 05) — 3 classes Pydantic v2 (DecisionEntry / HandoffSchema / EmitResult) com `ConfigDict(extra='forbid')` + caps ADR-014 (artifact_paths≤10, context_summary≤2000c, decision_log≤20, decision≤500c, reasoning≤1000c). 14/14 testes em 0.48s.
- **`tests/agents/test_handoff_e2e.py`** (Block 07) — 26 cenários E2E (10 transições canônicas + 12 gates parametrizados + emit_terminal + sha256 determinístico).
- **ADR-012 / ADR-013-REV / ADR-014 / ADR-015 / ADR-017 / ADR-018** canonizados em `ADRs/`.
- **Protocolo de Finalização v4.2.0** documentado em `README.md` (substitui blocos textuais hard-coded em todos os 11 agentes vivos).
- **Convenção forward-compatible (ADR-017)**: novos relatórios Sentinel (Audit #5+) escritos diretamente em `../History/sentinel-reports/`; pasta `Pipeline/` mantém apenas runtime + 1 snapshot ativo.

### Changed (BREAKING — handoff)

- **11 agentes vivos** instrumentados com `helpers/auto_handoff.emit(...)` substituindo blocos textuais "PROMPT PARA A PRÓXIMA ETAPA". Grep textual em Pipeline/*.md vivos = **0 matches** (R-04 SSOT verde).
- **`#08-Retrospective-Agent`** declarado terminal exclusivo via `emit_terminal()` (ADR-018) — jamais chama `emit()` com `next_agent`.
- Pasta `Pipeline/` reorganizada (26 → 23 itens; 7 arquivos historicizados): `MIGRATION-v3-to-v4.md`, `POST-RELEASE-NOTES-v4.0.0.md`, `context-pipeline-a-plus-evolucao.md`, `implementation-log-pipeline-a-plus-evolucao.md`, `sentinel-report-pipeline-a-plus-meta-audit-2026-04-27.md`, `01-Brainstorm-Agent.v2.3.0.md.archive` movidos para `../History/<subpasta>/`; `_smoke_subplanos.py` movido para `../Agents Memory/helpers/`.
- Baselines antigos (`_baseline-v4.0.0/v4.1.0/v4.1.1`) movidos para `../Agents Memory/audit/historical/baselines/` (snapshot ativo `_baseline-v4.2.0-2026-05-15/` permanece em `Pipeline/`).

### Files moved (7)

| Origem | Destino |
|---|---|
| `Pipeline/MIGRATION-v3-to-v4.md` | `History/migrations/MIGRATION-v3-to-v4.md` |
| `Pipeline/POST-RELEASE-NOTES-v4.0.0.md` | `History/release-notes/POST-RELEASE-NOTES-v4.0.0.md` |
| `Pipeline/context-pipeline-a-plus-evolucao.md` | `History/contexts/context-pipeline-a-plus-evolucao.md` |
| `Pipeline/implementation-log-pipeline-a-plus-evolucao.md` | `History/implementation-logs/implementation-log-pipeline-a-plus-evolucao.md` |
| `Pipeline/sentinel-report-pipeline-a-plus-meta-audit-2026-04-27.md` | `History/sentinel-reports/sentinel-report-pipeline-a-plus-meta-audit-2026-04-27.md` |
| `Pipeline/01-Brainstorm-Agent.v2.3.0.md.archive` | `History/archive-agents/01-Brainstorm-Agent.v2.3.0.md.archive` |
| `Pipeline/_smoke_subplanos.py` | `Agents Memory/helpers/_smoke_subplanos.py` |

### Compatibility

- 11/11 agentes preservam ABI textual (helper substitui apenas o bloco final de handoff).
- 85/85 eval suites verdes em modo `claude-code-local` (R-05 / ADR-010 preservados).
- 26/26 testes E2E + 38/38 testes auto_handoff + 14/14 testes handoff_schema verdes pós-reorganização.
- Smoke `_smoke_subplanos.py` rodando da nova localização (`Agents Memory/helpers/`) com exit 0 (12/12 ok=True sobre suíte v4-pos-v4).

---

## [v4.1.0-harness-migration] — 2026-05-15

**Pipeline A+ Pós-v4 / Block 02 — Harness Migration (V08 + ADR-021).** Inversão da declaração canônica de harness primário: Copilot Agent Mode → **Claude Code (CLI/IDE)** com spawn nativo via Task/Agent tool.

### Changed (BREAKING — declaração canônica)

- **Harness primário invertido**: Copilot Agent Mode → **Claude Code (CLI/IDE)** (canoniza ADR-021).
- Capabilities **Task** e **Agent** (spawn nativo) promovidas de **OPCIONAL → EXIGIDA**.
- Modo PARALELO do `#03-Plan-Agent` passa a ser **DEFAULT** (era opcional).
- `#04-Executor-Agent` declara spawn nativo de sub-executores via Task tool como default em Milestone Blocks independentes.

### Added

- **ADR-021** (`ADRs/ADR-021-harness-primario-claude-code.md`) — justificativa arquitetural completa com matriz de impacto de co-benefícios.
- `POST-RELEASE-NOTES-v4.1.0.md` — notas de migração para operadores existentes.
- Co-benefícios desbloqueados (a..e) documentados no `README.md` seção "Harness Target Oficial":
  - (a) `auto_handoff mode=auto` vira default real (atualiza ADR-013 em Block 05)
  - (b) Sub-agentes `#03-Plan-Agent` paralelizam nativamente (atualiza Regra Inviolável #11)
  - (c) Eval suites em modo `claude-code-local` por default (gate ADR-010 ≥90% verde, custo $0)
  - (d) MCP servers viáveis em v5.0.0 (era v6.0+ — GAP-NEW-005)
  - (e) Hooks pós-execução via `settings.json` viabilizam `auto_handoff.emit` automático

### Compatibility

- **Copilot Agent Mode** segue suportado como **alternativa de fallback** com degradação graciosa documentada (R-01 — mudança aditiva, não substitutiva).
- **Claude Desktop + MCP** segue suportado como alternativa equivalente.
- **Anthropic Agent SDK** suportado para uso programático full-feature.
- 16/16 eval suites preservadas em modo `claude-code-local` (gate ADR-010 ≥90% ✅).

### Files edited (15 canônicos vivos)

- `README.md`, `03-Plan-Agent.md`, `04-Executor-Agent.md`, `00-Brief-Agent.md`, `02-Threat-Agent.md`, `05-Test-Agent.md`, `06-Security-Agent.md`, `07-Staff-Agent.prompt.md`, `08-Retrospective-Agent.md`, `09-Sentinel-Agent.prompt.md`, `10-Review-Agent.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `POST-RELEASE-NOTES-v4.0.0.md`.
- `POST-RELEASE-NOTES-v4.1.0.md` (NOVO).
- `ADRs/ADR-021-harness-primario-claude-code.md` (NOVO).

### Files NÃO tocados (legacy/archive/relatório — imutáveis)

- `context-pipeline-a-plus-evolucao.md` (4 matches preservados — passaporte v3.x histórico).
- `implementation-log-pipeline-a-plus-evolucao.md` (5 matches preservados — log histórico).
- `01-Brainstorm-Agent.v2.3.0.md.archive` (3 matches preservados — arquivo `.archive`).
- `sentinel-report-pipeline-a-plus-meta-audit-2026-04-27.md` (9 matches preservados — relatório imutável).

### Notas

- **Namespace ADR-022 conflitante**: Sentinel v1.3.0 já canonizou ADR-022 (migração `_tavily_search`/`_ddg_search` para `_search_engines.py`); Pipeline A+ Pós-v4 reusa ADR-022 para outro contexto (.env workspace-of-agents). Funcionalmente sem conflito (namespaces distintos) — documentar em release notes operacional.

---

## [v4.0.0] — 2026-04-26 — RELEASE FINAL DA EVOLUÇÃO PLANEJADA

**Block 4 — Meta-Harness Maturity (final).** Pipeline A+ atinge maturidade Meta-Harness conforme roadmap completo de v3.0.0 → v4.0.0.

### ⚠️ BREAKING CHANGES

- **Alias `context.md` REMOVIDO** (ADR-008). Apenas `context-[slug].md` é aceito. Projetos pré-v4.0.0 com `context.md` legacy → erro com instrução de migração via `helpers/migrate_v3_to_v4.py`.
- **`ContextSchema.load(slug=None)` agora levanta `ValueError`** (era warning em v3.x).
- **`#01-Brainstorm-Agent` decomposto** em 5 sub-agentes (`01a-captura.md` ... `01e-entregavel.md`). Orquestrador `01-Brainstorm-Agent.md` reduzido a 179 linhas (ADR-009). Histórico v2.3.0 preservado em `01-Brainstorm-Agent.v2.3.0.md.archive`.

### Adicionado

#### Block 4 / Passo 4.1 — Memória procedural workflows.md (4ª categoria — ADR-007)

- **`Agents Memory/memory/workflows.md`** — 4ª categoria de memória (procedural) com 3 entradas seed (WF-01..WF-03).
- **Multi-dimensional token budget** em `helpers/memory_reader.py` — caps por tipo: patterns 1500, antipatterns 1500, tech_decisions 1000, projetos 800, **workflows 700**.
- `memory_writer.py` reconhece `tipo="workflow"` (também `pattern`/`antipattern`/`tech_decision`/`project` via Pipeline-style ALLOWED_TIPOS) com cap individual write-time.
- 5 testes adicionais em `test_memory_reader.py` (`TestMultiDimensionalTokenBudget`).
- `#03-Plan-Agent.md`, `#04-Executor-Agent.md`, `#08-Retrospective-Agent.md` integrados ao tripé episódica + semântica + procedural.

#### Block 4 / Passos 4.2-4.3 — Eval suite formal por agente (ADR-010)

- **`Agents Memory/tests/agents/`** — framework de eval suite (`_eval_runner.py`, `_anthropic_client.py`, `conftest.py`).
- **16 eval suites operacionais**: 1 piloto (#06-Security com 5 fixtures completas) + 10 replicações (#00, #01, #02, #03, #04, #05, #07, #08, #09, #10) + 5 sub-agentes (01a..01e). Cada uma com ≥4 fixtures incluindo 1 adversarial obrigatória.
- Anthropic SDK (`anthropic>=0.21.0,<1.0`) adicionado em `requirements-dev.txt`.
- Prompt caching habilitado por padrão (Anthropic 2025) — custo controlado ≤ $20 USD por rodada semanal.
- **`tests/agents/dashboard.md`** — visão consolidada das eval suites (baseline).
- **`Pipeline/CONTRIBUTING.md`** — ciclo canônico de edição de agente com gate ADR-010.
- 71 sanity tests passing (estrutura/fixtures); 21 skipped (depend de `ANTHROPIC_API_KEY`).
- `#09-Sentinel-Agent` consulta `dashboard.md` (meta-observabilidade) — itens 2.7.4.6 e 2.7.4.7 adicionados ao checklist 2.7.4 Meta-Harness Compliance.

#### Block 4 / Passo 4.4 — `#01-Brainstorm` decomposto (ADR-009)

- **`schemas/brainstorm_state_schema.py`** — `BrainstormStateSchema` + 4 sub-schemas (`CapturaInicial`, `DeepDiveQA`, `PesquisaWeb`, `RefinamentoEntry`); 7 testes Pydantic v2.
- **5 sub-agentes** `Pipeline/01a-captura.md`, `01b-deep-dive.md`, `01c-pesquisa.md`, `01d-refinamento.md`, `01e-entregavel.md` (cada um < 5 KB).
- `Pipeline/01-Brainstorm-Agent.md` refatorado como orquestrador (179 linhas, < 200; mantém Regras Invioláveis canônicas).
- 5 eval suites adicionais para `01a..01e`.
- Cláusula de revisão (ADR-009): se score qualidade do escopo < v2.3.0 monolítico em 3 projetos consecutivos → reverter em v4.1.0.

#### Block 4 / Passo 4.5 — Loop automatizado parcial + score coerência + breaking release

- **`#08-Retrospective-Agent` propõe PRs estruturados** (sub-passo 4.5-bis — GAP-NEW-008). Humano revisa/aprova; agente nunca aplica diretamente.
- **Métrica de coerência RS** (sub-passo 1.1.bis — GAP-NEW-017): `|RS_implementados ∩ RS_previstos| / |RS_previstos|`. Peso 5% no score geral.
- **`helpers/migrate_v3_to_v4.py`** — script de migração automática `context.md` → `context-[slug].md` (dry-run + `--apply`).
- **`Pipeline/MIGRATION-v3-to-v4.md`** — guia de migração completo.
- **`Pipeline/POST-RELEASE-NOTES-v4.0.0.md`** — score evolution + lições aprendidas + candidatos pós-v4.0.0.
- `schemas/__version__` atualizado para "4.0.0".

### Modificado

- `schemas/context_schema.py::ContextSchema.load` — alias removido; `slug` obrigatório; mensagem de erro com instrução de migração.
- `helpers/_context_loader.py::load_context` — alinhado ao novo contrato BREAKING.
- `schemas/tests/test_context_schema.py` — testes de alias substituídos por testes de breaking + migration hint.
- 3 entradas em `tech-decisions.md` documentando: split #01, eval suite formal, memória procedural.

### Critérios atendidos

- ✅ ADR-007 — tripé memória completo (episódica + semântica + procedural)
- ✅ ADR-008 — alias `context.md` removido (BREAKING)
- ✅ ADR-009 — `#01` decomposto em 5 sub-agentes < 5 KB cada; orquestrador < 200 linhas
- ✅ ADR-010 — eval suite framework operacional para 16 agentes
- ✅ Multi-dimensional token budget operacional
- ✅ Loop Retrospective parcial fechado (proposta de PR estruturada)
- ✅ Score coerência RS ativo no #08

### Pendente após release

- Execução real das eval suites (depende de `ANTHROPIC_API_KEY` no ambiente).
- Re-execução `#09-Sentinel-Agent` sobre Pipeline pós-Block 4 (medição empírica score 2.7 ≥ 8.0).
- Refinamento iterativo de `expected_partial` em fixtures após primeira execução real (capture golden de projetos reais via `safelog.jsonl`).

---

## [v3.1.0] — 2026-04-26

**Block 3 — Isolation Tags & SafeLog (final).**
**Block 2 — Validation Layer (consolidado nesta release).**

### Adicionado

#### Block 3 — Isolation Tags & SafeLog (Passos 3.1–3.5)

- **`Agents Memory/schemas/safelog_schema.py`** — `SafeLogEntry` (Pydantic v2, ADR-006) com type-checking que **proíbe** campos sensíveis (`prompt_content`, `output_text`, `api_key`, `*_token`, `password`, `secret`, `credential`). 13 testes pytest.
- **`Agents Memory/schemas/isolation_protocol.md`** — SSOT canônico das 3 zonas estruturais (`<project_context>`, `<web_result>`, `<project_memory>`); REGRA LITERAL embutida + 12 IDs INJ-01..INJ-12 sem reprodução de regex (anti-pattern SSOT).
- **`Agents Memory/helpers/safelog.py`** — `log_execution()` (append atômico + thread-safe), `read_safelog()`, `aggregate_run()`. 13 testes pytest, smoke real validado.
- **`Agents Memory/helpers/_context_loader.is_block_complete()`** — gate inter-bloco automático (resolve GAP-NEW-021). 6 testes pytest.
- **Bloco "PROTOCOLO DAS 3 ZONAS ESTRUTURAIS" + "DETECÇÃO DE INJEÇÃO"** embutido em 7 agentes (#02, #03, #04, #06, #07, #09, #10) — 12 IDs INJ-XX listados sem regex; ≥7 menções de cada tag por agente.
- **Template "Conteúdo Adversarial Detectado"** adicionado no formato de output dos relatórios de #06, #07, #09, #10.
- **Bloco "OBSERVABILIDADE — REGISTRO EM SAFELOG"** adicionado em 10 agentes (todos exceto #01-Brainstorm-Agent — orquestrador monolítico até v4.0.0).
- **`#08-Retrospective-Agent` FASE 1.0**: leitura de `safelog.jsonl` + `aggregate_run` antes do scoring qualitativo (degradação graciosa para projetos pré-v3.1.0).
- **GATE INTER-BLOCO em `#04-Executor-Agent`**: validação automática via `is_block_complete` antes de iniciar bloco N+1.
- **`Pipeline/README.md`** — seção "Harness Target Oficial" declarando Copilot Agent Mode + capabilities exigidas/opcionais (resolve GAP-NEW-014).
- **4 testes adicionais sanitize_report_output** cobrindo LACUNA-01 em diferentes posições JSON (end-string, em arrays, em nested object, com escape sequences).

#### Block 2 — Validation Layer (já consolidado em log; reforçado nesta release)

- 12 schemas Pydantic v2 em `Agents Memory/schemas/` — ContextSchema, EscopoSchema, ThreatModelSchema, PlanoIndexSchema, SubPlanoSchema, ImplementationLogSchema, TestReportSchema, SecurityReportSchema, StaffReviewSchema, RetrospectiveSchema, SentinelReportSchema, ReviewReportSchema, MemoryEntrySchema.
- `helpers/_context_loader.py` (UX em PT-BR sobre ContextSchema).
- `helpers/memory_writer.validate_via_pipeline_schema()` + `helpers/memory_reader.validate_entries_against_schema()` — extensions opt-in, compat 100% com Sentinel.
- 11 agentes (#00..#10) com instrução de validação aditiva no output.

### Modificado

- 7 agentes-alvo (#02, #03, #04, #06, #07, #09, #10): bumps de versão patch + tag canônica `<project_memory>` substituindo `<sentinel_memory>` (exceto Sentinel — caso especial).
- 10 agentes (todos exceto #01) com instrução SafeLog operacional.
- `09-Sentinel-Agent.prompt.md` — referência explícita ao `isolation_protocol.md` como SSOT canônico; `<sentinel_memory>` mantido como caso especial documentado.

### Critérios atendidos

- 282 testes pytest passing (vs 246 pré-Block 3 → +36 novos)
- Cobertura combinada ≥ 60% (helpers/ + schemas/)
- 0 ocorrências de "isole mentalmente" como instrução ativa
- ≥7 menções de cada tag estrutural em cada agente-alvo

### Métricas Sentinel esperadas (re-execução pendente)

- Score 2.7 total: 4.5 → ≥ 7.0 (meta v3.1.0)
- Subscore 2.7.1 (Prompt Engineering): 6.8 → ≥ 8.5
- Subscore 2.7.2 (Output Validation): 3.6 → ≥ 7.5 (já em Block 2)
- Subscore 2.7.3 (Memory Architecture): 2.0 → ≥ 7.5 (já em Block 1)
- Subscore 2.7.6 (LLM Observability): 1.4 → ≥ 5.0 (Block 3)

### Pendente

- Re-execução do `#09-Sentinel-Agent` sobre a Pipeline pós-Block 3 (smoke 3.5.3) — agendada para sessão dedicada.
- Tag de release git (workspace não é git repo — documentação textual apenas).

### Decisão STOP / GO

Pipeline A+ v3.1.0 fechado. Block 4 (v4.0.0 — eval suite + memória procedural + agent splits) **NÃO inicia automaticamente** — usuário decide STOP em v3.1.0 ou GO para Block 4 após análise dos critérios:
- Se Sentinel re-executado mostrar score 2.7 ≥ 7.5 e usuário considerar valor capturado suficiente: **STOP em v3.1.0** é defensável.
- Se score < 7.5 ou se eval suite formal for desejada: **GO Block 4** (estimativa 2-3 meses).

---

## [v3.0.0] — 2026-04-26

**Block 1 — Foundation.**

### Adicionado

- 7 helpers Python migrados do Sentinel para `Agents Memory/helpers/` (ADR-001).
- `helpers/_paths.py` + `.workspace-marker.json` (ADR-003 — path discovery dinâmico).
- `Agents Memory/schemas/` criada com `injection_patterns.json` + `agent_invocation_contract.md`.
- `09-Sentinel-Agent.prompt.md` posicionado canonicamente entre #07-Staff e #08-Retrospective (ADR-002).
- Patch v1.0.1 do `web_search.py` (LACUNA-01 — regex `\\S+` → `[^\\s"]+`).
- Tabela de pesos do `#08-Retrospective-Agent` ampliada para 8 fases (Sentinel #09 = 10–12% por tipo de projeto).

### Modificado

- 11 agentes (#00..#10) com paths normalizados e `version:` canônico no YAML frontmatter.
- `01-Brainstorm-Agent` v2.3.0 — VERIFICAÇÃO DE MODO AGENTE explícita.

### Métricas

- 134/134 testes pytest passing
- 89.63% cobertura helpers
- 0 paths absolutos hardcoded em agentes

---

*CHANGELOG iniciado em 2026-04-26 — Block 3 da evolução Pipeline A+ v3.0.0 → v4.0.0.*
