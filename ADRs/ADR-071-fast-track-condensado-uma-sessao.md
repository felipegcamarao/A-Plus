# ADR-071 — Fast-track condensado em 1 sessão (nunca pula o brainstorm)

**Status:** Aceito | **Data:** 2026-07-02 | **Pipeline:** A+ v6.0.0 (REL-04.6 do roadmap-self-improving, ciclo `redesign-v600`)
**Supersede parcialmente:** [[ADR-025]] (fast-track que SALTAVA o brainstorm) · **Relaciona:** [[ADR-046]] (gate de profundidade); a consolidação Brief+Brainstorm na fase `spec` é decidida no ADR da consolidação 13→7 (REL-04.4)

> Fecha **PR-31** (fast-track salta brainstorm — risco de elos faltando).

---

## Contexto

O ADR-025 permitia, no #00-Brief, escolher **Fast-Track**: o #01-Brainstorm era PULADO e
um `escopo-<slug>.md` sintético era derivado automaticamente do `context.md` (via
`_synth_escopo`), com `is_synthetic: true`. A análise de prompts (PR-31) apontou o risco:
saltar o deep-dive inteiro produz escopo com elos faltando (personas, riscos, alternativas
não exploradas) que só aparecem tarde, na execução. Na v6, Brief e Brainstorm fundem-se na
fase `spec` (ADR-069) — o momento certo de corrigir o fast-track.

## Decisão

Fast-track deixa de ser "pular o brainstorm" e passa a ser **brainstorm CONDENSADO em uma
única sessão, nunca pulado**:

1. Roda **captura + deep-dive MÍNIMO (piso das dimensões críticas) + entregável** na mesma
   sessão da fase `spec`.
2. O **gate de profundidade (ADR-046) é aplicado PROPORCIONALMENTE** — o piso de
   `≥3 alternativas por lentes distintas` do motor de divergência vale, dimensionado às
   dimensões críticas do projeto; profundidade rasa é bloqueada mesmo com "sim, avançar".
3. Fast-track **encurta o número de RODADAS** (menos idas-e-vindas quando o contexto já é
   maduro), nunca a exaustividade mínima. Não há mais escopo sintético sem deep-dive humano.

## Alternativas rejeitadas

- **Manter o ADR-025 (pular + sintetizar)** — é exatamente o defeito PR-31; rejeitada.
- **Remover o fast-track** — perderia a via legítima para contextos maduros; a economia de
  rodadas é real. Rejeitada em favor do condensamento.

## Invariantes

- **INV-071-01** — Nenhuma via de execução da fase `spec` pula o deep-dive; fast-track o
  CONDENSA, não o elimina.
- **INV-071-02** — O gate de profundidade (ADR-046) vale em fast-track, proporcional.

## Consequências

**Positivas:** elimina o risco de escopo com elos faltando (PR-31); um só caminho de
qualidade com dois ritmos. **Negativas:** fast-track fica um pouco mais caro que o
salto-total antigo — aceito, porque o salto-total era o defeito.

## Rollback

Reverter para o ADR-025 exigiria reintroduzir `_synth_escopo` no fluxo e a flag de skip;
registrado em `CHANGELOG.md`. Sem rollback parcial (a decisão é sobre o contrato da fase).

## Critério de revisão

Revisar se dados de pilotos v6 mostrarem que o fast-track condensado não traz economia de
rodadas suficiente para justificar o modo (então: modo único Completo).

---

*ADR canonizado no ciclo `redesign-v600` (v6.0.0, REL-04.6 — commit C6).*
