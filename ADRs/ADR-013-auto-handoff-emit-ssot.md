# ADR-013 — `auto_handoff.emit()`: SSOT do handoff inter-agente (modos auto/copilable/hybrid)

**Status:** Aceito (canonização retroativa) | **Decisão original:** pré-v5.0.0 (arquivada no reset de memória de 2026-05-29) | **Canonizado fisicamente:** 2026-07-01 (v5.5.0, REL-02.11)
**Contrato executável:** `engine/helpers/auto_handoff.py` (`emit` / `render_copilable_template` / `deliver_prompt`)
**IDs associados:** R-04 (SSOT do prompt), R-INV4 ([[ADR-047]]), RS-HAN-001 (entrega encoding-safe, v5.3.0); par de `[[ADR-012]]` (protocolo de finalização — lógico, ainda baselineado)

> Canonização retroativa (R-CANON, ciclo `governanca-v550`): decisão antiga já
> implementada, citada 11+ vezes nos prompts. Nenhum comportamento muda.

---

## Contexto

Antes do helper, cada agente terminava com um bloco textual "PROMPT PARA A PRÓXIMA
ETAPA" mantido à mão em 11+ prompts — drift constante de formato, campos e gates
(antipadrão F9 em escala). O gate humano (R-03/[[ADR-015]]) precisava de um ponto
único e auditável de disparo.

## Decisão

**`auto_handoff.emit(...)` é a ÚNICA forma de finalizar uma fase** e entregar o
handoff ao próximo agente:

- Valida o `HandoffSchema` (cap 2500 tokens — [[ADR-014]]) ANTES de entregar.
- **Modos:** `auto` (spawn nativo Task/Agent — [[ADR-021]]), `copilable` (prompt
  pronto para colar, R-INV4/[[ADR-047]]) e `hybrid`; degradação graciosa quando o
  harness não tem spawn.
- Dispara APENAS após confirmação humana (R-03/[[ADR-015]]/[[ADR-024]]).
- O template copilável tem fonte única `render_copilable_template` (R-04); entrega
  encoding-safe via `deliver_prompt` (RS-HAN-001, v5.3.0 — nunca levanta).
- `#12-Retrospective` é o ÚNICO a usar `emit_terminal()` ([[ADR-018]]).

## Invariantes (vivos hoje)

- **INV-013-01** — Grep de "PROMPT PARA A PRÓXIMA ETAPA" nos agentes vivos = 0
  (R-04 verde desde v3.1.x).
- **INV-013-02** — Nenhum `emit()` sem gate humano confirmado (G01..G12).
- **INV-013-03** — SafeLog do handoff só carrega números/ids (RS-LOG-001).

## Consequências

- **Positivas:** fim do drift de handoff; ponto único para telemetria
  (`cost_usd`/`latency_ms` v5.3.0) e para o runner programático futuro (REL-04.3).
- **Negativas:** o copy-paste manual entre fases persiste até o runner (achado
  EN-01) — o helper padroniza, não orquestra.

---

*Canonização retroativa no ciclo `governanca-v550` (v5.5.0, REL-02.11) — decisão
original preservada; arquivo novo, conteúdo antigo (RS-PA-010 respeitado).*
