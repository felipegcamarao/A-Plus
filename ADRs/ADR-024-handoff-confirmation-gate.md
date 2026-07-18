# ADR-024 — Handoff Confirmation Gate (`require_user_confirmation`)

**Status:** Aceito | **Data:** 2026-05-22 | **Pipeline:** A+ v4.2.1
**Refina:** ADR-013 REV (modo auto), ADR-015 (12 gates humanos inegociáveis)
**Canonizado em:** v4.2.1 (Handoff Confirmation + Fast-Track release)

---

## Contexto

Em harness **Claude Code** com Task tool nativo, `auto_handoff.emit()` em modo
`auto` (default em capabilities ricas) spawna o próximo agente **imediatamente**
após `emit()` retornar. Para transições onde o gate humano R-03 PRECISA ser
bloqueante (perguntas exaustivas R-INV #1, ratificação de escopo R-INV-01e-01,
etc.), esse spawn automático é **incompatível** com a disciplina humano-no-loop.

A pressão operacional identificada em sessão interativa 2026-05-22 (com o <operador>):
em `mode=auto`, o Task tool dispara sub-agentes sem o usuário no loop, fazendo
o Brainstorm rodar sem perguntas exaustivas reais. R-INV #1 é violada
**operacionalmente**, mesmo sem violação textual do prompt do agente.

Resumo do vetor vulnerável:
- `#00-Brief` → `emit(next="01-brainstorm")` em modo `auto` → Task tool spawna
- `#01-orquestrador` → roteia para `01a..01e` sem gate humano entre fases
- `#01e` → `emit(next="02-threat")` em modo `auto` → Task tool spawna direto
- **Resultado:** pipeline executa ponta-a-ponta sem janela para o usuário
  intervir, mesmo quando R-INV #1..#3 exigiriam.

ADR-015 enumera os 12 gates inegociáveis — mas são gates **textuais em prosa**,
auditáveis apenas pelo próprio LLM. Falta uma trava executável.

---

## Decisão

**Adicionar parâmetro `require_user_confirmation: bool = False` em
`helpers/auto_handoff.emit()`.**

Quando `require_user_confirmation=True`:
- Força `mode="copilable"` **independente** das capabilities do harness e do
  `mode_override` recebido.
- Retorna `EmitResult(mode="copilable", invoked=False, prompt=<string SSOT>)`.
- O próximo agente **NÃO** é invocado automaticamente. O usuário precisa
  colar manualmente o prompt em uma nova sessão (ou aprovar textualmente).
- Se `mode_override="auto"` for passado simultaneamente, emite
  `RuntimeWarning` explicando que `require_user_confirmation` tem precedência.

Precedência canônica de resolução de `mode` após esta mudança:
```
require_user_confirmation > mode_override > env(PIPELINE_HANDOFF_MODE) > caps > default("copilable")
```

**Uso obrigatório** desta flag nas seguintes transições da Pipeline A+:

| De | Para | Condição |
|---|---|---|
| #00-Brief | #01-Brainstorm | `modo_execucao_pipeline == "completo"` (ADR-025) |
| #01e-entregavel | #02-Threat ou #03-Plan | `handoff_auto_subsequente == False` |

Demais transições continuam com `require_user_confirmation=False` (default —
preserva backwards-compat).

---

## Alternativas Avaliadas

| Alternativa | Vantagem | Motivo de rejeição |
|---|---|---|
| Env var global `PIPELINE_REQUIRE_USER_CONFIRMATION=1` | Sem mudança de API | Granularidade insuficiente — quero gate por agente, não global |
| Subclasse `HandoffSchemaWithGate` | Type-safety adicional | Overhead de manutenção; flag em `emit()` é mais simples |
| Hook pre-emit em settings.json | Extensibilidade máxima | Complexidade; YAGNI; depende de feature de harness |
| Sempre `mode="copilable"` quando agente é #00/#01e | Sem novo parâmetro | Inflexível; impede Fast-Track (ADR-025) |

---

## Consequências

**Positivas:**
- ✅ Gate humano vira efetivamente **bloqueante** (não apenas textual).
- ✅ Backwards-compat 100% (default `False` preserva fluxo atual).
- ✅ Sentinel pode auditar uso da flag deterministicamente (grep nos agentes).
- ✅ Compatível com Fast-Track (ADR-025): quando flag = False e
  `handoff_auto_subsequente=True`, encadeamento automático é preservado.

**Negativas:**
- ⚠️ Latência adicional nas transições onde a flag é usada — **design feature,
  não bug**.
- ⚠️ Usuários experientes em #00 e #01e precisam aceitar o copilable prompt —
  mitigado pela escolha em ADR-025 (Fast-Track skip-brainstorm) e pela escolha
  do `handoff_auto_subsequente` em 01e.

**Neutras:**
- ⚪ `EmitResult.invoked=False` em chamadas com flag = `True` (consumidores
  devem tratar esse caso, mas já tratavam para `mode=copilable` puro).
- ⚪ SafeLog registra a chamada normalmente — flag aparece como entrada
  contextual no log; auditável retroativamente.

---

## Critério de revisão

Revisar em **30 dias** após release v4.2.1. Métricas a coletar:
1. Número de chamadas `emit()` com `require_user_confirmation=True` nos agentes
   da Pipeline (grep canônico).
2. Reports de usuário sobre fluxo "travado" sem motivo aparente.
3. % de projetos que escolheram Fast-Track no #00-Brief (ADR-025) — indicador
   de que a flag está sendo "evitada" por preferência de fluxo enxuto.

**Critério de reversão:**
- Se em 3 projetos consecutivos o usuário relatar a flag como overhead sem
  ganho de segurança → considerar tornar default `True` para apenas 2
  transições críticas (#00→#01 e #01e→#02), removendo a flag de outras.
- Se nenhum agente usar a flag em 60 dias → considerar deprecação.

---

*ADR canonizado por: 03-Plan-Agent (sessão interativa) + 04-Executor-Agent | 2026-05-22 → 2026-05-25*
