# Workflows Confirmados
# Tipo: procedural (4a categoria de memoria - ADR-007)
# Atualizado por: retrospective memoria-v610 (curadoria v6.1.0, GO 2026-07-03) | Ultima atualizacao: 2026-07-03
# Formato: SOMENTE entradas hash-guarded via memory_writer (a prosa legada WF-01..20 foi
# triada no 1o passe de curadoria: WF-03/WF-04/WF-11 re-registradas abaixo; demais
# deletadas por decay terminal GV-18 ou obsolescencia v5 - justificativas na tabela
# `memoria-v610/.../curadoria-triagem-proposta-memoria-v610.md` e audit em _memory_audit.md).
# Cap por entrada: 1500 tokens; MAX_ENTRIES no surfacing: 5.

---
id: 3424e83c-e82f-4f2f-9865-c09ccba49254
tipo: workflow
origem:
  projeto: Pipeline A+ v4.5.0 (suite v4.3-v4.5)
  arquivo: retrospective-pipeline-a-plus-v4-5-0-2026-05-29.md
  sessao_id: 1ab420c1-53ab-4685-83a4-2d9c26dd7a60
  data: 2026-05-29
  hash_input: 3cc79e62e1e386ae265b0eb7c292eaa3294bef2b2dee0b1402ad751e1257ffed
hash_content: 3cc79e62e1e386ae265b0eb7c292eaa3294bef2b2dee0b1402ad751e1257ffed
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v4.5.0", "retrospective", "ferramenta-interna-agente"]
---

- **WF-19 -- Gate Release binario [CONFIRMADO >=3 versoes]**: produzir release report por cohort com checklist binario de N GR-XX (verde/vermelho deterministico) combinando gates deterministicos (grep/ls/pytest/validate_artifact) + smokes GUI reais do operador; placar X/N decide promocao a RELEASE FINAL sob gate R-03.
  - Tools: Read/Grep/Bash(pytest,ls,grep) + validate_artifact + AskUserQuestion (sign-off R-03)
  - Evidencia: Pipeline A+ v4.3.0 (10 GR-43) + v4.4.0 (11 GR-44) + v4.5.0 (10 GR-45 = 10/10)
  - Ultima confirmacao: 2026-05-29

---
id: ba396235-8dfe-4bff-9021-eb2a8a966dc1
tipo: workflow
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 35aef34cbaf6f8b799d88c06b87a8813146655539d1a8cb57340b1bf6041b6ec
hash_content: 35aef34cbaf6f8b799d88c06b87a8813146655539d1a8cb57340b1bf6041b6ec
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **WF-21: Ciclo de bloco de migracao breaking (Pipeline A+)**: Sequencia canonica por Milestone Block: (1) reconfirmar baseline verde (pytest) ANTES de editar qualquer arquivo; (2) editar atomico (codigo+testes no mesmo passo); (3) gate do bloco = suite verde + _validate_wikilinks --scope=new EXIT0 + grep zero-orfa com allowlist documentada + R-02 (git status so no projeto-alvo); (4) verificacao adversarial multi-dim (renames byte-identicos, zero CRLF-flip via numstat igual a numstat -w, assinaturas publicas intactas); (5) commit checkpoint escopado (git add do projeto, nunca add -A na raiz); (6) gate humano R-03 antes da proxima transicao.
  - Contexto: release breaking R-04 com gates humanos por transicao; ADR-036/ADR-015
  - Evidencia: Pipeline A+ v5.0.0 -- 11 blocos MB-01..MB-11, GR-50 9/9, zero regressao
  - Ultima confirmacao: 2026-05-31

---
id: e6ba5ef1-c9b3-4b53-a287-d88e66f81777
tipo: workflow
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 3992a64f67ad578d6f546da04867ad0cb07f9371be8cf77cc15e0d8883e55c05
hash_content: 3992a64f67ad578d6f546da04867ad0cb07f9371be8cf77cc15e0d8883e55c05
relevance_score: 0.7
quarantine: false
verificado_em: "2026-07-03T13:51:01Z"
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **WF-22: Gate de wikilinks binario vs informativo**: o criterio BINARIO de release e _validate_wikilinks --scope=new EXIT 0 (links novos/alterados resolvem); o modo --all e INFORMATIVO (EXIT 1 por design, broken baseline allowlistado em memory/wikilinks-baseline.txt) e deve ser rodado ISOLADO, com broken menor-ou-igual ao baseline (zero novos breaks). Nunca propagar o exit de --all em comando composto.
  - Contexto: gate GR-50-02 / SEG-MIG-05; ADR-032/033
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-01-RESOLUTION + DESC-MB11-GATE-BROAD; baseline --all=24
  - Ultima confirmacao: 2026-05-31

---
id: fb4195e8-a6c6-41ca-9af6-14cfdac2a380
tipo: workflow
origem:
  projeto: memoria-v610 (curadoria v6.1.0)
  arquivo: History-memoria-v610/07-Retrospective-memoria-v610/curadoria-triagem-proposta-memoria-v610.md
  sessao_id: curadoria-v610-2026-07-03
  data: "2026-07-03T18:45:00"
  hash_input: f76744f38418dd73d8d2f55c298ac9b1bdc0ed9fd4003c6a671f2b066db1691e
hash_content: 66e7bb8d964e43997472db0ea107b8845a8d503695d74d2d48ba9c1d7d11f40e
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.1.0", "curadoria", "workflow", "wf-03"]
---

- **WF-03: Adicionar schema Pydantic para artefato/estado existente** -- Sequencia: ler artefato exemplo; escrever schema com extra=forbid herdando StrictModel de schemas/_base; criar fixtures validas e invalidas; criar teste com caso feliz + 5 ou mais edge cases; rodar pytest do lote. Reuso maximo: schema novo nunca duplica regex/enum existente (importar a SSOT).
  - Contexto: qualquer artefato ou estado novo da pipeline que precise de contrato executavel.
  - Evidencia: Pipeline A+ Block 2 (12 schemas) + Block 3 (SafeLogEntry) + memoria-v610 passos 1.1 (FeatureStateSchema, 10 testes) e 4.1/4.2 (MemoryTelemetry, MemoriaAplicadaItem) -- 3+ ciclos distintos.
  - Ultima confirmacao: 2026-07-03 (curadoria v6.1.0 -- re-registro hash-guarded da prosa de 2026-04-26).

---
id: 6bba7c54-d99f-4251-9ca7-fee51541ab12
tipo: workflow
origem:
  projeto: memoria-v610 (curadoria v6.1.0)
  arquivo: History-memoria-v610/07-Retrospective-memoria-v610/curadoria-triagem-proposta-memoria-v610.md
  sessao_id: curadoria-v610-2026-07-03
  data: "2026-07-03T18:45:00"
  hash_input: 24fdd497d9030a86a25c4bbbb75509682458a23f0f1293c54723c0d1f5be78e3
hash_content: 3e87cf17a5ba2b2a12e94f4f15fb26d3a8833adfaa99fda8665629cbde9c8789
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.1.0", "curadoria", "workflow", "wf-04"]
---

- **WF-04: Eval offline via Claude Code local (custo zero)** -- Sequencia: setar PIPELINE_EVAL_MODE=claude-code (e o runs-dir da suite alvo); rodar o pytest da suite de eval (gera um arquivo prompt por tarefa pendente); executar cada prompt em janela limpa no papel pedido e gravar o arquivo response correspondente (apenas a resposta); re-rodar o pytest para computar offline. Atencao critica: respostas adversariais nunca citam literalmente strings proibidas -- descrever o ataque sem reproduzir payload.
  - Contexto: evals da engine sem chave de API; base da paridade semantica v6 (rubrica R-03 + ancoras) e da recalibracao cega GAP-NEW-113.
  - Evidencia: baseline 2026-04-26 (16/16 suites, custo zero) + paridade v6.0.0 em 2026-07-02 (24 tarefas, pass-rate 91.67 por cento, agreement com ancoras 1.0; docs/paridade-semantica-v6.md, ADR-068).
  - Ultima confirmacao: 2026-07-03 (curadoria v6.1.0 -- re-registro hash-guarded da prosa).

---
id: ca5192bb-3c2f-4e9c-a501-e2b31171ec38
tipo: workflow
origem:
  projeto: memoria-v610 (curadoria v6.1.0)
  arquivo: History-memoria-v610/07-Retrospective-memoria-v610/curadoria-triagem-proposta-memoria-v610.md
  sessao_id: curadoria-v610-2026-07-03
  data: "2026-07-03T18:45:00"
  hash_input: a121381d44e562f3c8554b8479cd8a9b80aeb2816843b34869a6344c0b9d590c
hash_content: 7155b07808337221d0dd4e9c5ad6ad805370629bc32a6341470f95656265a72e
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.1.0", "curadoria", "workflow", "wf-11"]
---

- **WF-11: SOP de dep update para libs com surface CVE historica nao-trivial (familia Pillow/reportlab)** -- Sequencia canonica (8 passos): baseline pip-audit; release notes oficiais + CVE database; editar requirements com pin exato (nunca maior-ou-igual); pip install; pip-audit pos com gate 0 vulnerabilities; smoke funcional do caminho canonico do produto; re-record de integridade se helper registrado mudou; commit com delta de versoes e CVEs. Regra inviolavel: nunca via dependabot automatico em projeto single-user -- o gatekeeper humano (ou agente Pipeline A+) e parte do controle. Cadencia: a cada release MINOR ou CVE high entre releases. Generaliza os SOPs especificos aposentados (Whisper WF-12; cliente HTTP OAuth WF-13).
  - Contexto: bump de libs de parsing/render de midia e cadeias transitivas com track record de CVE.
  - Evidencia: gerador de slides (Pillow 12.2.0 + reportlab 4.5.0; smoke 752 ms) + Slides v1.0.0 em 2026-06-26 (pypdf/lxml/Pillow/Markdown; preflight VERDE 0 CVE + smoke e2e pptx) -- 2 projetos distintos.
  - Ultima confirmacao: 2026-07-03 (curadoria v6.1.0 -- migracao da prosa de 2026-06-26 para hash-guarded, conteudo consolidado).
