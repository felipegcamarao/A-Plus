# Tech Decisions — Pipeline A+

> Memória **resetada em 2026-05-29** (v5.0.0 — fresh start). Conteúdo histórico arquivado em `<workspace>/Antigo/a-plus-agents-memory/tech-decisions.md`.
> SSOT real de decisões = pasta `ADRs/`. Re-semear aqui apenas pointers leves para ADRs vivos quando útil para busca.

---
id: 5fd0310b-3670-458f-a6c6-9a418ca208fb
tipo: tech_decision
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 7045a22c71543da8de529ac4d29e3d8783ebac628d0ba21bbc15e26ce48b717e
hash_content: 7045a22c71543da8de529ac4d29e3d8783ebac628d0ba21bbc15e26ce48b717e
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **ADR-034..039 (v5.0.0) -- pointers**: taxonomia top-level engine/agents/memory/tests (ADR-034); renumeracao linear 00->12 com 12-retrospective terminal e CANONICAL_12_GATES position-agnostic intactos (ADR-035); migracao total atomica em duas camadas, gate zero-orfa, sem aliases (ADR-036); _paths.py SSOT ancorada em marker, resolvers completos, warning em memoria ausente (ADR-037); doc-vs-schema com extra=forbid como SSOT, PipelinePosition le=12, templates alinhados (ADR-038); descarte hibrido DELETE vs ARCHIVE item-a-item, .venv DEFER-HUMAN (ADR-039). SSOT real = pasta ADRs/.
  - Contexto: Pipeline A+ v5.0.0; 6 ADRs Aceitos 2026-05-29 sobre teto ADR-033
  - Evidencia: Pipeline A+ v5.0.0 -- GR-50 9/9 PASS; ADRs resistiram a implementacao sem revisao estrutural
  - Ultima confirmacao: 2026-05-31

---
id: bf939ddf-c447-4250-b489-c463d6799151
tipo: tech_decision
origem:
  projeto: canonizacao-adr-higiene-v521
  arquivo: ADRs/ADR-040-phase-dir-ssot.md
  sessao_id: 1a6c049d-68a8-4f2e-8402-a6b80d96f1b0
  data: "2026-06-01T17:30:00"
  hash_input: 7b990ebd5b9df44ba20733915b543404ca387a43f899b4f8b2ff0b3a91f27dfb
hash_content: 7b990ebd5b9df44ba20733915b543404ca387a43f899b4f8b2ff0b3a91f27dfb
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.2.1", "canonizacao-adr-higiene-v521", "adr", "governanca"]
---

- ADR-040/041/042 (v5.2.0, canonizados em v5.2.1) -- pointers: ADR-040 phase_dir como SSOT de roteamento de artefatos-de-fase (History-<slug>/NN-Nome-<slug>/); ADR-041 safelog CROSS-PROJETO em engine/ desacoplado do roteamento do handoff (gap #3); ADR-042 #08-Staff roteado para phase_dir (fim do unico HARDCODED-REPO). Agora EXISTEM como arquivos Nygard fisicos em ADRs/ (GAP-NEW-096 fechado) -- registrar este pointer e SEGURO (na v5.2.0 seria F9, pois os arquivos nao existiam). SSOT real = pasta ADRs/.
  - Contexto: Pipeline A+ v5.2.1; canonizacao retroativa sob R-CANON; ADRs/ 13->22 (cohort 034-042)
  - Evidencia: Pipeline A+ v5.2.1 -- MB-01 (9 ADRs Nygard) + gate G-a test_adr_canonization guarda a recidiva
  - Ultima confirmacao: 2026-06-01

---
id: 572e9262-7a42-4871-a306-c3e4b88856b0
tipo: tech_decision
origem:
  projeto: higiene-distribuicao-self-contained
  arquivo: ADRs/ADR-043-workspace-self-contained-marker-root.md
  sessao_id: a034f978-7eb5-4fd6-8cbe-95ac4d4297aa
  data: "2026-06-02T20:00:00"
  hash_input: 3f8bc840c54cacc40468ae0e866ecb88439db9f37cf8817bff04cd1894814839
hash_content: 3f8bc840c54cacc40468ae0e866ecb88439db9f37cf8817bff04cd1894814839
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.3.0", "higiene-distribuicao-self-contained", "adr", "distribuicao"]
---

- ADR-043/044/045 (v5.3.0) -- pointers: ADR-043 workspace self-contained = o marker passa a viver na RAIZ do pacote, WORKSPACE_SUBDIR vazio + _aplus_root como SSOT de composicao, migracao atomica de 2 camadas, alvos absolutos identicos, slug_validator antes de compor; ADR-044 DELETE 100 por cento no pacote distribuivel (refina o ADR-039 DELETE-vs-ARCHIVE: como History fica DENTRO do pacote, a proveniencia vive FORA, sob R-DEL/R-SEQ); ADR-045 distribuicao = pyproject 5.3.0 com deps fixadas, requirements consolidado top-level, esboco de CI com fitness-functions, gitignore endurecido, repo NOVO sem git-history como DEFER-HUMAN. Os tres EXISTEM como arquivos Nygard fisicos em ADRs/ (registrar este pointer e SEGURO; o gate G-a guarda a recidiva). SSOT real = pasta ADRs/.
  - Contexto: Pipeline A+ v5.3.0; passe de perfeicao/distribuicao sobre teto ADR-042; faixa 043-045 reservada e canonizada
  - Evidencia: Pipeline A+ v5.3.0 -- MB-10 (3 ADRs fisicos) + gate G-a test_adr_canonization 11/11 (dangling=0); F4/F1/distribuicao implementados como descrito
  - Ultima confirmacao: 2026-06-02

---
id: 75e597e9-686d-4c4e-ac17-50dbfab15447
tipo: tech_decision
origem:
  projeto: lca-delta-v1-1-reuso-cross-projeto
  arquivo: engine/helpers/_error_codes.py
  sessao_id: 450dd84e-c128-4cd2-aea2-9e04d0bbc713
  data: "2026-06-03T12:00:00"
  hash_input: 446d6b739f0c2daf3c5d4619a9b668961de9c62a6d3cd59b745585e4161250ff
hash_content: afdf3b0141352f5963c4ffd262af10883c20c69c1c3783d33c91cf943e2576eb
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "cross-project-reuse", "import-collision", "enum-decouple", "lca-delta-v1.1"]
---

Desacople de enum-folha para reuso cross-projeto do engine. Quando um helper do engine e reusado por um projeto-consumidor que possui pacotes locais homonimos (por exemplo helpers e schemas), imports package-qualificados como from helpers.auto_handoff import ErrorCode colidem em sys.modules e quebram com ModuleNotFoundError ao carregar via alias. Fix minimalista e net-zero: extrair o simbolo compartilhado (o enum ErrorCode) para um modulo-folha sem dependencias (engine/helpers/_error_codes.py) e importa-lo em modo dual (relativo no modo pacote, bare no modo script), re-exportando-o do modulo original para preservar a identidade do objeto e todos os call-sites. Com isso a cadeia de reuso deixa de puxar o modulo pesado que importa schemas, cobrindo as duas classes de colisao (helpers e schemas) sem vendoring. Aplicado no LinkedIn Content Agent DELTA v1.1 objetivo A1.
  - Contexto: helper de engine reusado por projeto-irmao com pacotes locais homonimos; alias sentinel_helpers; Regra Inviolavel 11 (reuso obrigatorio sem vendoring).
  - Evidencia: gate D4 satisfeito -- suite A+ 1056 passed 31 skipped verde mais import helpers do projeto consumidor com exit 0; identidade do enum provada (auto_handoff is _error_codes is _validate_handoff igual a True).
  - Ultima confirmacao: 2026-06-03

---
id: fec282df-1fde-4c12-ab14-7fafdcbd4dee
tipo: tech_decision
origem:
  projeto: camarada
  arquivo: camarada_engine/engine/semantic.py
  sessao_id: e9bb3fab-1557-479b-944c-68031db324d1
  data: "2026-06-09T13:00:00Z"
  hash_input: d66336cc66c2a5886943a91a6dea46a67a3a3c128ac0c02e0fe1e0d8029c449a
hash_content: d66336cc66c2a5886943a91a6dea46a67a3a3c128ac0c02e0fe1e0d8029c449a
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v1.0.0", "agente-ia", "embedder", "memoria-hibrida", "retrospective"]
---

- Embedder determinista pluggable como ponte para neural local (Camarada, ADR-012/DESV-02): para entregar memoria semantica local-first na v1 SEM download de modelo, o embedder projeta hashing de tokens mais char-ngrams L2-normalizados em 256 buckets, embarcado no mesmo .db via sqlite-vec, atras de uma interface embed() pluggable. Captura similaridade de superficie (lexical), nao conceitual (sinonimo/parafrase), mitigado por FTS5 em paralelo. A decisao-chave e a pluggabilidade: trocar embed() por um modelo neural local (ONNX/sentence-transformers) NAO muda o store, so reindexa; a divida vira troca de uma funcao e nao refactor. Upgrade previsto no roadmap (GAP-NEW-001).
  - Contexto: memoria de agente local-first single-user; recall hibrido FTS5 mais k-NN vetorial num unico SQLite (ADR-012). Aceito na v1 por design pluggable.
  - Evidencia: Camarada v1.0.0 -- semantic.embed mais recall.recall; DESV-02 ratificado pelo #08 (risco medio funcional para roadmap) e pelo #10 (subscore 2.7.3 = 8.7).
  - Ultima confirmacao: 2026-06-09

---
id: 3957109b-f392-4296-9ca5-076e7b1b7ebb
tipo: tech_decision
origem:
  projeto: slides
  arquivo: History-slides/12-Retrospective-slides/retrospective-slides.md
  sessao_id: b19d0f32-1831-42c3-997a-05e7a0b57327
  data: "2026-06-26T00:00:00"
  hash_input: 292cc896bf0ab99f0c4b260ce665f4d416f3322d8ad062455eea2e656512d37c
hash_content: 4760472ed5a3c1c84c3475d39f9049167c53f75f2d708b4a3df11451b7471987
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["slides", "v1.0.0", "agente-ia", "adr", "python-pptx", "retrospective"]
---

- **ADR-001..011 (Slides v1) -- pointers**: ADR-001 motor = python-pptx; ADR-002 auto-fit deterministico proprio (autofit nativo nao-confiavel, issue python-pptx #715); ADR-003 fluxo hibrido preset-first; ADR-004 data-viz v1 = barra/linha nativos (Knaflic); ADR-005 deck-spec DSL = YAML estendido versionado; ADR-006 stack de parsing custo-zero com XXE/DTD off por lib; ADR-007..011 (seguranca) cobrem RS-SEG-001..009 (matriz 100%, 0 orfaos): 3-zonas+parser endurecido, egress allowlist+anti-SSRF, orcamento de recursos deterministico, saida .pptx embutida+escapada+higiene+confinamento, integridade do kit+disciplina de deps. SSOT real = History-slides/03-Plan-slides/plano-implementacao-slides/ADRs.md.
  - Contexto: Slides v1.0.0 (AgenteIA local-first custo-zero); 11 ADRs resistiram a implementacao sem revisao estrutural.
  - Evidencia: Slides v1.0.0 -- #04 implementa 11/11 ADRs; #06 9/9 RS por evidencia; #08/#10 confirmam aderencia.
  - Ultima confirmacao: 2026-06-26

---
id: 4a67430b-2a0c-41ba-8600-454fd1a26fe3
tipo: tech_decision
origem:
  projeto: camarada
  arquivo: camarada_engine/engine/search/mix.py
  sessao_id: 1926075c-e998-45e9-b07a-34fdd0e334e0
  data: "2026-07-09T00:00:00Z"
  hash_input: 0bc92ba688fc4cef0713dcbb285339817bace9899903bb7b9280ce47de02604e
hash_content: 0bc92ba688fc4cef0713dcbb285339817bace9899903bb7b9280ce47de02604e
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v1.1.0-B", "agente-ia", "ferramenta-interna-agente", "retrospective", "egress", "busca-viva", "enforcement"]
---

- **Egress web VIVO (Exa/Tavily) + hooks de enforcement .claude/ com decisao pura no engine (Camarada v1.1.0-B, ADR-016..022)**: o ciclo estreia a busca web viva - Exa e Tavily reais (Brave/Firecrawl/Jina removidos como aspiracional; Jina Reader DIFERIDO a Onda 3 por ADR-017), com _http_get_json ganhando POST mas mantendo a allowlist http/https anti-SSRF (B310) intocada. Toda query atravessa o egress-guard deny-by-default (prepare_egress + classify) e sai SANITIZADA; o safelog estendido grava so metadados (redigidos=N, nunca a query/segredo). Em paralelo nasce o plano de controle .claude/ (4 hooks: Stop fail-open / git-commit + WebSearch fail-closed) cuja DECISAO vive em hooks_support.py (puro, testado), com os scripts .claude/ como fachadas de I/O.
  - Contexto: agente local-first monousuario que exerce egress vivo pela 1a vez; governanca de custo por ADR-022 (multi-agente so breadth-first) auditavel pelo evento tokens_sessao.
  - Evidencia: smoke Tavily VIVO (beachhead->[REDIGIDO] sob rede real, redigidos=1, termo ausente do log; 3 URLs reais); RS-SEG-017 fecha a fronteira TB-G (.claude/); Bandit 0H/0M/7L; pip-audit clean. Smoke Exa pendente de EXA_API_KEY (evidencia 2/2 -> 1/2; caminho identico ao Tavily, provado por mock) - carry-over, nao defeito.
  - Ultima confirmacao: 2026-07-09

---
id: 5f950507-fc64-435d-ba1d-c36f9198a28c
tipo: tech_decision
origem:
  projeto: camarada
  arquivo: upgrade-2026-07/ciclo-v2.0.0/12-Retrospective/retrospective-onda3-v2.0.0.md
  sessao_id: c3a13d2d-46d2-488b-bd99-d82236c52880
  data: "2026-07-11T00:00:00Z"
  hash_input: c279e6c9b0b4ea42587530f65935f2b2da58ddfd82552e3d252a3859dc72a8b4
hash_content: b0d42a7f9516883f9fd84b49b2c5c946ebf49cbee50d105677e3479d74edc682
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v2.0.0", "tech-decision", "subagents-nativos", "embedder-neural", "onnx", "adr-023-027"]
---

- Camarada v2.0.0 (Onda 3, MAJOR): modernizacao do harness com 3 decisoes-chave (ADR-023..027) - 2026-07-11
  - Confinamento pela plataforma (ADR-023/026): personas migradas a .claude/agents/ com allowlist explicita nao-vazia + disallowedTools de cinturao; guard interno (role_confinement) APOSENTADO so apos mapa 1:1 (invariante -> mecanismo nativo -> prova) + espec executavel verde (test_agents_frontmatter, drift injetado detectado). Nenhum subagent escreve memoria nem invoca outro agent; memory_writer segue porta unica. Evidencia empirica pos/neg do bloqueio = roteiro manual (carry-over P1; estatica verde da o risco residual baixo).
  - Embedder neural com proveniencia (ADR-025): hardware-check MEDIDO na maquina real decide o modelo (bge-m3 int8 542 MiB reprovado por RAM; granite-97m ONNX oficial quint8 93 MiB/384d aprovado); SHA-256 de modelo E tokenizer verificados A CADA load (mismatch = erro explicito, nunca fallback silencioso); estado do indice na meta do PROPRIO DB (snapshot/restore transportam a decisao); migracao com snapshot verificado como pre-condicao DENTRO da funcao + escrita dupla ate a Decisao do A/B + rollback ensaiado por teste + drop so apos novo snapshot.
  - Decisoes negativas com numeros (F-38): reranker DISPENSADO com dados do A/B (30 pares reais; 8/10 sinonimos no top-5; 2 misses de vocabulario irrecuperaveis por re-rank) + gatilho de reabertura registrado; Serafim fora por hardware MEDIDO com clausula de revisao; Jina NAO entra (ADR-024) com gatilho por demanda real. O nao-feito fica tao auditavel quanto o feito.

---
id: 4d85c586-d18f-42e3-b36c-3e7457e7275c
tipo: tech_decision
origem:
  projeto: camarada
  arquivo: upgrade-2026-07/ciclo-v2.1.0/12-Retrospective/retrospective-onda4-v2.1.0.md
  sessao_id: e10f7287-0c84-4be5-ab70-d93bbd9fd5a4
  data: "2026-07-12T00:00:00Z"
  hash_input: e0fe4ed10b2c826d807beaa3d232f55877543b98abf9e61c756d47e39e549df7
hash_content: eded9e698c8afaf2c0eccaf09fff4c30f6fbaff232447a12eeee43ba31680730
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v2.1.0", "adr-028", "adr-029", "porta-unica", "honestidade", "tb-i", "altimetro"]
---

- Camarada v2.1.0 (Onda 4): ADR-028 registro do instrumento pela porta unica + ADR-029 honestidade como constante validada no render - 2026-07-12
  - ADR-028: aplicacao real do Altimetro = FatoInsight PROPRIO (ids alt-*, origem=[REDACTED-NAME], payload JSON canonico) ligado ao Contato por pertence_a — NUNCA um 2o Experimento nem upsert sobre a entrevista (o ON CONFLICT do write_registro substitui a linha inteira = fato do codigo que rejeitou a alternativa). Contador de kill-criteria imune por tipo + exclusao aditiva por tag + prova N+M.
  - ADR-029: honestidade POR CONSTRUCAO — claim qualificado Q5 e benchmark ancorado como constantes do engine; validar_honestidade() recusa a forma absoluta DENTRO do render (fail-closed, teste pos+neg); rubrica = estrutura de dados no engine (SSOT) com docs/altimetro-rubrica.md GERADO (drift = falha de suite).
  - Complementos de fronteira: TB-I (1o artefato para terceiro) fecha no desenho — relatorio deterministico sem LLM; saida UNICA via runner -> export.exportar com ConfirmacaoExportAusente sem confirmacao humana; redacao provada. Fixture ficticio fix-* com rejeicao INCONDICIONAL na porta de escrita (AT-32 por construcao).
  - Resultado: 2 ADRs resistiram a implementacao sem revisao estrutural; matriz de acompanhamento 100% sem linha aberta; ciclo nasceu limpo (0 correcoes inline).
