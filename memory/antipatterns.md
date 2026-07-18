# Antipatterns — Pipeline A+

> Memória **resetada em 2026-05-29** (v5.0.0 — fresh start). Conteúdo histórico arquivado em `<workspace>/Antigo/a-plus-agents-memory/antipatterns.md`.
> Barra de re-entrada: só entra antipadrão **confirmado E ainda aplicável ao stack/contexto atual**.

---
id: 55a5ddaa-882d-42d5-aa95-5c3064c52227
tipo: antipattern
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: d1446c5d01156a92019d268af88284bbe2008f0423371508fe2abfe60baac04b
hash_content: d1446c5d01156a92019d268af88284bbe2008f0423371508fe2abfe60baac04b
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **Confiar na glob-brace do ripgrep como gate de seguranca R-01**: padroes com chaves tipo engine-ou-tests/**/*.py podem nao expandir no rg-tool, gerando falso 'sem refs' e um delete que quebra a suite. Consequencia: 15 testes quebrados por delete de fixture consumida. Alternativa: a verificacao definitiva de 'seguro deletar' e rodar a suite, nao o grep.
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB07-EVALDUMPS (_adversarial_fixtures restaurado)
  - Ultima confirmacao: 2026-05-31

---
id: 48c9dcb1-870b-4329-8a68-23b93562547a
tipo: antipattern
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: 14d97f958f4781e81c28de145abce7cb579eb9d286f670a54bd8e6bc5b365c7d
hash_content: 14d97f958f4781e81c28de145abce7cb579eb9d286f670a54bd8e6bc5b365c7d
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **Link de duplo-colchete bare na prosa de log/desvio**: escrever wikilinks na prosa de um .md varrido pelo validador (o log e filho top-level, sempre em --scope=new) introduz broken-link latente que aparece no bloco seguinte. Consequencia: gate de wikilinks vermelho recorrente. Alternativa: envolver todo wikilink em inline-code (o parser ignora).
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB04/07/08/09/10-WIKILINKS (5 reincidencias)
  - Ultima confirmacao: 2026-05-31

---
id: 478f23cb-d770-428a-8c96-d858f789e65e
tipo: antipattern
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: d18ba34f0801b073d93e77dc5c06c2a67aaf6afd5499bf05e04ed2f3516d1937
hash_content: d18ba34f0801b073d93e77dc5c06c2a67aaf6afd5499bf05e04ed2f3516d1937
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **Propagar o exit de _validate_wikilinks --all em comando composto**: o modo --all retorna EXIT 1 por design (broken baseline allowlistado), entao encadea-lo com and-and faz o shell abortar o resto. Consequencia: cascade de cancelamento de chamadas. Alternativa: rodar --all isolado e informativo; o criterio binario e --scope=new EXIT 0.
  - Evidencia: Pipeline A+ v5.0.0 -- DESC-MB11-GATE-BROAD
  - Ultima confirmacao: 2026-05-31

---
id: 4b0fc60c-c797-4b6d-bff3-208db284b692
tipo: antipattern
origem:
  projeto: Pipeline A+ v5.0.0 (reestruturacao)
  arquivo: retrospective-pipeline-a-plus-v5-reestruturacao.md
  sessao_id: 8ab401d1-68a5-43ee-9a0a-464a3bc05a6f
  data: 2026-05-31
  hash_input: d9591a30cff527105c978f8479e60393b6da15817690f63b89382451289b90c4
hash_content: d9591a30cff527105c978f8479e60393b6da15817690f63b89382451289b90c4
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.0.0", "reestruturacao", "ferramenta-interna-agente", "retrospective"]
---

- **Prosa do log ficando atras do frontmatter SSOT**: deixar a tabela/secao em prosa do implementation-log desatualizada enquanto o frontmatter (validado por schema) avanca confunde fases downstream que leem o estado errado; e o proprio antipadrao F9, observavel no log da v5 (Status Geral parou em MB-10). Alternativa: gate G10 log-por-passo + precedencia explicita do frontmatter.
  - Evidencia: Pipeline A+ v5.0.0 -- corpo do impl-log stale vs frontmatter concluido; F9/G10
  - Ultima confirmacao: 2026-05-31

---
id: c13f35dc-b758-4a97-98ef-e38235c43179
tipo: antipattern
origem:
  projeto: roteamento-outputs-higiene
  arquivo: History-roteamento-outputs-higiene/10-Sentinel-roteamento-outputs-higiene/sentinel-report-roteamento-outputs-higiene-2026-05-31.md
  sessao_id: 3aa856c4-0453-4964-bac3-02dcbcc2fa54
  data: "2026-05-31T23:59:59"
  hash_input: 815e6b7dad7d3c13fa839c9b5d7adf0b373619ec175fe9d477b5324b6fa341eb
hash_content: 815e6b7dad7d3c13fa839c9b5d7adf0b373619ec175fe9d477b5324b6fa341eb
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.2.0", "roteamento-outputs-higiene", "ferramenta-interna-agente", "retrospective"]
---

- F9 generalizado - decisao/referencia canonica ficando atras da SSOT: alem da prosa do impl-log (forma original v5.0.0), o antipadrao reincide como (a) refs stale no PROPRIO prompt do agente (#08-Staff: next_agent + nome de artefato), (b) decisao de ADR registrada no impl-log mas SEM o arquivo correspondente em ADRs/ (GAP-NEW-096), (c) pipeline_position do passaporte defasado vs estado real.
  - Consequencia: fases downstream e auditorias leem estado/decisao desatualizados; divida de governanca Nygard que a cadeia impl-log-como-SSOT nao pega sozinha.
  - Alternativa: gate de canonizacao (ADR vira artefato obrigatorio quando citado como implementado) + reconciliacao do pipeline_position no fechamento + fix literal net-zero das refs nos prompts.
  - Evidencia: Pipeline A+ v5.2.0 -- GAP-NEW-096 (ADR-040/041/042 ausentes de ADRs/, achado fresco #10) + drift de refs no prompt #08-Staff (#08/#06) + pipeline_position [0,1,3,4,5,6,7,8] com fases 9/10/11 ja concluidas. Mesma familia do antipadrao 'prosa do log atras do frontmatter' (v5.0.0).

---
id: 8eece630-e407-439f-b2fe-38e0f67c9f6c
tipo: antipattern
origem:
  projeto: higiene-distribuicao-self-contained
  arquivo: History-higiene-distribuicao-self-contained/09-Docs-higiene-distribuicao-self-contained/docs-report.md
  sessao_id: a034f978-7eb5-4fd6-8cbe-95ac4d4297aa
  data: "2026-06-02T20:00:00"
  hash_input: 961ce2a0c519c54594b224e7f353fbdf722f037f1146f4dd026ae162ecc811ff
hash_content: 961ce2a0c519c54594b224e7f353fbdf722f037f1146f4dd026ae162ecc811ff
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v5.3.0", "higiene-distribuicao-self-contained", "docs", "f9"]
---

- Docs-snapshot defasado (faceta F9 em escala de documentacao): promover/escrever docs no MEIO da implementacao captura uma metrica intermediaria que o restante do passe torna obsoleta -- por exemplo, citar a contagem de testes de um bloco intermediario em vez da contagem final da release. Consequencia: o relatorio de docs fica atras da SSOT do estado final (mesma familia do F9 de decisao/ref/estado atras da SSOT). Alternativa: alinhar os numeros do relatorio ao estado FINAL da release antes de fechar a fase, ou regenerar o snapshot apos o ultimo bloco; um gate de fidelidade pode comparar a metrica citada com a metrica final.
  - Consequencia: leitor confia num numero intermediario; auditoria precisa reconciliar manualmente.
  - Alternativa: gravar metricas-de-release somente do estado final; gate de fidelidade que compara citado vs final.
  - Evidencia: Pipeline A+ v5.3.0 -- DESV-09-CONTAGEM (docs-report citou 1011/28/87.11 por cento de um bloco intermediario vs final 1034/31/87.64 por cento; os docs de PRODUTO ja exibiam a final).
  - Ultima confirmacao: 2026-06-02

---
id: 8e678657-8b28-4420-ac8f-602eb997f9e6
tipo: antipattern
origem:
  projeto: camarada
  arquivo: camarada_engine/engine/liaison_bridge.py
  sessao_id: e9bb3fab-1557-479b-944c-68031db324d1
  data: "2026-06-09T13:00:00Z"
  hash_input: b90538cf3591dadb65e14032333048e0a101ecd9d247ed78dc8ad4f4c129a3d6
hash_content: b90538cf3591dadb65e14032333048e0a101ecd9d247ed78dc8ad4f4c129a3d6
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["camarada", "v1.0.0", "agente-ia", "seguranca", "assert-vs-raise", "retrospective"]
---

- Invariante de seguranca via assert (removivel sob python -O): codificar um gate de defesa-em-profundidade como assert faz a protecao SUMIR do bytecode quando o codigo roda otimizado (a flag -O remove asserts), dando falsa sensacao de seguranca. Consequencia: a invariante documentada fica sem dente em producao otimizada (ex.: a invariante zero-auto-spawn da ponte gap para A+). Alternativa: raise explicito com tipo de excecao nomeado mais um teste que adultera a condicao (constroi o estado proibido) e prova que o bloqueio levanta, caso que um assert removido sob -O deixaria passar.
  - Consequencia: gate de seguranca silenciosamente ausente sob -O; achado bandit B101.
  - Alternativa: trocar o assert por um if da condicao proibida que levanta RuntimeError nomeado, com teste de regressao que adultera a condicao.
  - Evidencia: Camarada v1.0.0 -- liaison_bridge (VULN-002/STAFF-001; assert auto_spawn trocado por raise; B101 eliminado; cobertura do modulo 100 por cento).
  - Ultima confirmacao: 2026-06-09

---
id: e7367e39-d0d5-4882-96f7-b486ab554e80
tipo: antipattern
origem:
  projeto: slides
  arquivo: History-slides/12-Retrospective-slides/retrospective-slides.md
  sessao_id: b19d0f32-1831-42c3-997a-05e7a0b57327
  data: "2026-06-26T00:00:00"
  hash_input: 292cc896bf0ab99f0c4b260ce665f4d416f3322d8ad062455eea2e656512d37c
hash_content: 2ce614f22f5c3d62ce86d11b0a39edcd62cc641b86e2edf02d8f3e31d3168b1e
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["slides", "v1.0.0", "agente-ia", "telemetria", "observability", "retrospective"]
---

- **Fonte-da-verdade dupla de flag de telemetria persistido**: quando o valor visto pelo humano/gate e computado por OR (ex.: o orquestrador computa adversarial = log OR contents e alimenta o Gate #1) mas a copia PERSISTIDA (state.json via provenance) e derivada de UMA so origem (authoring deriva so de contents), o diagnostico machine-readable pode SUBNOTIFICAR sem que o caminho humano erre. Robustez de observabilidade, nao falha de seguranca.
  - Consequencia: telemetria persistida subnotifica uma deteccao real; auditoria machine-readable diverge do que o humano viu no gate.
  - Alternativa: propagar o valor OR'd para a copia persistida ANTES de _persist_state (fix ~1 linha); single-source-of-truth do flag.
  - Evidencia: Slides v1.0.0 -- GAP-NEW-003 (orchestrator.py:130 vs authoring.py:107); #08 ponto critico 4 / #10.
  - Ultima confirmacao: 2026-06-26

---
id: e039d4f3-00c9-4c2e-ba77-ce7603ac74d6
tipo: antipattern
origem:
  projeto: Videos Agent
  arquivo: relatorio-staff-videos-agent.md
  sessao_id: 643ed839-7c3d-475a-b2f1-bf2b466ad6fb
  data: 2026-06-26
  hash_input: 25f95943047bb578fac8034fb33522fe22cbfd54cc88125991fe0f29572203c5
hash_content: 25f95943047bb578fac8034fb33522fe22cbfd54cc88125991fe0f29572203c5
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["videos-agent", "staff-review", "08-staff", "seguranca", "wiring"]
---

- **Controle de seguranca implementado e unit-testado porem nunca cabeado no runtime**: definir uma guarda (verify_all de checksum RS-005; bloquear_rede de egress RS-003) com teste de unidade verde mas sem nenhum call-site no fluxo real (pipeline/entrypoint) cria falsa sensacao de protecao -- o gate fica inerte e um binario adulterado ou egress passaria. Consequencia: VULN-001 (media) no #06 e SCAN-03/SEC-01 no #08 -- mesma classe repetida 2x. Alternativa: todo controle precisa de um teste que prove a INVOCACAO no caminho real, nao so a funcao isolada; cabear num entrypoint guardado separado do core injetavel.
  - Evidencia: Videos Agent #08-Staff -- STAFF-001 (verify_all + bloquear_rede cabeados em __main__.executar; 103 testes verdes)
  - Ultima confirmacao: 2026-06-26

---
id: e8ac3a29-b06e-465f-b402-6348c43342ed
tipo: antipattern
origem:
  projeto: engine-v620
  arquivo: History-engine-v620/06-Review-engine-v620/staff-review-engine-v620.md
  sessao_id: 18a72db6-2dfe-5eff-b70b-d33f4e61afce
  data: "2026-07-03T22:36:00"
  hash_input: 1755810b65cb409b0d746583ef1883f6717d312ebb9b5a095682422a9a622e2c
hash_content: 0761dede913d35ed15c1481db910d53297e8ea7d558a350d9797db069be1364e
relevance_score: 0.7
quarantine: false
verificado_em: null
context_tags: ["pipeline-a-plus", "v6.2.0", "engine-v620", "ferramenta-interna-agente", "retrospective"]
---

- **Gate report-only sobre metrica CUMULATIVA sem criterio de flip registrado (Pipeline A+ v6.2.0)**: quando um gate de SLO nasce report-only por necessidade MEDIDA (historico real violaria a CI para sempre), a decisao certa de hoje vira decorativo permanente se faltarem DOIS registros no dia do nascimento: (1) janela de medicao (um agregador cumulativo all-time nunca converge — failure-rate historico de 26.11 por cento jamais desce abaixo de um SLO de 2 por cento por melhora futura, por construcao matematica); (2) criterio objetivo de flip-to-enforcing (ex.: N ciclos com a janela recente dentro do SLO apos isolar a poluicao da metrica). Mitigacao parcial que NAO substitui o flip: teste negativo permanente sobre fixture sintetica (o alarme morde na CI) + report-only que IMPRIME a violacao a cada execucao em vez de silenciar. Evidencia: engine-v620 MB-4/OBS-REV-06 — slo_report sem flag de janela; gate 8/8 report-only sem criterio de virada; achado novo da review, roteado com dono e ciclo-alvo.
