# ADR-011 — Validação executável pre-write: `validate_artifact` antes de TODA gravação de artefato

**Status:** Aceito (canonização retroativa) | **Decisão original:** pré-v5.0.0 (arquivada no reset de memória de 2026-05-29) | **Canonizado fisicamente:** 2026-07-01 (v5.5.0, REL-02.11)
**Contrato executável:** `engine/helpers/_validate_handoff.py` (`validate_artifact`)
**IDs associados:** RS-PA-001; estendido a 16/16 agentes por [[ADR-018]]

> Canonização retroativa (R-CANON, ciclo `governanca-v550`): decisão antiga já
> implementada, citada 17+ vezes nos prompts. Nenhum comportamento muda.

---

## Contexto

Artefatos de fase (context, escopo, threat-model, planos, logs, reports) são o
contrato entre agentes. Sem validação NO MOMENTO DA ESCRITA, um artefato malformado
só explode fases depois — no consumidor, com diagnóstico caro (drift F9).

## Decisão

**Nenhum artefato de fase é gravado sem passar por
`_validate_handoff.validate_artifact`** (schema Pydantic v2 correspondente,
`extra="forbid"` — R-08): validação PRE-WRITE, na fronteira, com erro imediato e
acionável no agente PRODUTOR. O helper é a SSOT de validação — agentes nunca
reimplementam validação inline.

## Invariantes (vivos hoje)

- **INV-011-01** — Artefato inválido NUNCA chega ao disco no trilho canônico.
- **INV-011-02** — A validação usa o schema executável (nunca checagem manual de
  campos em prosa de prompt).
- **INV-011-03** — Falha de validação gera `VALIDATION_FAIL` no SafeLog
  ([[ADR-051]]) — auditável, sem conteúdo sensível (RS-017).

## Consequências

- **Positivas:** drift de contrato detectado na origem; base do gate duplo
  intra-agente + pre-emit (cuja redundância é o achado PR-30 — racionalização no
  REL-04.7m, sem remover a fronteira pre-write).
- **Negativas:** custo de manter schema por artefato — aceito (K-01: MANTER).

---

*Canonização retroativa no ciclo `governanca-v550` (v5.5.0, REL-02.11) — decisão
original preservada; arquivo novo, conteúdo antigo (RS-PA-010 respeitado).*
