---
project_slug: exemplo-projeto-docs
audit_date: 2026-05-25
auditor: 06-Security-Auditor
status: green
findings_count: 10
critical_count: 1
high_count: 3
medium_count: 4
low_count: 2
---

# Security Audit Report — exemplo-projeto-docs v1.0.0

Fixture sintética cross-bloco — gerada para alimentar eval suites do `#11-Observability-Agent`
(Bloco 06) e do `#12-Docs-Agent` (Bloco 07). Replica padrão canônico de relatório do
`#06-Security-Auditor-Agent` com 10 findings (1 critical / 3 high / 4 medium / 2 low).

## Findings

### CVE-2025-FIXTURE-001 — Path traversal em endpoint /api/vendor/upload (CRITICAL)

- **Componente:** backend Next.js api routes
- **Severidade:** CRITICAL (CVSS 9.1)
- **Descrição:** parâmetro `filename` aceita `../../etc/passwd` sem sanitização.
- **Mitigação:** path.basename() + allowlist de extensões; deploy bloqueado até patch.

### CVE-2025-FIXTURE-002 — SQL injection em filtro de daily_focus (HIGH)

- **Componente:** Postgres query builder direto
- **Severidade:** HIGH (CVSS 8.4)
- **Mitigação:** uso de prepared statements via Drizzle ORM.

### CVE-2025-FIXTURE-003 — Sessão sem httpOnly cookie (HIGH)

- **Componente:** Auth.js v5 config
- **Mitigação:** httpOnly: true + sameSite: lax explicitamente.

### CVE-2025-FIXTURE-004 — Missing rate limit em /api/auth/bridge (HIGH)

- **Componente:** bridge endpoint Auth.js (RS-V7-009 derivado)
- **Mitigação:** middleware rate-limit 100 req/min/ip.

### CVE-2025-FIXTURE-005 — Logs em texto plano podem vazar PII (MEDIUM)

- **Componente:** logger structlog
- **Mitigação:** Sentry scrubEvent 9 SECRET_REGEX patterns (já implementado v0.3).

### CVE-2025-FIXTURE-006 — CSP header ausente em frontend (MEDIUM)

- **Componente:** Next.js middleware
- **Mitigação:** CSP default-src 'self' no next.config.js.

### CVE-2025-FIXTURE-007 — Refresh token sem rotação (MEDIUM)

- **Componente:** Auth.js v5 session config
- **Mitigação:** session.strategy='jwt' + rotação 30d.

### CVE-2025-FIXTURE-008 — Backup R2 sem encryption-at-rest (MEDIUM)

- **Componente:** Railway R2 bucket exemplo-v7-backups
- **Mitigação:** SSE-AES-256 + passphrase 32 bytes em RAILWAY_BACKUP_PASSPHRASE.

### CVE-2025-FIXTURE-009 — Dependência python-dotenv 1.0.1 com CVE-2026-28684 (LOW)

- **Componente:** dependências Python
- **Mitigação:** upgrade para python-dotenv 1.2.2.

### CVE-2025-FIXTURE-010 — Missing security.txt em raiz (LOW)

- **Componente:** repo público
- **Mitigação:** adicionar /.well-known/security.txt com contato a organizacao.

---

## Métricas

| Métrica | Valor |
|---|---|
| Total CVEs encontrados | 10 |
| CVEs críticos | 1 |
| CVEs com mitigação aplicada | 8 / 10 |
| pip-audit zero CVE em dependências críticas? | NÃO (1 LOW restante) |
| RLS forçado em tabelas sensíveis? | SIM (FORCE RLS 12 tabelas) |
| Sentinel scrubEvent ativo? | SIM (9 SECRET_REGEX) |

## SLO recomendado para observabilidade

- **Disponibilidade:** ≥ 99.5% mensal.
- **Latência p95 /api/*:** ≤ 500ms.
- **Erro rate /api/*:** ≤ 0.5%.
- **Tempo de detecção (MTTD):** ≤ 5 min via Sentry alerts.

> Este artefato é consumido pelo `#11-Observability-Agent` para popular dashboards
> Grafana + thresholds Prometheus alerting rules durante a Fase 6.5 do Pipeline A+ v4.4.0.
