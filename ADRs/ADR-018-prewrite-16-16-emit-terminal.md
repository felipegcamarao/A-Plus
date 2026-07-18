# ADR-018 — Pre-write universal (16/16 agentes) + `emit_terminal()` exclusivo do `#12`

**Status:** Aceito (canonização retroativa) | **Decisão original:** pré-v5.0.0 (arquivada no reset de memória de 2026-05-29) | **Canonizado fisicamente:** 2026-07-01 (v5.5.0, REL-02.11)
**Contrato executável:** `engine/helpers/_validate_handoff.py` + `auto_handoff.emit_terminal`
**IDs associados:** RS-PA-001; estende [[ADR-011]] (pre-write) e [[ADR-013]] (emit)

> Canonização retroativa (R-CANON, ciclo `governanca-v550`): decisão antiga já
> implementada — a MAIS citada dos ADRs lógicos (38+ refs nos prompts). Nenhum
> comportamento muda.

---

## Contexto

O [[ADR-011]] instituiu a validação pre-write, mas a cobertura era parcial e o fim
da pipeline era um caso especial sem contrato: o `#12-Retrospective` não tem
"próximo agente", então o `emit()` comum não modelava o encerramento — terminava-se
por convenção, sem artefato de término auditável.

## Decisão

**1. Pre-write universal:** `validate_artifact` passa a cobrir **16/16** produtores
(13 agentes top-level + sub-agentes com artefato próprio) — nenhum trilho de escrita
canônico fora da validação (RS-PA-001).

**2. `emit_terminal()` exclusivo do `#12-Retrospective`:** o encerramento da
pipeline é um handoff TERMINAL tipado — valida o `RetrospectiveSchema`, registra o
fechamento no SafeLog (com `cost_usd`/`latency_ms` desde v5.3.0) e NÃO gera prompt
de próximo agente. Qualquer outro agente chamar `emit_terminal` é violação de
contrato (o `#12` é o único TERMINAL da sequência canônica).

## Invariantes (vivos hoje)

- **INV-018-01** — 16/16 produtores sob `validate_artifact` (evidência: blocos
  "Helper canônico: _validate_handoff.py" em todos os prompts).
- **INV-018-02** — `emit_terminal` só no `#12`; a sequência canônica termina nele.
- **INV-018-03** — O fechamento TERMINAL é auditável no SafeLog ([[ADR-006]]).

## Consequências

- **Positivas:** fim da "morte silenciosa" da pipeline — encerramento é artefato;
  cobertura de validação sem exceções não documentadas.
- **Negativas:** a dupla validação intra-agente + pre-emit ficou redundante em
  parte dos fluxos (achado PR-30 — racionalização no REL-04.7m).

---

*Canonização retroativa no ciclo `governanca-v550` (v5.5.0, REL-02.11) — decisão
original preservada; arquivo novo, conteúdo antigo (RS-PA-010 respeitado).*
