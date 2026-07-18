# ADR-006 — SafeLog: log estruturado JSONL append-only com whitelist anti-leak

**Status:** Aceito (canonização retroativa) | **Decisão original:** pré-v5.0.0 (arquivada no reset de memória de 2026-05-29) | **Canonizado fisicamente:** 2026-07-01 (v5.5.0, REL-02.11)
**Contrato executável:** `engine/helpers/safelog.py` + `engine/schemas/safelog_schema.py`
**IDs associados:** RS-017 (whitelist de campos), RS-LOG-001 (anti-leak no handoff); refinado por [[ADR-041]] (cross-projeto em `engine/`)

> Canonização retroativa (R-CANON, ciclo `governanca-v550`): decisão antiga já
> implementada, citada 26+ vezes nos prompts. Nenhum comportamento muda.

---

## Contexto

A pipeline precisa de observabilidade auditável (quem rodou, quando, com que
resultado) sem criar um canal de vazamento: um log ingênuo gravaria prompts,
chaves e conteúdo sensível. Falha de log também não pode derrubar a pipeline (R-01).

## Decisão

**SafeLog**: log estruturado JSONL, **append-only**, com **whitelist estrita de
campos** (schema executável `SafeLogSchema`, `extra="forbid"`): identificadores,
timestamps, contadores, códigos de erro ([[ADR-051]]) e métricas numéricas
(`cost_usd`/`latency_ms` — GAP-099 v5.3.0). Campos PROIBIDOS estruturalmente:
`prompt_content`, `api_key`, `output_text` e qualquer conteúdo de artefato
(RS-017/RS-LOG-001). Escrita resiliente: `RuntimeWarning` em falha, nunca exceção
(R-01). Local canônico: `engine/safelog.jsonl`, CROSS-projeto ([[ADR-041]]) — nunca
na pasta do projeto (vazamento por roteamento é o failure-mode INFO-002, coberto
por `find_leaked_safelogs` na v5.2.1).

## Invariantes (vivos hoje)

- **INV-006-01** — Whitelist de campos; conteúdo sensível é estruturalmente
  inexpressável (invariante T1 do harness adversarial).
- **INV-006-02** — Append-only; nenhuma reescrita de linha histórica.
- **INV-006-03** — Falha de escrita nunca bloqueia a pipeline (R-01).

## Consequências

- **Positivas:** trilha auditável por agente/fase sem risco de leak (K-02 da
  matriz: MANTER); base dos SLIs (p50/p95/p99) da v5.3.0.
- **Negativas:** `threading.Lock` + `O_APPEND` é frágil para multi-processo em
  Windows (achado EN-06 — destino REL-06.4).

---

*Canonização retroativa no ciclo `governanca-v550` (v5.5.0, REL-02.11) — decisão
original preservada; arquivo novo, conteúdo antigo (RS-PA-010 respeitado).*
