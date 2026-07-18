# Implementation Log — exemplo-projeto-docs

> SSOT canônico (`#04-Executor-Agent` write-only / `#12-Docs-Agent` read-only).
> Pipeline A+ v4.4.0 — cláusula RS-PA-010 derivada / mitigação R-08 escopo §9.

## v0.1.0 — Setup inicial (2026-04-15)

- Bootstrap Railway (Postgres 16 + cron service).
- Schema inicial: tabelas `vendor`, `daily_focus_entry`, `script_run`.
- Auth.js v5 instalado (Modo A — bridge endpoint TTL 30d).
- Migration 0001 com FORCE RLS em `vendor` e `daily_focus_entry`.

## v0.2.0 — F-01 Multi-vendor onboarding (2026-04-25)

- Endpoint `/api/vendor/invite` (magic link Auth.js).
- Workflow administrativo de aprovação manual via dashboard.
- 9 testes de RLS adicionados (quadruple-layer auth verificado).
- ADR-V7-026 canonizado (`exemplo_migrator` role com privilégios mínimos).

## v0.3.0 — F-02 Cadência de scripts (2026-05-05)

- Cron Railway às 09:00 BRT calcula `daily_focus_score` por vendor.
- Notificação por email via Resend (free tier).
- SafeLog entries com `agent_name="04-executor"` rastreáveis.

## v1.0.0 — F-03 Daily focus dashboard + release final (2026-05-20)

- Frontend Next.js publicado em `exemplo-fixture.up.railway.app`.
- Gráfico semanal renderizado com Recharts.
- Modal de interação expandido (UI básica).
- Migração 0011 FORCE RLS verificada em produção (Sentinel Audit ✅).
- ADR-V7-031 (DOMPurify Node Zod transform) canonizado.
- Pipeline A+ v4.4.0 #07-Staff aprovou entrega (score sênior 8.5/10).
