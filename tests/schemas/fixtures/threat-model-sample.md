---
slug: "sample-threat-model"
escopo_resumo: "API REST com cadastro/login/dashboard, Postgres como persistência, deploy em VPS Linux. Frontend React separado consumindo via JWT. Stack pequena, 1-2 usuários simultâneos previstos no MVP. Sem integrações externas além de envio de email transacional."
assets_protegidos:
  - "Tabela users (PII: email, hash senha)"
  - "Token JWT (sessão ativa)"
  - "Logs de auditoria"
atores:
  - "Usuário comum"
  - "Admin"
  - "Atacante externo (não autenticado)"
threats:
  - id: "AT-01"
    nome: "Bruteforce de senha"
    stride: "S"
    descricao: "Atacante tenta múltiplas combinações no endpoint /login."
    dread_3: 8
    dread_5: 32
  - id: "AT-02"
    nome: "Token JWT com chave fraca"
    stride: "T"
    descricao: "Chave HMAC fraca permite forjar tokens."
    dread_3: 9
    dread_5: 41
  - id: "AT-03"
    nome: "SQL Injection em campos de busca"
    stride: "T"
    descricao: "Endpoints que aceitam search params podem ser vulneráveis se usarem string formatting em queries."
    dread_3: 7
    dread_5: 28
  - id: "AT-04"
    nome: "Logs com PII"
    stride: "I"
    descricao: "Logs de erro podem incluir email/senha em payloads."
    dread_3: 6
    dread_5: 22
  - id: "AT-05"
    nome: "Repúdio sem audit trail"
    stride: "R"
    descricao: "Ações administrativas sem log estruturado impossibilitam atribuição."
    dread_3: 5
    dread_5: 18
  - id: "AT-06"
    nome: "Cookie de sessão sem flag Secure"
    stride: "I"
    descricao: "Sessão pode vazar via HTTP plain."
    dread_3: 7
    dread_5: 25
  - id: "AT-07"
    nome: "Endpoint admin acessível sem auth"
    stride: "E"
    descricao: "Privilege escalation por endpoint administrativo público."
    dread_3: 9
    dread_5: 40
  - id: "AT-08"
    nome: "Rate limiting ausente"
    stride: "D"
    descricao: "Endpoints sem rate limit podem ser usados em DoS aplicativo."
    dread_3: 6
    dread_5: 20
  - id: "AT-09"
    nome: "Backup de DB exposto em S3 público"
    stride: "I"
    descricao: "Bucket de backup mal configurado expõe dump completo da base."
    dread_3: 9
    dread_5: 42
  - id: "AT-10"
    nome: "Dependência abandonada com CVE"
    stride: "T"
    descricao: "Lib auxiliar com vuln conhecida e sem patch upstream."
    dread_3: 6
    dread_5: 24
requisitos_seguranca:
  - id: "RS-001"
    descricao: "Rate limit em /login (5 tentativas/15min/IP)"
    severity: "critico"
    criterio_aceitacao: "429 retornado após 5 tentativas falhadas no mesmo IP em 15 min"
    pertinencia: "auth"
    vinculado_a: ["AT-01", "AT-08"]
  - id: "RS-002"
    descricao: "JWT com chave aleatória 256 bits via secret manager"
    severity: "critico"
    criterio_aceitacao: "JWT_SECRET vem do env, mínimo 32 bytes"
    pertinencia: "crypto"
    vinculado_a: ["AT-02"]
  - id: "RS-003"
    descricao: "ORM/query parametrizada — proibido string formatting em SQL"
    severity: "critico"
    criterio_aceitacao: "Code review bloqueia PR com .format/f-string em queries"
    pertinencia: "validation"
    vinculado_a: ["AT-03"]
  - id: "RS-004"
    descricao: "Logger redact de PII"
    severity: "medio"
    criterio_aceitacao: "Sanitizer rejeita keys [email, senha, token, cpf]"
    pertinencia: "logging"
    vinculado_a: ["AT-04"]
  - id: "RS-006"
    descricao: "Audit log para ações admin"
    severity: "medio"
    criterio_aceitacao: "Tabela audit_log preenchida em DELETE/UPDATE administrativo"
    pertinencia: "logging"
    vinculado_a: ["AT-05"]
  - id: "RS-012"
    descricao: "Cookie de sessão com Secure + HttpOnly + SameSite=Lax"
    severity: "medio"
    criterio_aceitacao: "Set-Cookie inclui as 3 flags em todas as rotas"
    pertinencia: "auth"
    vinculado_a: ["AT-06"]
  - id: "RS-017"
    descricao: "Endpoints administrativos protegidos por role check"
    severity: "critico"
    criterio_aceitacao: "Decorador @require_role('admin') em 100% dos endpoints /admin/*"
    pertinencia: "auth"
    vinculado_a: ["AT-07"]
  - id: "RS-019"
    descricao: "Backup S3 bucket privado + KMS"
    severity: "critico"
    criterio_aceitacao: "Bucket policy nega public-read; objetos cifrados com KMS"
    pertinencia: "crypto"
    vinculado_a: ["AT-09"]
  - id: "RS-022"
    descricao: "pip-audit em CI; bloqueio em CVEs HIGH"
    severity: "medio"
    criterio_aceitacao: "Pipeline falha em pip-audit --strict"
    pertinencia: "validation"
    vinculado_a: ["AT-10"]
aprovado: true
created_at: "2026-04-26T00:00:00"
---

# Threat Model — Sample Project

Corpo Markdown opaco.
