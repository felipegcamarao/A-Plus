# exemplo-projeto-docs — v1.0.0

> Gerado por `#12-Docs-Agent` (Pipeline A+ v4.4.0 — ADR-029). Última atualização:
> 2026-05-27 13:11 UTC.

Fixture canonica do Bloco 07 — projeto fictício para validar #12-Docs-Agent (F44-05 / ADR-029).

---

## Visão Geral

Este projeto entrega capacidades canônicas conforme registrado em:

- `context-exemplo-projeto-docs.md` — passaporte do projeto (Fase 0 — `#00-Brief`)
- `escopo-exemplo-projeto-docs.md` — escopo congelado (Fase 1 — `#01-Brainstorm`)
- `threat-model-exemplo-projeto-docs.md` — modelo de ameaças (Fase 2 — `#02-Threat`)
- `plano-implementacao-exemplo-projeto-docs/` — suíte de sub-planos (Fase 3 — `#03-Plan`)
- `implementation-log.md` — log de execução (Fase 4 — `#04-Executor`)

Para uma visão completa do fluxo de trabalho, consulte o `MANUAL-OPERACIONAL`
da Pipeline A+ (`./MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md`).

### Diferenças vs versões anteriores

Consulte o `CHANGELOG.md` (formato Keep-a-Changelog v1.1.0) para o histórico
completo de versões e mudanças. ADRs (Architecture Decision Records)
referenciados via wikilink `[[ADR-XXX]]` permanecem como fonte canônica
imutável — este README NUNCA edita o conteúdo de `ADRs/` (cláusula RS-PA-010).

---

## Setup

### Pré-requisitos

- Python 3.11+ (recomendado 3.12)
- Dependências documentadas em `requirements.txt` ou `pyproject.toml`
- Variáveis de ambiente seguindo `.env.example` (NUNCA versionar `.env` real)

### Instalação

```bash
# Clone o repositório e entre na pasta
git clone <repo-url>
cd exemplo-projeto-docs

# Crie virtualenv e instale dependências
python -m venv .venv
.venv/Scripts/activate  # Windows / use source .venv/bin/activate em Unix
pip install -r requirements.txt
```

### Execução básica

Consulte `implementation-log.md` para o passo-a-passo executável validado
durante o desenvolvimento. Comandos canônicos vivem em `docs/` (quando
aplicável). Em caso de dúvida, leia o último relatório de Staff Review.

---

## Arquitetura

O projeto segue os ADRs canonizados em `ADRs/` (READ-ONLY para este agente).
Diagramas Mermaid em `docs/architecture.mmd` ilustram componentes principais e
fluxos canônicos.

Decisões arquiteturais relevantes:

- Validação de schemas via Pydantic v2 com `extra='forbid'` LITERAL (R-08)
- Observabilidade estruturada via `safelog.jsonl` (ADR-006)
- Handoffs validáveis pre-write via `_validate_handoff.validate_artifact` (ADR-018)
- Hosting canônico: Railway (Supabase + Vercel banidos para projetos do operador)

Para detalhes técnicos, consulte os ADRs referenciados:
- `[[ADR-001]]`..`[[ADR-NNN]]` no diretório `ADRs/` (não modificáveis por #12-Docs).

---

## Overview (English)

This project delivers canonical capabilities tracked via the Pipeline A+
artifacts (context, scope, threat-model, plan, implementation-log). All
architecture decisions live in `ADRs/` as Architecture Decision Records.
The Mermaid diagrams under `docs/` show component layout and main flows.

Setup: clone, create virtualenv (Python 3.11+), install dependencies, then
follow `implementation-log.md` for executable steps. Hosting target is
Railway (canonical convention).

For contributing guidelines, see `CONTRIBUTING.md` (when present). Bug
reports should reference the relevant `[[ADR-XXX]]` wikilink whenever a
decision needs revisiting.

---

## Licença / License

Consulte `LICENSE` no diretório raiz (quando aplicável).
