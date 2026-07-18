# Escopo — exemplo-projeto-docs v1.0.0 (fixture canônica do Bloco 07)

> Escopo congelado — Fase 1 (`#01-Brainstorm-Agent`). Pipeline A+ v4.4.0.
> Fixture sintética para validar `#12-Docs-Agent` (F44-05 / ADR-029).

## Features canônicas

### F-01 — Multi-vendor onboarding

Permitir cadastro de múltiplos vendedores por conta-mãe a organizacao. Inclui:
- Convite por email (Auth.js v5 magic link).
- Aprovação manual via dashboard (workflow administrativo).
- RLS Postgres por `vendor_id` (FORCE RLS — quadruple-layer auth).

### F-02 — Cadência de scripts diária

Cron job Railway (não Vercel cron — proibido) executando às 09:00 BRT:
- Calcula `daily_focus_score` por vendedor.
- Envia notificação por email se score < threshold.
- Logs estruturados em `safelog.jsonl` (ADR-006).

### F-03 — Daily focus dashboard

Frontend Next.js (Railway hospedado) com:
- Gráfico semanal de `daily_focus_score`.
- Lista de tarefas pendentes por vendedor.
- Modal de interação expandido (UI/UX out-of-scope nesta fixture).

## Restrições invioláveis

- **R-01 (aditividade):** novas features adicionam à Pipeline; NÃO removem nem renomeiam.
- **R-02 (custo zero adicional):** sem SaaS pagos novos. Railway free tier.
- **R-07 (pt-BR + EN básico):** docs em pt-BR; Overview EN no README.
- **HOSTING:** Supabase + Vercel BANIDOS (cláusula a organizacao 2026-04-28). Railway canônico.

## Out-of-scope (rejeitados explicitamente)

- Multi-idioma extra (es/fr/de/ja/zh).
- Pagamentos (Stripe/PayPal) — diferido para v1.1.0.
- Mobile native (iOS/Android) — apenas web responsivo.
