---
name: review
description: Auditoria ad-hoc da Pipeline A+ (dimensões A–F + revisão cirúrgica) invocável a qualquer momento, fora da sequência do ciclo. Use quando quiser uma revisão pontual de um projeto/artefato sem avançar o estado do /pipeline. Delega ao subagent `review`.
---

# Skill `/review` — auditoria ad-hoc

Invoca o subagent `review` (fase 6) **fora da sequência do ciclo**, para uma auditoria
pontual — sem tocar o estado do `/pipeline`.

## Quando usar

- Revisar um projeto ou artefato específico sob demanda.
- Uma segunda opinião de qualidade antes de um commit/entrega.
- Checar dívida técnica ou consistência sem rodar o ciclo inteiro.

## Como funciona

1. Faça o spawn do subagent `review` (Task tool) apontando os artefatos/caminhos a auditar.
2. Ele aplica as dimensões A–F (pesos de `docs/scoring-engine.md`) e a postura cirúrgica
   (corrige o seguro, sinaliza o resto), e emite recomendação STOP/GO.
3. **Nenhum estado de ciclo é alterado** — não há `pipeline-state.json`, não há handoff nem
   avanço de fase. É read-mostly + correções cirúrgicas explícitas.

## Diferença para a fase `review` do ciclo

| | Fase do ciclo | Skill `/review` |
|---|---|---|
| Dispara | Orquestrador `/pipeline` na fase 6 | Operador, a qualquer momento |
| Estado | Avança o ciclo (fan-in de verify → recomendação) | Não toca o estado |
| Gate | Alimenta o gate humano da retrospective | Só recomendação |

O comportamento de análise é idêntico — muda apenas o gatilho e o efeito no estado.
