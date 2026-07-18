# ADR-064 — Revisão do ADR-029: decomposição condicional do #03-Plan promovida a ACEITO definitivo

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v5.5.0 (REL-02.5 do roadmap-self-improving)
**Revisa:** [[ADR-029]] (imutável — RS-PA-010; este ADR fecha o "Critério de revisão" dele)
**Decisão do operador:** gate humano R-03 ([[ADR-060]]), GO explícito em 2026-07-02

> Fecha (parte Plan de) **PR-09/GV-04**. Corrige também o erro do documento de
> escopo REL-02, que atribuía ao "ADR-027 (#03-Plan)" uma cláusula inexistente.

---

## Esclarecimento de numeração (registro permanente)

- A decomposição do #03-Plan nasceu como rascunho "ADR-027" e foi **renumerada
  para ADR-029** no Bloco 13 (colisão ADR-025/026 na v4.2.1) — o próprio ADR-029
  registra a origem. O ADR-027 físico é a decomposição do **#10-Sentinel**.
- A cláusula "reverter em v4.1.0 se 3 projetos sucessivos caírem em monolítico"
  citada pelo escopo REL-02 **não existe em nenhum ADR** — é a redação da cláusula
  do ADR-009 (#01). A cláusula REAL do ADR-029 pede: Audit #9 com Dim 2.7.4 ≥ 9.50
  e M44-D verificado em ≥3 projetos para promoção a ACEITO definitivo.
- O prompt do `#03-Plan` ainda se autodenomina "ADR-027" (numeração do rascunho) —
  correção das citações no rewrite REL-04 (prompts passam a citar ADR-029/este ADR).

## Evidência usada (medição 2026-07-01)

- **Roteamento real:** Slides = **DECOMPOSTO** (`total_milestone_blocks: 12`,
  frontmatter "roteamento: decomposto"; ciclo fechou com Dim 2.7 = 9,22 de Staff
  no encerramento) · Videos Agent = **MONOLÍTICO** (6 blocos — exatamente no
  limiar) · safetrip = **MONOLÍTICO de fato** (5 blocos; SEM registro da decisão
  de roteamento — violação de INV-062-03 anotada).
- **Dim 2.7.4 (Meta-Harness Compliance) = 9,6 na v5.2.1** (≥ 9,50 exigido).
- **M44-D em ≥3 projetos:** parcialmente satisfeito (1 projeto decomposto real) —
  o operador decidiu promover mesmo assim, dado que o caminho monolítico
  preservado bit-a-bit ([[ADR-062]]/R-12) elimina o risco de regressão.
- Rollback em produção: nunca acionado.

## Decisão

1. **ADR-029 promovido a ACEITO definitivo**; o "Critério de revisão" dele está
   **ENCERRADO**.
2. **Limiar `>6` MANTIDO**; a troca por critério medido (ou elevação para >8)
   fica explicitamente a cargo do REL-04.7d, com os dados desta medição como
   entrada.
3. Registro de processo: projetos que rodarem monolítico devem REGISTRAR a decisão
   de roteamento no artefato (INV-062-03 — o safetrip não registrou).

## Consequências

- GV-04 (parte Plan) = 0 cláusula vencida.
- O limiar "6" segue sem justificativa empírica própria — dívida EXPLÍCITA com
  destino (REL-04.7d), não esquecimento.

---

*ADR-revisão canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.5).*
