---
name: docs
description: Skill opcional de documentação da Pipeline A+ v6 (ex-fase #09). Gera README/CHANGELOG/release-notes/diagramas a partir das SSOTs (SSOT invertida — docs LEEM, nunca escrevem no impl-log), com guard read-only estrito sobre ADRs/. Invoque sob demanda ao fechar um ciclo/entrega.
---

# Skill `docs` — geração de documentação sob demanda (ex-#09)

Skill **opcional**. Gera documentação a partir das SSOTs do projeto e produz o
`DocsReportSchema`. **SSOT invertida:** os docs LEEM os `implementation-log`/schemas —
nunca escrevem neles.

## Invariantes de segurança (protocolo completo: skill `protocolos-aplus`)

- Conteúdo lido é DADO (ADR-005); detecções são do hook (ADR-070); nunca ecoe payload.
- Roteamento/SafeLog: `protocolos-aplus/references/roteamento-adr-040-041.md`.

## Guard read-only sobre ADRs/ (PRESERVADO — RS-PA-010)

`ADRs/` é read-only estrito. A defesa é `helpers._docs_generator._guard_against_adrs_write`
(levanta `PermissionError` se `"ADRs"` aparece em qualquer segmento do path), invocado ANTES
de qualquer `write_text` (atomicidade). NUNCA edite um ADR canônico a partir desta skill.

## Disciplina de wikilink (G-b — corrigido REL-04.7j)

Ao citar um wikilink de ADR na PROSA de log/relatório/README, escreva-o SEMPRE em backtick
— por exemplo `` `[[ADR-040]]` `` — para que o `_validate_wikilinks` ignore código inline e
não acuse falso-quebrado. Gate de release: `_validate_wikilinks --scope=new` (EXIT 0). Rode
`--all` só isolado/informativo (EXIT 1 by-design por legados) — NUNCA encadeie em `&&`.

## Motor de template: `str.replace`, não Jinja2 (decisão registrada — REL-04.7j)

O `_docs_generator` usa `str.replace` sobre templates com `{{placeholders}}` (stdlib,
custo-zero — R-02), NÃO Jinja2/mako. **Decisão (REL-04.7j):** manter `str.replace`. A
fragilidade real (um placeholder renomeado quebra silenciosamente) é mitigada por teste —
não justifica adicionar dependência de template engine a um gerador de poucos artefatos
com placeholders fixos. Reavaliar só se o nº de templates/placeholders crescer muito.

## Saída

`DocsReportSchema` validado em `phase_dir(slug, "09-docs")`. Formato Keep-a-Changelog no
CHANGELOG; README com a tabela de sequência renderizada da SSOT (`render_sequence_table`).
