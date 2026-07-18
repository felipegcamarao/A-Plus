---
ordere: 1
ordem: 1
bloco_tematico: "Setup + Autenticação"
manifesto_path: "./00-INDEX.md"
pre_requisitos: []
passos_cobertos: "1.1–1.3"
estimativa: "1 semana"
versao_alvo: "v1.0.0"
objetivo_bloco: "Preparar infraestrutura inicial (Postgres, FastAPI, JWT) com endpoints de cadastro/login funcionais e testados em ambiente local."
contexto_minimo:
  stack: "FastAPI + Postgres + JWT"
  rs_relevantes: ["RS-001", "RS-002"]
passos:
  - numero: "1.1"
    titulo: "Setup do projeto FastAPI"
    executado_por: "implementation-executor (#04)"
    tempo_estimado: "2h"
    dependencias: []
    objetivo: "Inicializar projeto Python com FastAPI, SQLAlchemy, Alembic e estrutura de pastas canônica."
    modo_execucao: "Execução direta"
    tarefas:
      - "Criar pyproject.toml"
      - "Estruturar app/, tests/, migrations/"
    arquivos:
      - "pyproject.toml"
      - "app/__init__.py"
    criterio_conclusao:
      - "uvicorn app.main:app sobe sem erro"
      - "pytest -v passa em 0 testes (suite vazia válida)"
    testes_necessarios:
      - "smoke startup"
  - numero: "1.2"
    titulo: "Modelo User + JWT"
    executado_por: "implementation-executor (#04)"
    tempo_estimado: "4h"
    dependencias: ["1.1"]
    objetivo: "Implementar tabela users + endpoint /register + emissão de JWT no /login."
    modo_execucao: "Execução direta"
    tarefas:
      - "Migration users"
      - "Endpoint /register com hash de senha"
      - "Endpoint /login retornando JWT"
    arquivos:
      - "app/models/user.py"
      - "app/api/auth.py"
    criterio_conclusao:
      - "POST /register cria usuário"
      - "POST /login retorna JWT válido"
    testes_necessarios:
      - "test_register_creates_user"
      - "test_login_returns_jwt"
  - numero: "1.3"
    titulo: "Middleware de auth + endpoint /me"
    executado_por: "implementation-executor (#04)"
    tempo_estimado: "3h"
    dependencias: ["1.2"]
    objetivo: "Adicionar middleware que valida JWT e expõe endpoint /me retornando usuário corrente."
    modo_execucao: "Execução direta"
    tarefas:
      - "Middleware decode JWT"
      - "Endpoint /me protegido"
    arquivos:
      - "app/middleware/auth.py"
      - "app/api/me.py"
    criterio_conclusao:
      - "GET /me sem JWT retorna 401"
      - "GET /me com JWT válido retorna user"
    testes_necessarios:
      - "test_me_requires_jwt"
      - "test_me_returns_current_user"
criterio_conclusao_bloco:
  - "3 endpoints (/register, /login, /me) operacionais"
  - "Coverage ≥ 80% em app/api/auth.py"
handoff_proximo: "Bloco 2 — Endpoints de Negócio inicia após coverage validado"
---

# Sub-plano — Setup + Autenticação
