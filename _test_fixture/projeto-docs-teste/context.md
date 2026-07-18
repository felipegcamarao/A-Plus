# Context — exemplo-projeto-docs (fixture canônica do Bloco 07)

> **Passaporte do projeto** — Fase 0 (`#00-Brief-Agent`). Pipeline A+ v4.4.0.
> Esta fixture é consumida pelo smoke real GR-44-08 do Bloco 07 (sub-plano
> `07-agente-docs.md` passo 7.7).

## Identidade

- **project_slug:** exemplo-projeto-docs
- **versão alvo:** 1.0.0
- **stack canônica:** Python 3.12+ / Pydantic v2 / Railway (host) / Postgres 16
- **owner:** Operador (equipe do harness)
- **modo Pipeline:** Brownfield (extensão sobre código existente)
- **harness primário:** Claude Code CLI (ADR-021)

## Descrição

Projeto fictício servindo de fixture canônica para validar `#12-Docs-Agent`
(F44-05 / ADR-029). Replica padrão de projeto-cliente real generico: 3 features
canônicas (F-01 multi-vendor onboarding / F-02 cadência scripts / F-03 daily
focus dashboard), backend Railway-hosted, frontend Next.js (não testado nesta
fixture — apenas docs do produto).

## Critérios de aceite (Fase 0)

- README.md gerado pelo `#12-Docs-Agent` tem ≥80 linhas.
- CHANGELOG.md segue Keep-a-Changelog v1.1.0 com 6 sub-headings canônicos.
- ≥1 diagrama Mermaid embutido em `docs/architecture.mmd`.
- Wikilinks `[[ADR-XXX]]` referenciam ADRs canônicos (sem editar `ADRs/`).
- Zero escritas em `ADRs/` (cláusula RS-PA-010).

## Não-objetivos (out-of-scope)

- Multi-idioma extra (es/fr/de/etc.) — apenas pt-BR + Overview EN básico.
- Edição de `ADRs/` — READ-ONLY estrito (cláusula §13.10 do escopo Pipeline).
- Geração de docs do PROCESSO (Pipeline self) — apenas docs do PRODUTO.
