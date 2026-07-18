# ADR-066 — Cláusula circular do #10-Sentinel declarada CONSUMADA (gatilho decidido em 2026-05-28)

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v5.5.0 (REL-02.5 do roadmap-self-improving)
**Revisa:** [[ADR-027]] (decomposição do #10 — imutável; este ADR fecha a cláusula de rollback dele e a cópia no prompt)
**Decisão do operador:** gate humano R-03 ([[ADR-060]]), GO explícito em 2026-07-02

> Fecha **GV-04 (parte #10)** e a parte medição da cláusula circular do **PR-27**
> (a sincronização 10b∥10c segue para REL-04.7k).

---

## Cláusula original (prompt do #10, v2.0.0 — verbatim)

> **Cláusula de revisão (ADR-025):** se Audit Sentinel #9 registrar
> `|delta Dim 2.7| > 0.1` vs Audit #6 (baseline 9.10) **OU** wall-time > 18min
> **OU** subscore 2.7.1 < 9.5, reverter parcialmente (manter 10a+10d serial,
> paralelizar SÓ 10b‖10c) em v4.4.1.

Nota de numeração (registro): o prompt cita "ADR-025" por numeração de rascunho
pré-renumeração; a decomposição do Sentinel é o **ADR-027** físico (o ADR-025 é o
Fast-Track do #00). Correção das citações no rewrite REL-04.

## Evidência usada (medição 2026-07-01)

- **O gatilho JÁ FOI CONSUMADO E DECIDIDO:** no Audit #9 (v4.4.0), o delta
  absoluto vs Audit #6 (9,10) foi **0,14 > 0,1** — e o operador **ACEITOU em
  2026-05-28** (gate R-03, registro no CHANGELOG v4.4.0): critério vinculante
  reinterpretado como drift estrutural sobre input idêntico
  (`test_09d_score_comparativo` 6/6, ≤0,1 ✅); o 0,14 registrado como
  **substituição de baseline na direção de melhoria** (Audit #7 monolítico nunca
  executado). A reversão prevista "em v4.4.1" nunca ocorreu — por decisão, não
  por esquecimento.
- **Série Dim 2.7 pós-decisão só melhorou:** 9,24 (#9) → 9,305 (#10/v4.5.0) →
  9,305 (#11/v5.0.0) → 9,320 (v5.2.0) → 9,355 (v5.2.1). Subscore 2.7.1 = 9,5 no
  Audit #9 (piso atendido).
- **Guard permanente já existe:** RS-PA-013 (pesos canônicos literais + eval
  comparativa |delta| ≤ 0,1 BLOQUEANTE) é gate de suíte — a proteção que a
  cláusula prometia é hoje executável e contínua.
- Escopo da cláusula: compara APENAS audits self-target (#9 vs #6); os scores de
  projetos-alvo (Slides 9,04; Videos 7,88) estão FORA dela — ambiguidade textual
  registrada e eliminada com este encerramento.

## Decisão

1. A cláusula está **CONSUMADA E ENCERRADA**: o evento que ela regulava ocorreu
   e foi decidido pelo operador em 2026-05-28; mantê-la viva no prompt é
   circularidade sem função (PR-27).
2. O monitoramento contínuo da regressão de score permanece com **RS-PA-013**
   (gate executável), não com prosa de prompt.
3. A citação no prompt do #10 (linha da cláusula + frontmatter) sai no rewrite
   REL-04 (prompts citam este ADR).

## Consequências

- GV-04 (parte #10) = 0 cláusula vencida; fim da cláusula circular.
- O drift de numeração "ADR-025 vs ADR-027" fica registrado aqui e na `nota` do
  catálogo — sem editar ADRs/prompt neste ciclo (caps do #10).

---

*ADR-revisão canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.5).*
