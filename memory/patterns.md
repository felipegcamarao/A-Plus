# Patterns — Pipeline A+

> Memória **resetada em 2026-05-29** (v5.0.0 — fresh start). Conteúdo histórico arquivado em `<workspace>/Antigo/a-plus-agents-memory/patterns.md`.
> Barra de re-entrada: só entra padrão **confirmado em ≥2 usos E ainda válido no workspace atual**.

---
id: b3e366cd-f68c-423c-939b-042c5455c618
tipo: pattern
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 81eb10951892e0f8713758331c50241d86e7f53f6945949ee661ce1af0672132
hash_content: 81eb10951892e0f8713758331c50241d86e7f53f6945949ee661ce1af0672132
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **Migracao breaking R-04 em duas camadas (codigo atomico + doc/memoria zero-orfa)**: separar a renumeracao/move de CODIGO+TESTES (atomico por bloco, pytest verde a cada gate) da migracao de DOC/MEMORIA (gate zero-orfa por grep + wikilinks + suite) preserva R-01 a cada gate e cria pontos de rollback claros; proibe aliases (R-04).
  - Contexto: release MAJOR com ~112 arquivos e renumeracao total; ADR-036
  - Evidencia: Pipeline A+ v5.0.0 -- MB-04/05 (codigo) + MB-06 (doc/memoria); suite 886->947 sem regressao
  - Ultima confirmacao: 2026-05-31

---
id: 9c39132f-5713-4b72-832d-6c1ccfeb4cb0
tipo: pattern
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 5a24a6edae885be52c07c2888de8d0b914778d6fd4792fc4ba01fb0d7ef544a7
hash_content: 5a24a6edae885be52c07c2888de8d0b914778d6fd4792fc4ba01fb0d7ef544a7
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **Renumeracao preservando identidade via git mv R100**: ao renumerar agentes (numero=posicao de execucao), mover arquivos/pastas com git mv byte-identico (rename 100%) preserva historico e evita diffs espurios; a identidade do agente nao muda, so o numero.
  - Contexto: cauda 07-12 renumerada linear, 12-retrospective terminal; ADR-035
  - Evidencia: Pipeline A+ v5.0.0 -- MB-04/MB-05, 29/29 renames byte-identicos, suite verde
  - Ultima confirmacao: 2026-05-31

---
id: 209b5b46-c15d-4e58-bcba-871b6d064325
tipo: pattern
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 4c0b9c1833c42949fd483fd246aca045af579e26db9c50c1e40c684c2a948796
hash_content: 4c0b9c1833c42949fd483fd246aca045af579e26db9c50c1e40c684c2a948796
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **_paths SSOT estendida e validada ANTES de mover diretorios**: ampliar os resolvers (ancorados no marker de workspace) e rodar a suite com os internals ainda apontando o layout antigo ANTES de mover memory/ e tests/ evita janela de quebra de resolucao em runtime; a ordem importa (PR-03).
  - Contexto: F1 taxonomia top-level; ADR-037 / R-07
  - Evidencia: Pipeline A+ v5.0.0 -- MB-02 (paths) precede MB-03 (move); zero quebra de import
  - Ultima confirmacao: 2026-05-31

---
id: 37f4612d-1d29-455c-b0bf-e916aca24047
tipo: pattern
origem:
  projeto: higiene-distribuicao-self-contained
  arquivo: engine/helpers/_paths.py
  sessao_id: a034f978-7eb5-4fd6-8cbe-95ac4d4297aa
  data: "2026-06-02T20:00:00"
  hash_input: 1d27c1799360ce359d2b57d2b34820fddb8438188ec889db034025b4f95b4be3
hash_content: 1d27c1799360ce359d2b57d2b34820fddb8438188ec889db034025b4f95b4be3
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.3.0", "higiene-distribuicao-self-contained", "paths-ssot", "migracao-atomica"]
---

- Marker self-contained via WORKSPACE_SUBDIR vazio + _aplus_root (migracao atomica de 2 camadas): tornar o pacote o proprio workspace root SEM quebrar caminhos absolutos. Camada 1 parametriza o segmento numa constante com o valor antigo (marker ainda no pai, suite verde); camada 2 ATOMICA cria o marker-filho na raiz, troca o segmento para vazio e remove o marker-pai/inerte no mesmo passo logico. Em pathlib root/vazio/x e igual a root/x, logo os alvos resolvidos ficam IDENTICOS e o R-01 fica verde por construcao a cada sub-passo.
  - Contexto: refator estrutural de resolucao de caminhos (mover a ancora do workspace) em meta-harness; ADR-036/ADR-043.
  - Evidencia: Pipeline A+ v5.3.0 -- F4/MB-01 (12 resolvers parametrizados; test_paths 86/86; zero literal de composicao); suite 997->1000->1034 sem regressao.
  - Ultima confirmacao: 2026-06-02

---
id: 1e779961-2f27-4d7c-b7ba-a9bfcc894f34
tipo: pattern
origem:
  projeto: higiene-distribuicao-self-contained
  arquivo: engine/helpers/auto_handoff.py
  sessao_id: a034f978-7eb5-4fd6-8cbe-95ac4d4297aa
  data: "2026-06-02T20:00:00"
  hash_input: 6163428f55a3a0fa684d62f4f12f3a6d36fc1e333b7505a0cdcf9b403fc8e169
hash_content: 6163428f55a3a0fa684d62f4f12f3a6d36fc1e333b7505a0cdcf9b403fc8e169
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.3.0", "higiene-distribuicao-self-contained", "auto-handoff", "encoding"]
---

- Entrega de prompt copilavel encoding-safe (UTF-8 com fallback ASCII determinístico, SSOT do template intacta): um helper de entrega consome o prompt JA renderizado pela fonte unica e escreve robusto no stream de saida -- tenta UTF-8, reconfigura best-effort e, em QUALQUER UnicodeEncodeError, cai num fallback que mapeia a moldura para sinais ASCII e normaliza acentos via NFKD; NUNCA levanta. Default opt-in (parametro deliver desligado) preserva os call-sites bit-a-bit (net-zero). Mata o crash de moldura em terminais legados de codepage 1252 sem duplicar texto (R-04) e sem vazar conteudo sensivel (anti-leak).
  - Contexto: gate copilavel inter-agente em ambiente Windows com stdout legado; AT-09; RS-HAN-001.
  - Evidencia: Pipeline A+ v5.3.0 -- MB-02 (11 testes novos; 105 testes de handoff verdes bit-a-bit; cenario real em subprocesso de codepage legado provado).
  - Ultima confirmacao: 2026-06-02

---
id: a4b0d084-48ee-42c4-8382-892537cefa63
tipo: pattern
origem:
  projeto: camarada
  arquivo: tests/conftest.py
  sessao_id: e9bb3fab-1557-479b-944c-68031db324d1
  data: "2026-06-09T13:00:00Z"
  hash_input: 6d4cb97c0bdc1d5832adb29b61c6e752e90875bf9b0dfb98e32e33a4692cbe89
hash_content: 6d4cb97c0bdc1d5832adb29b61c6e752e90875bf9b0dfb98e32e33a4692cbe89
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v1.0.0", "agente-ia", "test-isolation", "higiene", "retrospective"]
---

- Isolamento de teste por fixture autouse SOB a arvore gravavel real (memory/.pytest-isolada/): quando a suite escreve em memory/ real e o tmp_path quebra invariantes de escopo, redirecionar _paths.memory_dir para um subdir por-teste DENTRO da memory/ real preserva memory/ como subconjunto do project_root (do qual dependem assert_writable e path_guard.is_in_scope), git-ignored, com rmtree no teardown que roda mesmo em falha. A suite termina SEMPRE com memory/ = so .gitkeep, sem limpeza manual; higiene reprodutivel supera a limpeza manual reincidente.
  - Contexto: projeto AgenteIA local-first com segregacao fisica (so memory/ gravavel) e leitura confinada ao escopo do projeto; tmp_path fora do projeto quebra os testes de escopo. ADR-008; RS-SEG-005/011.
  - Evidencia: Camarada v1.0.0 -- STAFF-003 (defeito de higiene do #05/#06 resolvido estruturalmente; suite 242 verde; memory/ final = so .gitkeep).
  - Ultima confirmacao: 2026-06-09

---
id: 1633991d-54b5-4fec-a3d8-db4464982df6
tipo: pattern
origem:
  projeto: slides
  arquivo: History-slides/12-Retrospective-slides/retrospective-slides.md
  sessao_id: b19d0f32-1831-42c3-997a-05e7a0b57327
  data: "2026-06-26T00:00:00"
  hash_input: 292cc896bf0ab99f0c4b260ce665f4d416f3322d8ad062455eea2e656512d37c
hash_content: c939ae10caaa2f24b98c8905faffd5fdb16d9d8a8744ee452cc09e4306678c8d
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["slides", "v1.0.0", "agente-ia", "seguranca", "3-zonas", "retrospective"]
---

- **Defesa agentica por isolamento arquitetural (3 zonas) com DESCARTE do bloco adversarial (nao filtro)**: encapsular todo conteudo ingerido como DADO com delimitadores neutralizados ANTES do encapsulamento (o dado nao fecha a propria zona) e DESCARTAR o trecho detectado como adversarial em vez de sanea-lo torna a barreira robusta a ofuscacao por construcao; o detector regex vira diagnostico, nao a barreira. Least-privilege (sem shell, sem leitura arbitraria) e human-in-the-loop nos gates de alto risco completam o desenho.
  - Contexto: AgenteIA que ingere arquivo/imagem/web nao-confiavel (OWASP Agentic ASI01 goal-hijack); local-first.
  - Evidencia: Slides v1.0.0 -- security/zones.py + security/process.py; 47+ vetores com ofuscacao; #06 9.3, #08 9.2, #10 (2.7.5) 9.2.
  - Ultima confirmacao: 2026-06-26

---
id: 40f9a6f5-177e-49be-954e-4b542b170582
tipo: pattern
origem:
  projeto: slides
  arquivo: History-slides/12-Retrospective-slides/retrospective-slides.md
  sessao_id: b19d0f32-1831-42c3-997a-05e7a0b57327
  data: "2026-06-26T00:00:00"
  hash_input: 292cc896bf0ab99f0c4b260ce665f4d416f3322d8ad062455eea2e656512d37c
hash_content: e55348997c2fc314e856f7c0d08fa7662a38e313c3d0436744b8aa670e5b9b2b
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["slides", "v1.0.0", "agente-ia", "observability", "form-factor", "retrospective"]
---

- **Decisao-de-pertinencia auditavel para fase/instrumentacao N/A ao form factor**: pular uma fase opcional (ex.: Observability OTel/Prom/Grafana) emitindo um artefato schema-valido que JUSTIFICA a nao-pertinencia (local-first, single-user, em lote, sem servidor/RPS, LLM sem metering em-produto) preserva rastreabilidade e e reconhecido pelo Sentinel como gap de ALINHAMENTO, nao de correcao. Superior a pular sem registro.
  - Contexto: AgenteIA local-first sem servidor/banco/RPS; fase opcional do meta-harness.
  - Evidencia: Slides v1.0.0 -- #07 ObservabilityReportSchema ok=True (skeletons=None com justificativa); #10 subscore 2.7.6 = 8.2.
  - Ultima confirmacao: 2026-06-26

---
id: ca16293e-36e9-49fe-a5da-f5cc9a775462
tipo: pattern
origem:
  projeto: Videos Agent
  arquivo: relatorio-staff-videos-agent.md
  sessao_id: 643ed839-7c3d-475a-b2f1-bf2b466ad6fb
  data: 2026-06-26
  hash_input: 2475b81d7ea83571e5aa6ac2dc91ecf26c447c4e0b37c54cba6131186d046e46
hash_content: 2475b81d7ea83571e5aa6ac2dc91ecf26c447c4e0b37c54cba6131186d046e46
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["videos-agent", "staff-review", "08-staff", "seguranca", "wiring"]
---

- **Entrypoint guardado separado do core injetavel testavel**: manter o core (processar) puro com runners injetaveis (teste determinístico sem binarios) E colocar as guardas de runtime (integridade de binarios + bloqueio de egress + intake/aprovador interativos) num executar() que envolve o core -- fecha o gap implementado-mas-nao-cabeado sem quebrar a suite (deps injetaveis no executar permitem regression test que prova a invocacao).
  - Contexto: ferramenta local single-user com binarios vendados (ffmpeg/whisper); RS-005/RS-003
  - Evidencia: Videos Agent #08-Staff -- STAFF-001; 101->103 testes verdes, exit 0
  - Ultima confirmacao: 2026-06-26

---
id: e461d266-0ad3-4257-b12d-c611b52a3c15
tipo: pattern
origem:
  projeto: testes-evals-v560
  fase: 12-retrospective
  data: 2026-07-02
  arquivo: retrospective-testes-evals-v560.md
  sessao_id: 6d1c040f-3536-401d-99bb-4cf26061b6d9
  hash_input: f5de11ff61b3f1a812593c7b572f816f8d63477fec2970ec801907a5a084267b
hash_content: 751ddf1887de957588fbcc5b0e804a66b98e739fb992d46ad5e5a0a691754e69
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.6.0", "poda-de-testes", "coverage", "testes-evals-v560"]
---

- **Poda de suite com classificacao adversarial + prova de coverage byte-identica**: antes de deletar qualquer teste, classificar TODAS as funcoes (tautologia/misto/regra) por agente independente com criterios objetivos, manter os guards de branch de aceitacao, e provar branch coverage identica antes/depois POR LOTE. No ciclo testes-evals-v560 a premissa do escopo (60 tautologias) caiu para 29 reais na classificacao — a meta percentual de poda foi recalibrada para zero-tautologia-restante em vez de deletar sinal. Aplicavel a qualquer poda: a meta e ruido zero, nunca contagem.

---
id: f4df0752-936a-4a71-bc17-e60218efb7fd
tipo: pattern
origem:
  projeto: testes-evals-v560
  fase: 12-retrospective
  data: 2026-07-02
  arquivo: retrospective-testes-evals-v560.md
  sessao_id: 6d1c040f-3536-401d-99bb-4cf26061b6d9
  hash_input: f5de11ff61b3f1a812593c7b572f816f8d63477fec2970ec801907a5a084267b
hash_content: 911b9af028f62f52e4957974dbae224f9cda6ab48f717b885ae096a769abc856
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.6.0", "eval-semantica", "llm-judge", "testes-evals-v560"]
---

- **LLM-judge offline-first com vereditos versionados**: gravar prompt e veredito do judge como arquivos versionados faz o pass-rate semantico rodar no gate default sem nenhuma chamada de LLM; runtime (claude-code-local custo zero) so e preciso para gerar vereditos novos. Combinar com: rubrica que REFERENCIA a SSOT de formulas, conteudo real delimitado como DADO, 1+ tarefa adversarial testando o proprio judge, e skip SEMPRE explicito no sumario. Calibracao humana e gate bloqueante (ancoras antes de fixar rubrica); ratificacao em bloco vale mas e mais fraca que vereditos cegos item-a-item — registrar.

---
id: 73b5ea65-e69d-434d-94fd-c1126ca450e1
tipo: pattern
origem:
  projeto: engine-v620
  arquivo: History-engine-v620/04-Execute-engine-v620/implementation-log-engine-v620.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 07b3c2d72509df7a775eba90d2327996371887b3bd4a67ad26231f59c42a9d7e
hash_content: a65ab04a16bb12c41034b08fbe78407aec2dbd48034d6d4b708ce9d5c105d7b0
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "ferramenta-interna-agente", "retrospective"]
---

- **Aposentadoria em massa fail-closed com uso medido DUPLO e descarte hibrido (Pipeline A+ v6.2.0)**: remocao de codigo acumulado SO e segura com a sequencia completa: (1) uso medido DUPLO — telemetria de runtime (safelog all-time + janela recente) E grep de consumo estatico, com a regua explicita de que teste-do-proprio-schema NAO conta como uso vivo; (2) tabela unica item -> veredito -> evidencia submetida a GO humano proprio ANTES de qualquer remocao; (3) execucao pos-GO em lotes staged revertiveis com suite verde POR COMMIT e delta de contagem 100 por cento atrelado a linhas aprovadas; (4) descarte hibrido (git mv para History/, identidade preservada) com o snapshot virando ASSERCAO EXECUTAVEL (conjunto frozen-que-so-encolhe exigindo o arquivo arquivado). Numeros do 1o uso integral: 1.413 linhas de produto arquivadas + 3.053 de teste deletadas atreladas, suite 1432/31/4 -> 1265/21/4 reconciliada lote a lote com ZERO delta fora de lote, revert de amostra provado. A regua operou nos DOIS sentidos: salvou da remocao 2 itens que o default mataria (schema com uso vivo triplo; diretorio .runs que era mecanismo offline-first vivo) e matou 7 itens sem uso nas 2 pernas. Evidencia: engine-v620 MB-6/MB-8 (commits 567e78b, 1177226, d9239dd, 0274be8, 3908e6e).

---
id: 814be8fb-b160-409f-b931-d2ddf877c933
tipo: pattern
origem:
  projeto: engine-v620
  arquivo: ADRs/ADR-076-safelog-multiprocesso.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 4efe52379ca38651f5b479ae7eddcfec4a58ec16d04f6783aee5fa2ec28d1554
hash_content: 563efc13e518acd0b1458dc8fb032ed01d4b96001afa755c7baf2afa1f63805d
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "ferramenta-interna-agente", "retrospective"]
---

- **Benchmark com criterio PRE-FIXADO antes de rodar + status-quo como prova da ameaca (Pipeline A+ v6.2.0)**: decisao tecnica entre alternativas so por benchmark cujo criterio de vitoria foi escrito ANTES da primeira execucao: teste eliminatorio (integridade zero-perda/zero-dup), metrica unica de decisao (p95 de escrita sob contencao) e MARGEM DE EMPATE quantificada (max de 1.0 ms ou 25 por cento do menor p95) — sem isso o executor escolhe pelos numeros que ja viu. Medir tambem o STATUS QUO como referencia nao-candidata prova a ameaca com dados (o modo atual perdeu 563 de 2000 linhas sob contencao) e blinda o ADR contra reversao por opiniao. Reproducibilidade minima: 3 rodadas com mesmo vencedor e mesma ordem de grandeza. Resultado no 1o uso: fila-por-PID + merge deterministico venceu lock-de-arquivo por ~10x no p95 (0.948 ms vs 10.104 ms) e a decisao rastreia a tabela publicada no ADR. Evidencia: engine-v620 MB-3 (ADR-076, commit d9a6074); o stress permanente derivado ainda encontrou corrida real do NTFS (EACCES transitorio no rename) antes de nascer verde.

---
id: 9f2d0e3f-5626-4a60-b319-2f1a95c106ad
tipo: pattern
origem:
  projeto: engine-v620
  arquivo: History-engine-v620/07-Retrospective-engine-v620/recalibracao/vereditos-ancora.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 94e5d0e589e0f118cd04d9c4a7f2bacc0c36644b82da516e8a4bb118cbf43873
hash_content: c56d7d362dc28b1eecf0d44f983d3120453c47d89770ccac5cb06c849f2e043c
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "ferramenta-interna-agente", "retrospective"]
---

- **Lacre sha256 para cegamento procedural quando a ordem ideal e inviavel (Pipeline A+ v6.2.0)**: em avaliacao cega (ancora humana vs judge automatico) a ordem canonica e ancora-antes-do-judge; quando ela se torna inviavel na sessao, a variante recuperavel e: rodar o judge em janela limpa, SELAR a saida em arquivo com sha256 publicado, escrever os vereditos-ancora AS CEGAS citando o hash do lacre (sem abrir o arquivo) e so entao abrir e comparar. A nao-contaminacao deixa de ser afirmacao e vira propriedade VERIFICAVEL: qualquer fase posterior re-computa o hash e confere que o lacre antecede as ancoras. Obrigatorio declarar a ressalva epistemica junto do resultado: se ancora e judge compartilham familia de modelo, a concordancia mede consistencia intra-familia, NAO alinhamento humano; conjunto sem caso negativo limita o poder discriminativo. Evidencia: engine-v620 MB-7 (concordancia 8/8, delta 0, baseline 91.67 mantido; lacre 5cd29a32 re-computado e batendo em 2 fases independentes); ratificacao humana permanece indelegavel no gate.

---
id: f4ad042a-9682-46b8-8e32-485ca0dc72c9
tipo: pattern
origem:
  projeto: camarada
  arquivo: camarada_engine/engine/runner.py
  sessao_id: 1926075c-e998-45e9-b07a-34fdd0e334e0
  data: "2026-07-09T00:00:00Z"
  hash_input: f00ffe18e284d12e1568d48ee12055c8ccaf0d7c4b86fdc1d96933912894f084
hash_content: f00ffe18e284d12e1568d48ee12055c8ccaf0d7c4b86fdc1d96933912894f084
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v1.1.0-B", "agente-ia", "ferramenta-interna-agente", "retrospective", "zero-acoplamento", "harness", "hooks"]
---

- **Fachada fina sobre engine testado (Camarada v1.1.0-B, DESV-O2-02)**: ao adicionar um plano de controle de harness (hooks/skills em .claude/) a um agente, mantenha a ORQUESTRACAO e a DECISAO em Python puro e testado DENTRO do engine (runner.py orquestra as skills; hooks_support.py decide o exit 0/2) e deixe os scripts .claude/ como FACHADAS FINAS que so fazem I/O e chamam o engine - o shell-out fica na borda, fora do engine. Assim a regra vive onde ha suite e o zero-acoplamento e REFORCADO em vez de enfraquecido: nenhum acoplamento vaza para dentro do engine e a logica permanece verificavel offline. Contraste: colocar a decisao no proprio script .claude/ tornaria a regra nao-testavel e re-acoplaria o harness a logica de negocio. Evidencia: Camarada v1.1.0-B - test_zero_acoplamento verde APOS nascer o .claude/ (settings.json + 4 hooks + 4 skills); hooks testados in-process; DESV-O2-02 aceito pelo #08 como reforco de invariante.

---
id: ff338ce2-82c3-42a8-a0ab-d7c80f566713
tipo: pattern
origem:
  projeto: camarada
  arquivo: camarada_engine/engine/_paths.py
  sessao_id: 1926075c-e998-45e9-b07a-34fdd0e334e0
  data: "2026-07-09T00:00:00Z"
  hash_input: aba337d65ff1b61677aab774fccab5fe85bcc9c174dc50920ea6ef3cb78869da
hash_content: aba337d65ff1b61677aab774fccab5fe85bcc9c174dc50920ea6ef3cb78869da
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v1.1.0-B", "agente-ia", "ferramenta-interna-agente", "retrospective", "segregacao-fisica", "anti-regressao", "RS-SEG-011"]
---

- **Recusar override de env como anti-regressao de segregacao fisica (Camarada v1.1.0-B, DESV-O2-03)**: quando um teste ou conveniencia pede um override de variavel de ambiente para o resolver do UNICO diretorio gravavel (ex.: memory_dir()), RECUSE - env redirecionavel transforma a superficie de escrita FIXA em superficie MOVEL e e regressao direta da invariante de segregacao (RS-SEG-011). A necessidade legitima por tras (isolar o diretorio no teste) resolve-se rodando o codigo alvo IN-PROCESS via importlib, herdando o isolamento do conftest, sem jamais expor o override em producao. Regra pratica: uma porta aberta 'so para teste' no gate de escrita e a mesma porta que um atacante usa - anti-regressao vale tanto quanto feature nova. Evidencia: Camarada v1.1.0-B - memory_dir() SEM override; hooks-test in-process herdam o conftest; DESV-O2-03 ratificado pelo #08 como recusa consciente de anti-padrao; RS-SEG-011 preservado, 63=63=63 pos-suite.

---
id: 22dc4acb-2159-4a07-8584-88f657dc9595
tipo: pattern
origem:
  projeto: camarada
  arquivo: upgrade-2026-07/ciclo-v2.0.0/12-Retrospective/retrospective-onda3-v2.0.0.md
  sessao_id: c3a13d2d-46d2-488b-bd99-d82236c52880
  data: "2026-07-11T00:00:00Z"
  hash_input: 634646f4afda4c55b72790497fe48137c1670e1a48443be82ce4be93f979ab42
hash_content: 8092cea1e88437fc3e68af8e2289eaf998ca5cdb3ea5f7764858fea0824aea32
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v2.0.0", "pattern", "guarda-epistemica", "memoria", "sintetico", "seguranca"]
---

- Guarda epistemica por construcao em TODAS as portas de escrita (Camarada v2.0.0, DESV-O3-03 / ADR-027 / RS-SEG-018) - 2026-07-11
  - Contexto: agentes que simulam (war-game, persona sintetica) produzem conteudo que NAO pode virar evidencia; a invariante "sintetico nunca e evidencia" costuma ser enforcada so na criacao do registro.
  - Pattern: enforcar a guarda no WRITER, na escrita (write_registro) E na promocao de status (set_status) - a porta lateral de promocao e o caminho de envenenamento que o texto do plano tipicamente esquece. Violacao = excecao explicita (GuardaSinteticaViolada) + 1 linha de safelog SEM texto sensivel (auditavel, nunca silencioso). Quarentena segue permitida (arbitrio humano de revisao).
  - Prova dupla exigida: teste de promocao negada NA SUITE + query de violacao no DB REAL devolvendo vazio + contador de evidencia real provado IMOVEL antes/depois das escritas simuladas.
  - Resultado no ciclo: a pior ameaca (AT-29, envenenamento epistemico) contida por construcao; o war-game entregou valor (roteiro v2 afiado por 15 achados de red-team) com custo epistemico zero.

---
id: 90fc537a-de22-4c1b-bd9d-d897e3d6aa32
tipo: pattern
origem:
  projeto: camarada
  arquivo: upgrade-2026-07/ciclo-v2.0.0/12-Retrospective/retrospective-onda3-v2.0.0.md
  sessao_id: c3a13d2d-46d2-488b-bd99-d82236c52880
  data: "2026-07-11T00:00:00Z"
  hash_input: e609a2fdb04a5d4c462d54b24f9372dbfdb1113dbe2940372c2fb23ac27555c7
hash_content: 9728ed46cd45174d42f9e483ccad20c549c67e0db22df8f8dbbf77f75eda28eb
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v2.0.0", "pattern", "unicode", "nfkc", "confusaveis", "anti-injecao"]
---

- Deteccao de evasao unicode = NFKC + mapa de confusaveis + offsets ao original (Camarada v2.0.0, DESV-O3-08 / RS-SEG-001) - 2026-07-11
  - Contexto: matcher de injecao que normaliza com NFKC puro NAO pega homoglifo cirilico/grego (nao e equivalencia de compatibilidade) - a evasao passa batida.
  - Pattern: normalizar SO para deteccao (NFKC + lowercase + remocao de zero-width + mapa de confusaveis cirilico/grego->latino), NUNCA o texto armazenado (byte-identidade provada por teste); manter mapa de offsets de volta ao original para a redacao recortar o trecho evasivo EXATO mesmo quando a normalizacao muda o comprimento (ex.: ligaduras).
  - Prova no ciclo: 3 evasoes novas no corpus (fullwidth, homoglifo cirilico, zero-width) DETECTADAS; regressao ASCII com offsets exatos; scan aplicado tambem a saida de persona sintetica (integracao com a guarda epistemica).

---
id: 5cef922f-c9e3-474a-9e4b-8103a74090ba
tipo: pattern
origem:
  projeto: camarada
  arquivo: upgrade-2026-07/ciclo-v2.1.0/12-Retrospective/retrospective-onda4-v2.1.0.md
  sessao_id: e10f7287-0c84-4be5-ab70-d93bbd9fd5a4
  data: "2026-07-12T00:00:00Z"
  hash_input: e0fe4ed10b2c826d807beaa3d232f55877543b98abf9e61c756d47e39e549df7
hash_content: 79e10510e5e85f3711d25c4bd47fc04230fbb51a46fbe14323e1b6ed7db9a595
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v2.1.0", "pattern", "honestidade", "claim-qualificado", "render", "fail-closed", "altimetro"]
---

- Honestidade por construcao em artefato gerado (Camarada v2.1.0, ADR-029 / RS-SEG-020 / F-33) - 2026-07-12
  - Contexto: instrumento/relatorio gerado que carrega claim de posicionamento (ex.: "primeiro modelo de maturidade de IA em GTM") tende ao over-claim quando o texto e livre — e revisao editorial nao e prova.
  - Pattern: claims e benchmarks viram CONSTANTES do engine (o template consome constantes, nunca texto livre) + validador fail-closed DENTRO do render que RECUSA a forma absoluta (excecao explicita HonestidadeViolada; regex com teste pos+neg cobrindo variantes absolutas). O gap de honestidade so fecha com o teste verde — prova executavel, nao julgamento.
  - Extensao que paga: aplicar o MESMO validador aos docs do ciclo que citam o claim (README/CHANGELOG/release-notes 4/4 OK no #09) — o guard-rail do produto audita a propria documentacao.
  - Limite conhecido: backstop claim-shaped e estreito (sinonimos de primazia passariam); mitigado por desenho (constantes) e rastreado como gap explicito (ampliar regex OU documentar no ADR).
  - Resultado no ciclo: 1o artefato desenhado para terceiro nasce honesto por desenho; F-33 fechado com prova; relatorio deterministico sem LLM elimina classe inteira de injecao/alucinacao no artefato entregue.

---
id: 082fae3e-7998-46fd-8fa0-ece8ad7efe68
tipo: pattern
origem:
  projeto: camarada
  arquivo: upgrade-2026-07/ciclo-v2.1.0/12-Retrospective/retrospective-onda4-v2.1.0.md
  sessao_id: e10f7287-0c84-4be5-ab70-d93bbd9fd5a4
  data: "2026-07-12T00:00:00Z"
  hash_input: e0fe4ed10b2c826d807beaa3d232f55877543b98abf9e61c756d47e39e549df7
hash_content: bb49d03fe164bc22a4d11ab4db18195b351d436c3e94c2ac065daf0334e3bb53
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v2.1.0", "pattern", "metrica", "contador", "kill-criteria", "fixture", "porta-unica"]
---

- Metrica de decisao imune a novos fluxos de escrita por camadas independentes (Camarada v2.1.0, ADR-028 / AT-32 / AT-33 / RS-SEG-019) - 2026-07-12
  - Contexto: uma metrica que mata/continua hipoteses (contador de entrevistas reais X/15, kill-criteria) e envenenavel por QUALQUER fluxo novo de escrita — dupla contagem, sobrescrita (upsert destrutivo) ou fixture que vaza ao DB real.
  - Pattern: (1) imunidade por TIPO — o contador unico conta apenas o tipo canonico do evento real (Experimento), e o registro do instrumento novo e um tipo/namespace proprio (FatoInsight alt-*) pela MESMA porta unica; (2) defesa em profundidade na leitura — exclusao ADITIVA por tag com teste pos/neg, mesmo sendo redundante com (1); (3) prova N+M na suite — N eventos reais + M registros do instrumento => contador==N e kill-criteria identico; (4) porta de escrita rejeita INCONDICIONALMENTE ids de fixture (fix-*), nao apenas sob flag de teste — o exemplo ficticio e IMPOSSIVEL de gravar por construcao.
  - Anti-alternativa com FATO: "enriquecer o MESMO registro" foi rejeitado porque o ON CONFLICT do writer substitui a linha inteira (perda do dado original) — rejeicao ancorada em mecanismo verificavel do codigo, nao em preferencia.
  - Resultado no ciclo: contador 0/15 IMOVEL provado no DB real (0 Experimento; 0 alt-*/fix-*); as 2 ameacas criticas do delta (AT-32/AT-33) contidas por construcao com camadas INDEPENDENTES.
