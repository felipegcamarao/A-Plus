# ADR-059 — R-SEQ: preservação de lição e carry-overs ANTES de qualquer deleção

**Status:** Aceito | **Data:** 2026-07-01 | **Pipeline:** A+ v5.5.0 (REL-02.3 do roadmap-self-improving)
**Refina:** [[ADR-039]] (descarte híbrido DELETE-vs-ARCHIVE) · [[ADR-044]] (DELETE 100% no pacote distribuível)
**Registrada em:** `R_CATALOG` (`engine/schemas/_rs_catalog.py`, [[ADR-058]])

> Materializado no ciclo `governanca-v550`. Fecha (parte R-SEQ do) achado **GV-03**
> (regras retro-justificadas sem ADR): R-SEQ apareceu pela primeira vez no CHANGELOG
> v5.3.0 como se fosse pré-existente — este ADR dá a ela a spec que nunca teve.

---

## Contexto

O descarte híbrido ([[ADR-039]]) e o DELETE 100% de PII ([[ADR-044]]) criaram uma
prática real e recorrente: antes de deletar um diretório, artefato ou entrada de
memória, extrai-se a **lição genérica** e os **carry-overs vivos** para o trilho
canônico (memória cross-projeto), e só então se deleta. A prática foi batizada
"R-SEQ" na prosa do CHANGELOG v5.3.0 e reaplicada na v5.4.0 (REL-01.4: deleção de
`excelencia-agentes-v600/` preservou 1 lição + 6 carry-overs; fusão de
`memory/audit.md` antes do delete) — mas nenhum documento definia a regra. Uma regra
citada 12+ vezes em docs permanentes sem spec é exatamente o antipadrão que o
GV-03 aponta.

## Decisão

**R-SEQ (Regra Inviolável de processo):** nenhuma deleção de artefato, diretório,
memória ou documento do workspace ocorre sem, ANTES e na ordem:

1. **Inspeção real do alvo** (nunca confiar só na descrição — precedente REL-01.4:
   `memory/audit.md` "só cabeçalho" tinha 2 entradas reais);
2. **Extração da lição genérica** (se houver) para o trilho canônico de memória via
   `memory_writer` (quarantine-safe, RS-013);
3. **Extração de carry-overs vivos** (pendências com destino explícito — matriz de
   rastreabilidade, backlog ou DEBT.md);
4. **Prova R-DEL** (suíte verde + grep de não-consumidores) — a deleção não quebra
   consumidor vivo;
5. Deleção rastreada (git) — recuperável no baseline.

A regra vale para PII/saneamento ([[ADR-044]]): cura-se o dado sensível,
preserva-se a lição — nunca o inverso.

## Alternativas

### Manter R-SEQ como prática de prosa (status quo)
- **Rejeitada:** é o antipadrão GV-03 (retro-justificação). Sem spec, cada ciclo
  reinterpreta o que "preservar" significa; o REL-01.4 só acertou porque o operador
  conhecia a intenção.

### Fundir R-SEQ em R-DEL (uma regra só)
- **Rejeitada:** são ortogonais — R-DEL prova que deletar NÃO QUEBRA (consumidores);
  R-SEQ prova que deletar NÃO PERDE (lição/carry-over). Um delete pode passar R-DEL
  e ainda destruir aprendizado.

## Invariantes

- **INV-059-01** — Deleção sem os passos 1–4 registrados é violação de processo;
  o CHANGELOG do ciclo registra a preservação (o quê, para onde).
- **INV-059-02** — A lição preservada é GENÉRICA (0-PII — [[ADR-044]]).
- **INV-059-03** — R-SEQ vive no `R_CATALOG` com `revisar_em` (sunset [[ADR-058]]).

## Consequências positivas

- A regra mais citada do descarte ganha definição executável em checklist.
- "De onde veio R-SEQ?" passa a ter resposta de 1 clique (fecha a arqueologia GV-03).

## Consequências negativas

- Fricção em deleções triviais — mitigada: para alvo comprovadamente sem lição
  (ex.: cache, build output), os passos 2–3 são um registro de "sem lição" no log
  do ciclo.

## Critério de revisão

Sunset padrão do catálogo ([[ADR-058]]): revisar em v5.7.0 com evidência de
recorrência (esperada alta — todo ciclo deleta algo).

---

*ADR canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.3) — executado em modo
Fable 5 direto conforme recomendação do 00-INDEX do roadmap-self-improving.*
