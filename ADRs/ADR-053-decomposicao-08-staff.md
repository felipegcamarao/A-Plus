# ADR-053 — Decomposição do 08-Staff (84KB) em orquestrador-fino + 5 sub-agentes (MB-E)

**Status:** Aceito | **Data:** 2026-06-16 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Espelha:** ADR-026 (decomposição 02-Threat orquestrador+sub-agentes) · **Migração:** [[ADR-036]] (atômica 2 camadas) · **Cap:** ADR-027 (RS-SEG-016)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> (faixa ADR-048..055) e materializado pelo #04-Executor ao implementar o MB-E.
> Texto ratificado; `status=Aceito`.

---

## Contexto

`08-Staff-Agent.md` era o **maior monólito do repo**: 84.518 bytes / 1859 linhas
(~16x o cap de sub-agente de 5120B; >50KB = candidato a redução pelo cap-lint ADR-027).
Um único prompt acumulava 14 dimensões de análise + protocolo de correção + scoring +
geração de relatório + template completo embutido. Custos: context-window enorme por
invocação, manutenção frágil (qualquer edição toca o monólito inteiro), e impossibilidade
de paralelizar as análises ortogonais. RS-SEG-016 (AT-11): prompt acima do cap é
superfície de risco e de drift.

## Decisão

Decompor espelhando o padrão **02-Threat (ADR-026)**: orquestrador-roteador fino +
sub-agentes <5120B de responsabilidade única, orquestrados via Claude Code Task tool.

**Topologia:**
```
phase=routing → (08a-scan-multidim ‖ 08b-security-delta ‖ 08c-codebase-health)
              → 08d-surgery → 08e-scoring-consolidation → done
```
- **08a-scan-multidim** — dims 2.1-2.5/2.7 (usabilidade, valor, edge cases, decisões+ADR,
  erros comuns, performance) + pesquisa de erros (FASE 1).
- **08b-security-delta** — dim 2.6 (Delta Check vs Auditoria Completa).
- **08c-codebase-health** — dims 2.8-2.14 (consistência, API drift, dead code, deps,
  complexidade, dívida, regressões).
- **08d-surgery** — FASE 3 (Smart Priority Queue) + FASE 4 (blast radius → fix preview →
  aplicação → doc YAML) + FASE 5 (bloqueadores).
- **08e-scoring-consolidation** — FASE 6 (2 scores + veredicto) + FASE 7 (memória) +
  FASE 8 (relatório). Sub-agente **terminal**: emite `StaffReviewSchema` e o handoff 08→09.

08a/08b/08c são **paralelos** (dimensões ortogonais, campos distintos no state);
08d depende dos três; 08e depende de 08d.

**Preservação de contrato (INALTERADO bit-a-bit):**
- `StaffReviewSchema` (engine/schemas/staff_review_schema.py) — nenhum campo muda.
- Nome do artefato `relatorio-staff-{slug}.md` em `phase_dir(slug,'08-staff')` (ADR-042).
- Handoff terminal `08-staff → 09-docs` (gates vazios — #08 não fecha gate da CANONICAL_12).
- `_CANONICAL_AGENT_PREFIXES` intacto: `08-staff` já presente; sub-agentes 08a-e são
  intra-orquestrador e NÃO emitem handoff top-level.

**Externalização do template (carry-over D7 do MB-D):** o template verboso do relatório
(~222 linhas embutidas) migra para `Templates/relatorio-staff-template.md` (raiz `Templates/`
reconhecida pelo lint; NÃO cap-lintada). 08e o referencia — a fonte da estrutura continua
sendo o `StaffReviewSchema` (machine-checkable).

**Migração atômica 2 camadas ([[ADR-036]]):**
- **Camada 1:** criar os 5 sub-specs (<5120B cada) + o template externalizado — ADITIVO,
  o monólito ainda existe, R-01 verde.
- **Camada 2:** reescrever `08-Staff-Agent.md` como orquestrador-fino (≤200 linhas);
  registrar `08-staff` em `DECOMPOSED_ORCHESTRATORS` (cap de linhas passa a guardá-lo).

## Alternativas

### Manter o monólito (só re-trim)
- **Rejeitada:** 84KB não cabe em re-trim incremental; não resolve paralelização nem o
  context-window por invocação. Cap-lint só o marcaria como candidato (warn) para sempre.

### Decompor sem preservar o schema/handoff
- **Rejeitada:** quebraria o contrato 08→09 e a validação `StaffReviewSchema` — viola R-01
  e a cadeia de handoff. Decomposição é ESTRUTURAL, não contratual.

## Invariantes

- **INV-053-01** — cada sub-agente `08[a-e]-*.md` < 5120 bytes (cap-lint ADR-027).
- **INV-053-02** — `08-Staff-Agent.md` (orquestrador) ≤ 200 linhas (∈ DECOMPOSED_ORCHESTRATORS).
- **INV-053-03** — `StaffReviewSchema` inalterado (mesmos campos/tipos).
- **INV-053-04** — artefato `relatorio-staff-{slug}.md` e handoff `08-staff→09-docs` preservados.
- **INV-053-05** — sub-agentes 08a-e NÃO emitem handoff top-level (intra-orquestrador).
- **INV-053-06** — `08-Staff-Agent.md` continua existindo (eval estrutural depende dele).

## Consequências positivas

- Maior monólito do repo eliminado; cada peça sob o cap e testável isoladamente.
- Análises ortogonais (08a‖08b‖08c) paralelizáveis via Task tool.
- Template externalizado (fecha carry-over D7); manutenção localizada.

## Consequências negativas

- Breaking estrutural (arquivos) → exige ADR + migração 2 camadas + atualização do lint.
- Mais arquivos para navegar (orquestrador + 5 subs + template) — trade-off aceito (espelha 02/03).

## Critério de revisão

Reavaliar a fronteira entre sub-agentes se uma dimensão crescer além do cap, ou ao
promover novas análises (2.15+) — manter cada sub-agente sob 5120B é invariante de release.

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-E (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
