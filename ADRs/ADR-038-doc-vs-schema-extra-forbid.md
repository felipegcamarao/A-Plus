# ADR-038 — Doc-vs-schema com `extra='forbid'` como SSOT; `PipelinePosition le=12`; templates alinhados — canonizado retroativamente em v5.2.1

**Status:** Aceito (canonizado retroativamente em v5.2.1) | **Data:** 2026-05-29 | **Pipeline:** A+ v5.0.0
**Refina / Replica:** [[ADR-035]] (renumeração linear — `PipelinePosition le=12` reflete a cauda 00..12); herda `extra='forbid'` de ADR-004 (Pydantic v2 — legado, sem arquivo físico)
**Proveniência:** decisão v5.0.0 (2026-05-29), pointer em `memory/tech-decisions.md:22`. **Backfill Nygard físico** em v5.2.1 (fecha parte de GAP-NEW-096).

---

## Contexto

Havia **drift** entre a documentação dos artefatos (o que cada `.md` deveria conter) e
os **schemas Pydantic** (o contrato executável). Esse drift gerava **bugs silenciosos**:
um campo no doc mas não no schema (ou vice-versa) passava despercebido. A decisão de
qual lado é a SSOT foi registrada só como pointer.

---

## Decisão

O **SCHEMA Pydantic** (`extra='forbid'` LITERAL — herdado de ADR-004) é a **SSOT do
contrato** de cada artefato; a **doc espelha o schema** (não o inverso).
`PipelinePosition` tem cap `le=12` (`12-retrospective` TERMINAL — ver [[ADR-035]]).
Os **Templates** são alinhados aos schemas — um campo extra no frontmatter =
`ValidationError` **imediato**, não bug latente.

---

## Alternativas

### Doc como SSOT + schema permissivo (`extra='allow'`)
- **Rejeitada:** `extra='allow'` deixa drift passar silenciosamente; `forbid`
  transforma drift em falha imediata (anti-bug-silencioso).

---

## Invariantes

- **INV-038-01** — O schema Pydantic (`extra='forbid'`) é a SSOT do contrato de cada
  artefato; a doc e os Templates **espelham** o schema.
- **INV-038-02** — `PipelinePosition` é capado em `le=12` (cauda 00..12,
  `12-retrospective` TERMINAL).
- **INV-038-03** — Campo extra no frontmatter ⇒ `ValidationError` imediato (drift =
  falha determinística, não latente).

---

## Consequências positivas

- Drift de schema vira **falha de validação determinística** (anti-bug-silencioso).

---

## Consequências negativas

- Qualquer campo novo exige tocar o schema **+** a doc em lockstep (rigor intencional).

---

## Custo PD

- **Estimado:** parte da reestruturação v5.0.0 (alinhamento doc/schema/templates +
  `le=12`).
- **Real (v5.0.0):** GR-50 9/9 PASS; `extra='forbid'` em todos os schemas de artefato
  (`StrictModel`). Canonização Nygard retroativa em v5.2.1 = custo marginal.

---

## Rollback

1. Mudar para `extra='allow'` (alternativa rejeitada — reabre o drift silencioso);
   registrado em `CHANGELOG.md`.
2. Não recomendado: a defesa anti-drift é o ponto do ADR.

---

## Critério de revisão

Revisar se um artefato precisar de **campos dinâmicos legítimos** (raro) — avaliar um
sub-modelo tipado em vez de relaxar para `extra='allow'`.

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1. Decisão original: v5.0.0, 2026-05-29 (pointer em `memory/tech-decisions.md:22`).*
