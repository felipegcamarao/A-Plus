# ADR-060 — R-03: gate humano (humano-no-loop) com semântica STOP/GO canônica

**Status:** Aceito | **Data:** 2026-07-01 | **Pipeline:** A+ v5.5.0 (REL-02.3 do roadmap-self-improving)
**Refina:** [[ADR-015]] (12 gates humanos inegociáveis) · [[ADR-024]] (handoff confirmation gate)
**Registrada em:** `R_CATALOG` (`engine/schemas/_rs_catalog.py`, [[ADR-058]])

> Materializado no ciclo `governanca-v550`. Fecha (parte R-03 do) achado **GV-03**
> (R-03 citada como política sem ADR formal) e a parte documental do **PR-25**
> (semântica STOP/GO indefinida no `#08-Staff`: "bloqueia ou alerta?").
> O enforcement executável adicional fica para o REL-04.7i.

---

## Contexto

R-03 é citada 36+ vezes em docs permanentes ("gate R-03", "sign-off R-03",
"DEFER-HUMAN R-03") e é a regra sob a qual o operador aceitou decisões vinculantes
(ex.: RS-PA-013 em 2026-05-28) — mas nunca teve definição própria. O [[ADR-015]]
lista os 12 gates de handoff (G01..G12) e o ADR-024 define o gate de confirmação do
`emit()`, porém três perguntas ficaram sem resposta canônica:

1. O que exatamente constitui um "gate humano R-03" fora dos 12 gates de handoff?
2. Qual a semântica de **STOP/GO** — em particular no `#08-Staff`, cuja recomendação
   "STOP" não diz se BLOQUEIA a pipeline ou apenas ALERTA (PR-25)?
3. O que vale como aprovação — silêncio, inferência, ou só resposta textual?

## Decisão

**1. Definição.** R-03 = nenhuma transição de fase, decisão vinculante de
governança, aceitação de risco ou operação destrutiva/irreversível ocorre sem
**aprovação textual explícita do operador**, registrada no artefato da fase (campo
de decisão do handoff, CHANGELOG ou ADR).

**2. Pontos de aplicação (superconjunto do ADR-015):**
- os 12 gates de handoff G01..G12 (`CANONICAL_12_GATES` — [[ADR-015]]);
- decisões vinculantes de governança (aceitar drift, renovar/aposentar regra no
  sunset [[ADR-058]], reverter/manter cláusulas de revisão);
- operações destrutivas (deleções — combinada com R-SEQ [[ADR-059]]) e
  irreversíveis/externas (push, publicação, rotação de chave — R-GIT);
- qualquer situação marcada DEFER-HUMAN.

**3. Semântica STOP/GO canônica (resolve PR-25):**
- **GO** = aprovação textual explícita → o agente pode `emit()` / prosseguir.
- **STOP** = veto do operador → o agente NÃO emite; registra estado + pendências
  e encerra o turno. STOP nunca é "alerta e segue".
- **Silêncio/ausência de resposta = STOP** (default-deny). Inferir aprovação é
  violação de R-03.
- **Recomendação de agente ≠ decisão.** A recomendação STOP/GO do `#08-Staff` (e de
  qualquer agente) é INSUMO consultivo: quem emite STOP/GO é o OPERADOR. Um GO do
  operador sobre recomendação STOP é válido e fica registrado (accountability).
- **Gates de segurança automáticos são outra coisa:** o bloqueio do `#06-Security`
  (score < 6.0 ⇒ `block_next_phase=True`) é gate TÉCNICO — o operador não o
  destrava por GO; destrava-se corrigindo a causa. R-03 nunca afrouxa gate técnico.

**4. Registro.** Toda decisão R-03 vinculante registra: decisão, data, quem
(operador) e o insumo (recomendação/evidência) — no artefato da fase ou, quando
transversal, no CHANGELOG do ciclo (precedente: aceite RS-PA-013).

## Alternativas

### STOP consultivo (agente alerta e segue)
- **Rejeitada:** esvazia o gate — vira log. O valor do humano-no-loop confirmado
  pela pesquisa de mercado (K-04 da matriz: "revisão humana permanece necessária")
  é o poder de veto real.

### Aprovação implícita por timeout
- **Rejeitada:** default-allow em pipeline com poder de escrita é o risco AT-13
  reintroduzido por outra porta. Default-deny é o único estado seguro.

## Invariantes

- **INV-060-01** — GO só existe como texto explícito do operador; silêncio = STOP.
- **INV-060-02** — Recomendação de agente jamais substitui decisão do operador.
- **INV-060-03** — Gate técnico (`block_next_phase`) não é destravável por GO.
- **INV-060-04** — Decisão R-03 vinculante sem registro escrito é violação.

## Consequências positivas

- "Bloqueia ou alerta?" tem resposta única e citável (fim do PR-25 documental).
- Decisões de aceitação de risco ganham trilha auditável padronizada.

## Consequências negativas

- Default-deny adiciona latência quando o operador está ausente — aceito: é o
  comportamento desejado num harness com poder de escrita.

## Critério de revisão

Sunset padrão ([[ADR-058]]): revisar em v5.7.0; o REL-04.7i implementa o
enforcement executável (semântica STOP/GO no schema do handoff do #08).

---

*ADR canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.3) — executado em modo
Fable 5 direto conforme recomendação do 00-INDEX do roadmap-self-improving.*
