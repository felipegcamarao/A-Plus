---
nome_projeto: "Sample Project For Tests"
slug: "sample-project"
caminho_projeto: "__FIXTURE_TMP__"
tipo_projeto: "FerramentaInterna"
restricoes:
  - "R-01 — exemplo de restrição"
stack_obrigatoria:
  - camada: "linguagem"
    tecnologia: "Python"
    versao: "3.11"
    justificativa: "Padrão do workspace"
integracoes_obrigatorias: []
requisitos_seguranca:
  - id: "RS-007"
    descricao: "Allowlist proibida (.env, *.key)"
    severity: "critico"
    criterio_aceitacao: "Helpers nunca leem .env diretamente"
    pertinencia: "transversal"
artefatos:
  escopo: "escopo-sample-project.md"
  plano: "plano-implementacao-sample-project/00-INDEX.md"
pipeline_position:
  fase_atual: 4
  fase_concluidas: [0, 1, 2, 3]
  proxima_fase: 5
run_id: "11111111-2222-3333-4444-<REDACTED-TELEFONE_BR>"
schema_version: "3.1.0"
adrs: ["ADR-001", "ADR-004"]
created_at: "2026-04-26T00:00:00"
updated_at: null
---

# Sample Context

Corpo Markdown opaco — não validado pelo schema.
