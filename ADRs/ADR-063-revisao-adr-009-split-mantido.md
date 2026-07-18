# ADR-063 — Revisão do ADR-009: split do #01 MANTIDO; cláusula de reversão ENCERRADA; Modo Delta mantido com endurecimento

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v5.5.0 (REL-02.5 do roadmap-self-improving)
**Revisa:** [[ADR-009]] (imutável — RS-PA-010; este ADR fecha a cláusula de revisão dele)
**Decisão do operador:** gate humano R-03 ([[ADR-060]]), GO explícito em 2026-07-02

> Fecha (parte ADR-009 de) **PR-09/GV-04** (cláusulas de revisão vencidas) e a
> decisão do **PR-10** (Modo Delta).

---

## Cláusula original (ADR-009, v4.0.0 — verbatim)

> se em 3 projetos consecutivos pós-split o score qualidade do escopo (medido pelo
> `12-Retrospective`) for < v2.3.0 monolítico, reverter em v4.1.0.

## Evidência usada (medição 2026-07-01, projetos reais encerrados)

- **Slides v1.0.0:** fase 01-Brainstorm = **9,0/10** (retrospective, frontmatter e
  rubric ponderado); "sem desvio de escopo entre a Fase 1 e o entregável" (§2.4).
- **Videos Agent v0.1.0:** fase 01-Brainstorm = **9,0/10** (retrospective; SDD-Specify C=9).
- **Baseline v2.3.0:** NUNCA foi numérico — o comparador da cláusula é qualitativo;
  nenhum score de escopo da era monolítica existe no CHANGELOG nem na memória.
- **3º projeto (Rede Conecta):** árvore `History-` INEXISTENTE em `C:\VS Code`
  (verificado em 2026-07-01) — medição registrada como 2-de-3 disponíveis.
- **Modo Delta (PR-10):** sem registro datado de quebra funcional; o diagnóstico
  real é a causa (e) do [[ADR-046]] (Delta relaxa questionamento por design),
  JÁ endurecida ([[ADR-046]]/[[ADR-050]]: gate de profundidade vale em Delta;
  guard-test `test_orquestrador_delta_nao_pula_divergencia`).

## Decisão

1. **Split MANTIDO definitivamente** — a cláusula de reversão está **ENCERRADA**
   (nenhuma queda observada nos projetos medidos; a reversão em "v4.1.0" é
   inexequível 5 versões depois e desnecessária).
2. **Modo Delta MANTIDO** com o endurecimento vigente; a validação executável do
   modo vai ao REL-04.7b (rewrite do #01).
3. A citação da cláusula no prompt do #01 sai no rewrite REL-04 (prompts citam
   este ADR).

## Consequências

- GV-04 (parte ADR-009) = 0 cláusula vencida; a decisão tem dono, data e evidência.
- Registro honesto do limite: a medição foi 2/3 (Rede Conecta indisponível) —
  aceito pelo operador como suficiente dado o não-numérico do baseline.

---

*ADR-revisão canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.5) — o ADR-009
original permanece imutável; este documento é a disposição formal da sua cláusula.*
