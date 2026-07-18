# ADR-039 — Descarte híbrido DELETE-vs-ARCHIVE item-a-item; `.venv` DEFER-HUMAN — canonizado retroativamente em v5.2.1

**Status:** Aceito (canonizado retroativamente em v5.2.1) | **Data:** 2026-05-29 | **Pipeline:** A+ v5.0.0
**Refina / Replica:** [[ADR-034]] (taxonomia top-level — `History/` é o destino de ARCHIVE)
**Proveniência:** decisão v5.0.0 (2026-05-29), pointer em `memory/tech-decisions.md:22`. **Backfill Nygard físico** em v5.2.1 (fecha parte de GAP-NEW-096).

---

## Contexto

A reestruturação v5.0.0 precisava decidir o **destino de cada artefato legado**: apagar
(debris reproduzível) vs arquivar (valor histórico/auditoria). Uma regra única seria
ou destrutiva demais (perde histórico) ou conservadora demais (acumula debris). A
decisão foi registrada só como pointer.

---

## Decisão

Política de descarte **HÍBRIDA**, decidida **item-a-item**:

- **DELETE** para debris reproduzíveis/efêmeros (regeneráveis a partir do código/runtime).
- **ARCHIVE** (mover para `History/` — ver [[ADR-034]]) para artefatos com valor
  histórico/auditoria (releases, audits, retrospectives).
- Âncoras de ambiente (`.venv`) são **DEFER-HUMAN** — **nunca** apagadas automaticamente
  (decisão do <operador> / R-03).

---

## Alternativas

### Apagar tudo que não for código vivo
- **Rejeitada:** perde rastreabilidade histórica (releases/audits); o híbrido preserva
  o que tem valor de auditoria.

---

## Invariantes

- **INV-039-01** — DELETE só para debris **reproduzíveis/efêmeros**; tudo com valor de
  auditoria é ARCHIVE (`History/`).
- **INV-039-02** — `.venv` (e âncoras de ambiente análogas) são **DEFER-HUMAN** —
  nunca apagadas automaticamente (R-03 / decisão do <operador>).
- **INV-039-03** — `History/` (arquivamento top-level) é **isento** do gate
  zero-órfã/zero-poluição.

---

## Consequências positivas

- Histórico auditável preservado em `History/`; repo-core limpo dos debris
  reproduzíveis.

---

## Consequências negativas

- Exige **julgamento item-a-item** (não automatizável por regra única).

---

## Custo PD

- **Estimado:** parte da reestruturação v5.0.0 (triagem item-a-item dos legados).
- **Real (v5.0.0):** GR-50 9/9 PASS; `.venv` preservada (Python 3.12.10). Canonização
  Nygard retroativa em v5.2.1 = custo marginal. (Esta política guia o DELETE controlado
  dos debris de safelog no VULN-001 da v5.2.1 — backfill→validar→DELETE.)

---

## Rollback

1. Restaurar um artefato deletado a partir do git history (se versionado) ou regenerá-lo
   do runtime (debris reproduzível).
2. Mudar para "apagar tudo" (alternativa rejeitada) — perda de auditoria; registrado em
   `CHANGELOG.md`.

---

## Critério de revisão

Revisar se o volume de `History/` crescer a ponto de exigir política de
retenção/compactação.

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1. Decisão original: v5.0.0, 2026-05-29 (pointer em `memory/tech-decisions.md:22`).*
