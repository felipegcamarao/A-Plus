# ADR-065 — Revisão do ADR-030: #07-Observability MANTIDO como fase opcional (gatilho de rebaixamento não disparou)

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v5.5.0 (REL-02.5 do roadmap-self-improving)
**Revisa:** [[ADR-030]] (imutável — RS-PA-010; este ADR fecha o "Critério de revisão" dele)
**Decisão do operador:** gate humano R-03 ([[ADR-060]]), GO explícito em 2026-07-02

> Fecha **GV-04 (parte #07)** e a parte medição/decisão do **PR-24**.

---

## Cláusula original (ADR-030)

> Janela: 6 meses após release v4.4.0 OU após 3 projetos invocarem #07 — o que
> ocorrer primeiro. [...] Taxa de invocação #07 em projetos com deploy de
> produção ≥ 2/3; se < 2/3 (i.e., ≥2/3 skiparem), reposicionar como sub-fase
> do #08-Staff.

## Evidência usada (medição 2026-07-01 — 5 projetos com History localizável)

| Projeto | #07 | Evidência |
|---|---|---|
| Slides v1.0.0 | **RODOU** (escopo mínimo) | `observabilidade-slides.md` schema-válido; skeletons declinados COM justificativa de form factor; #10 tratou como gap de alinhamento (2.7.6=8,2), não de correção |
| SafeTrip | **RODOU** | `observability-safetrip.md` (2026-07-01) + handoff p/ #08 |
| Repo Sanitizer v1.2.0 | **RODOU** | `observability-report-v1.2.0.md` |
| Videos Agent v0.1.0 | **PULOU** (sem marker) | pasta 07 vazia; retrospective registra "pulada sem artefato/justificativa" (GAP-001) |
| LinkedIn Agent delta-v1.1 | **PULOU** (com marker) | `observability-SKIP-delta-v1.1.md` |

**Taxa de skip = 2/5 (40%) < 2/3 → o gatilho de rebaixamento NÃO disparou.**
(Rede Conecta: árvore inexistente em `C:\VS Code` — fora da amostra, registrado.)

## Decisão

1. **#07-Observability PERMANECE fase opcional top-level** (R-OBS-01 inalterada);
   o "Critério de revisão" do ADR-030 está **ENCERRADO** com esta medição.
2. A modelagem do #07 na arquitetura v6 (fase vs. skill) é decisão de DESIGN do
   REL-04.4 — por mérito arquitetural, não por esta régua (que não disparou).
3. Norma de processo reafirmada: skip de fase opcional exige artefato/marker de
   justificativa (padrão-ouro: Slides; antipadrão: Videos Agent — lição já na
   memória do ciclo Slides).

## Consequências

- GV-04 (parte #07) = 0 cláusula vencida; PR-24 (medição/decisão) fechado —
  o código/skill segue para REL-04.4.

---

*ADR-revisão canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.5).*
