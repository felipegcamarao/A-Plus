---
slug: "sample-plan"
tamanho_projeto: "MEDIUM"
total_milestone_blocks: 2
total_passos: 6
resumo_executivo: "Implementar API REST com autenticação JWT, persistência Postgres e deploy em VPS. Bloco 1 cobre setup de infraestrutura e auth; Bloco 2 cobre endpoints de negócio + observabilidade. Estimativa total: 3 semanas."
status_inputs:
  context: "ok"
  escopo: "ok"
  threat_model: "ok"
restricoes:
  - "R-01 — não pode quebrar API v1 já em produção"
stack_consolidada:
  - camada: "backend"
    tecnologia: "FastAPI"
    versao: "0.110"
    justificativa: "Pydantic nativo + async + OpenAPI"
adrs:
  - id: "ADR-001"
    titulo: "Pydantic v2 como fonte de validação"
    data: "2026-04-01"
    status: "Aceito"
    contexto: "Schemas precisam ser executáveis e self-documenting."
    decisao: "Adotar Pydantic v2 com extra='forbid'."
    alternativas:
      - {nome: "JSON Schema puro", motivo_rejeicao: "Sem inferência de tipo Python"}
    consequencias_positivas:
      - "Drift detectado em runtime"
    consequencias_negativas:
      - "Curva de aprendizado para mantenedor sem familiaridade"
    criterio_revisao: "Reavaliar se hot path consumir > 5ms por validação."
modelo_dados: "UserSchema (Pydantic) + tabela users (Postgres)"
ordem_execucao:
  - ordem: 1
    sub_plano_path: "01-setup-auth.md"
    bloco_tematico: "Setup + Autenticação"
    versao_alvo: "v1.0.0"
    passos_count: 3
    pre_requisitos: []
    estimativa: "1 semana"
  - ordem: 2
    sub_plano_path: "02-endpoints-business.md"
    bloco_tematico: "Endpoints de Negócio + Observabilidade"
    versao_alvo: "v1.0.0"
    passos_count: 3
    pre_requisitos: ["Bloco 1 ✅"]
    estimativa: "2 semanas"
mapeamento_rs:
  - rs_id: "RS-001"
    heranca: "Threat model"
    sub_plano: "01-setup-auth.md"
    passo: "1.2"
    criterio_resumido: "JWT com chave 256 bits"
created_at: "2026-04-26T00:00:00"
---

# Plano — Sample Project
