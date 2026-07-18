# ADR-058 — Catálogo executável de Requisitos de Segurança (RS) e Regras (R) com mecanismo de sunset

**Status:** Aceito | **Data:** 2026-07-01 | **Pipeline:** A+ v5.5.0 (REL-02.1 + REL-02.9 do roadmap-self-improving)
**Refina:** [[ADR-057]] (taxonomia — RS-*/R-* são classe perpétua COM catálogo) · [[ADR-048]] (lint transversal)
**Fiscalizado por:** `engine/schemas/_rs_catalog.py` + `tests/test_rs_catalog.py` (gate análogo ao G-a, com controle negativo)

> Materializado no ciclo `governanca-v550`. Fecha os achados **GV-02** (RS-XXX sem
> spec centralizada), **GV-05** (incidente único → regra permanente sem mecanismo de
> morte), **PR-34** (~50 regras espalhadas sem revisão) e institui a disciplina de
> revisão exigida por **GV-12**.

---

## Contexto

RS-HAN-001 aparece em CHANGELOG, MANUAL e ADR-043 sem spec própria em lugar nenhum.
O mesmo vale para dezenas de RS-XXX, RS-PA-*, RS-SEG-*, RS-RT-* e para as Regras
R-01..R-12, R-OBS-*, R-DEL, R-GIT, R-CANON: cada uma nasceu de um incidente ou ADR
real, mas o conjunto nunca foi consolidado — não há como responder "quantas regras
existem?", "qual está viva?", "quando foi revisada?" sem arqueologia. Pior: existe
**drift de numeração documentado** (ADR-014 cita "R-09" para `extra=forbid`; o MANUAL
e o `#03-Plan` chamam a mesma regra de "R-08"/"R-10" em contextos distintos) e nenhum
gate o detecta. ADRs são 40% governança vs 24% capacidade — o aparato só tem mecanismo
de nascimento, nunca de morte.

## Decisão

**1. `engine/schemas/_rs_catalog.py` é a SSOT executável dos identificadores
perpétuos RS-\* e R-\*** do workspace (não dos RS de projeto-alvo — INV-057-04).
Cada entrada registra: `id`, `titulo`, `origem` (ADR/incidente/versão/data),
`agentes_afetados`, `status` (`ativo` | `aposentado`), `revisar_em` (versão-alvo de
revisão) e `nota` opcional (inclui registro de drift de numeração).

**2. Gate executável (`tests/test_rs_catalog.py`, padrão G-a):** todo token
`RS-*` citado nas fontes canônicas (`agents/**`, `ADRs/**`, `manual/**`, `README.md`)
DEVE existir no catálogo OU na lista explícita de placeholders de formato
(`PLACEHOLDER_RS_TOKENS` — ex.: `RS-XXX`, `RS-NNN` em templates). Controle negativo
sintético prova que o gate MORDE. Idem para tokens `R-*`.

**3. Sunset (mecanismo de morte simétrico ao nascimento):**
- Toda entrada nasce com `revisar_em` = versão corrente + 2 ciclos MINOR (default).
- No `#12-Retrospective` de cada ciclo (e no fechamento de cada REL), passo
  obrigatório: listar entradas com `revisar_em` <= versão corrente → **renovar**
  (com evidência de recorrência registrada na `nota`) ou **aposentar**.
- **Aposentar = mudar `status` para `aposentado` + `aposentado_em`** — o registro
  histórico NUNCA é deletado. Regra aposentada sai dos prompts no ciclo seguinte
  (rewrite REL-04 remove as citações).
- Gate: entrada sem `revisar_em` = FALHA; `aposentado` sem `aposentado_em` = FALHA.

**4. Decisões de aposentadoria são gate humano (R-03):** o ciclo prepara a lista de
candidatas com evidência; o operador decide. O catálogo registra a decisão.

## Alternativas

### Documento markdown (`docs/rs-catalog.md`) em vez de módulo Python
- **Rejeitada:** markdown não morde. O padrão da casa para invariantes que precisam
  de enforcement é código + teste (G-a, caps do lint, zero-poluição). O catálogo
  executável permite validação de unicidade, status e datas por teste.

### Enum Pydantic com validação de citações em runtime
- **Rejeitada:** RS/R são citados em PROSA de prompts (dado, não código); a
  fiscalização correta é lint/teste em CI, não validação runtime — mesmo racional
  do `prompt_lint` ([[ADR-048]]).

## Invariantes

- **INV-058-01** — Todo RS-*/R-* citado em `agents/**`, `ADRs/**`, `manual/**` ou
  `README.md` existe no catálogo ou em `PLACEHOLDER_RS_TOKENS` (gate verde).
- **INV-058-02** — Aposentadoria nunca deleta a entrada; `status=aposentado` +
  `aposentado_em` preenchido.
- **INV-058-03** — 100% das entradas têm `origem` e `revisar_em` (fiscalizado).
- **INV-058-04** — O catálogo NÃO contém IDs de projeto-alvo (`RS-SS-*` etc.).
- **INV-058-05** — O passe de sunset roda a cada ciclo (REL ou pipeline completa);
  candidatas aprovadas/rejeitadas ficam registradas na `nota` da entrada.

## Consequências positivas

- "Quantas regras existem e quais estão vivas?" vira uma leitura de módulo.
- Incidente único deixa de gerar regra imortal por default (GV-05 fechado).
- O rewrite REL-04 tem lista objetiva do que citar (ativas) e do que remover
  (aposentadas).

## Consequências negativas

- Custo de manutenção do catálogo a cada regra nova — aceito: é o custo de dizer
  "não" ao inchaço; o gate torna o esquecimento impossível, não caro.
- O drift de numeração histórico (R-08/R-09/R-10) fica REGISTRADO, não corrigido —
  correção exigiria editar ADRs imutáveis; a `nota` do catálogo é a autoridade.

## Critério de revisão

Revisar em v5.7.0 (2 ciclos): se o passe de sunset tiver rodado <2 vezes ou o
catálogo tiver divergido das fontes (gate vermelho recorrente), reavaliar o formato
(ex.: gerar prosa a partir do catálogo). Ajuste via ADR novo (RS-PA-010).

---

*ADR canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.1/REL-02.9) — executado
em modo Fable 5 direto conforme recomendação do 00-INDEX do roadmap-self-improving.*
