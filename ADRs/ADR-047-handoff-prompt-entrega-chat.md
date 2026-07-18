# ADR-047 — Handoff: entrega inviolável do prompt copilável no chat (acoplamento engine + governança + gate)

**Status:** Aceito | **Data:** 2026-06-02 | **Pipeline:** A+ v5.4.0
**Refina / Replica:** [[ADR-012]] (auto_handoff.emit como SSOT do handoff) · [[ADR-013]] (modos auto/copilable/hybrid) · [[ADR-024]] (require_user_confirmation força copilable) · [[ADR-014]] (render_copilable_template é SSOT do texto — R-04 preservada)

---

## Contexto

Diagnóstico do <operador> em 2026-06-02: o prompt copilável da próxima etapa **não
chegava ao chat** — o agente só apontava para `%TEMP%\handoff_..._prompt.txt`.
Sessões anteriores "de correção" consertaram o **crash de encoding** (cp1252 →
`deliver_prompt()` + `emit(deliver=...)`), mas deixaram a entrega **opt-in e DESLIGADA
por padrão** (`deliver: bool = False`). Duas causas:

- **Proximal:** o agente seguia o exemplo canônico do `01e` (que NÃO passava
  `deliver=True`) e, no chat, só escrevia "cole o conteúdo de `%TEMP%\...`".
- **Estrutural:** mesmo pelo caminho canônico, `emit()` em modo copilável renderiza o
  prompt em `EmitResult.prompt` mas só escreve no stdout se `deliver=True` (default
  False). E há uma sutileza: `deliver_prompt()` escreve em `sys.stdout` — isso só vira
  "chat" se gerado num subprocesso capturado. **Quando o agente é o próprio LLM (sem
  subprocesso), a entrega confiável é o LLM COLAR o bloco na resposta.**

---

## Decisão

Defesa em profundidade em três camadas (a primária é a governança, porque é o único
caminho que alcança o chat quando o agente é o LLM):

1. **Engine (acoplamento) —** em `auto_handoff.emit()`, quando
   `require_user_confirmation=True` (transição copilável com gate humano, SEM
   auto-spawn), `deliver` é **forçado a True**. Numa transição em que o próximo agente
   NÃO é spawnado, o operador OBRIGATORIAMENTE precisa receber o prompt; silenciar o
   stdout não faz sentido. Net-zero para call-sites/tests que NÃO usam
   `require_user_confirmation` (lá `deliver` mantém o default False).
2. **Call-site —** o exemplo canônico do `01e-entregavel.md` passa `deliver=True`
   explicitamente (cobre o caso copilável via fallback mesmo sem o gate humano).
3. **Governança (PRIMÁRIA) + gate estrutural —** **Regra Inviolável #4** no `01e`: a
   entrega primária é COLAR `EmitResult.prompt` **verbatim** num bloco de código
   cercado na resposta do chat; `%TEMP%`/arquivo é backup, nunca a entrega. Gate de
   seção [[ADR-018]]: a resposta DEVE conter `## PROMPT COPILÁVEL PARA #02` (em modo
   copilável). Teste de regressão (`test_decomp_brainstorm.py`) trava as 3 camadas.

R-04 preservada: nenhuma 2ª cópia do texto do template — `deliver_prompt()` consome o
prompt JÁ renderizado por `render_copilable_template` ([[ADR-014]]).

---

## Alternativas

### Virar o default global `deliver=True` em `emit()`
- **Rejeitada:** quebraria `test_emit_deliver_false_is_net_zero` (net-zero documentado
  para call-sites legados) e mudaria o comportamento de TODOS os call-sites, inclusive
  os de modo `auto`. O acoplamento a `require_user_confirmation` é cirúrgico e seguro.

### Só governança (sem tocar no engine)
- **Rejeitada como única medida:** confia 100% no LLM colar o bloco. Correta como
  camada PRIMÁRIA, mas sem a camada de engine não há rede para execuções via
  subprocesso. Mantemos as duas (defesa em profundidade).

### Confiar que o stdout do `deliver_prompt()` chega ao chat
- **Rejeitada:** só vale se houver subprocesso capturado. Com o agente-LLM puro, não há
  — por isso a governança (colar o bloco) é a entrega de verdade.

---

## Invariantes

- **INV-047-01** — `require_user_confirmation=True` ⇒ `deliver` efetivo True em `emit()`.
- **INV-047-02** — em modo copilável, a resposta do agente de handoff contém o prompt
  verbatim num bloco cercado no chat (Regra Inviolável #4 + gate de seção).
- **INV-047-03** — `%TEMP%`/arquivo é SEMPRE backup, NUNCA a entrega primária.
- **INV-047-04** — R-04 intacta: nenhuma 2ª cópia textual do template
  (`render_copilable_template` continua SSOT).
- **INV-047-05** — acoplamento net-zero para quem não usa `require_user_confirmation`
  (`test_emit_deliver_false_is_net_zero` continua verde).

---

## Consequências positivas

- O operador SEMPRE recebe o prompt no chat numa transição com gate humano.
- O hábito de despejar só em `%TEMP%` fica proibido e travado por teste.
- Encoding-safe garantido em qualquer console (UTF-8 reconfigure + fallback ASCII).

## Consequências negativas

- A entrega final ainda depende de o agente-LLM honrar a Regra Inviolável #4 (mitigado
  pelo gate de seção + teste de regressão sobre o prompt do `01e`).
- Em modo copilável, o stdout do subprocesso e o bloco colado podem coexistir
  (redundância benigna — defesa em profundidade).

---

## Custo PD

- **Estimado:** ~0.3 PD (acoplamento + docstring + Regra Inviolável + gate + testes).
- **Real (v5.4.0, sessão única Opus 4.8):** 1 acoplamento em `emit()` + edição do `01e`
  + testes em `test_decomp_brainstorm.py`; `R-01` zero-regressão (testes do `deliver`
  pré-existentes continuam verdes).

---

## Rollback

1. Remover `deliver = True` do bloco `require_user_confirmation` em `emit()` (volta ao
   opt-in puro).
2. Remover a Regra Inviolável #4 + o gate de seção do `01e` e o `deliver=True` do
   exemplo. Registrar no `CHANGELOG.md`.

---

## Critério de revisão

Revisar se o harness passar a expor um canal de entrega ao chat distinto do stdout
(então o acoplamento poderia migrar para esse canal), ou se a generalização da Regra
Inviolável #4 para TODOS os agentes de handoff (#00..#11) for promovida a regra global
do orquestrador. Confirmação canônica em `tests/agents/test_decomp_brainstorm.py` +
`tests/helpers/test_auto_handoff_cp1252.py` (net-zero preservado).

---

*ADR criado por `04-Executor-Agent` (correção dirigida pelo <operador>) — Pipeline A+ v5.4.0. Fonte do diagnóstico: sessão de 2026-06-02. Generalização para os demais agentes de handoff fica como carry-over.*
