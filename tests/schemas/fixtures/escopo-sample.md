---
slug: "sample-escopo"
nome_projeto: "Sample Project For Tests"
mvp:
  - "feature-cadastro"
  - "feature-login"
funcionalidades_completas:
  - nome: "Cadastro de usuário"
    prioridade: "P0"
    descricao: "Permite que usuários se cadastrem via email/senha."
    fluxo:
      - "Usuário acessa /cadastro"
      - "Preenche email + senha"
      - "Recebe email de confirmação"
    validacoes:
      - "email único no banco"
      - "senha forte (8+ chars)"
    regras_negocio:
      - "primeiro usuário é admin"
  - nome: "Login"
    prioridade: "P0"
    descricao: "Login com email/senha + JWT."
    fluxo: []
    validacoes: []
    regras_negocio: []
  - nome: "Recuperação de senha"
    prioridade: "P1"
    descricao: "Reset via email com token de uso único."
    fluxo: []
    validacoes: []
    regras_negocio: []
  - nome: "Dashboard"
    prioridade: "P1"
    descricao: "Página inicial após login com métricas básicas."
    fluxo: []
    validacoes: []
    regras_negocio: []
  - nome: "Exportar dados"
    prioridade: "P2"
    descricao: "Exportação CSV/JSON dos dados do usuário."
    fluxo: []
    validacoes: []
    regras_negocio: []
tamanho_classificado: "MEDIUM"
perguntas_pendentes:
  - "Vamos suportar SSO Google no MVP?"
decisoes_aprovadas:
  - "Stack: FastAPI + Postgres + React"
  - "MVP foca em cadastro+login+dashboard"
created_at: "2026-04-26T00:00:00"
---

# Escopo — Sample Project

Corpo Markdown opaco.
