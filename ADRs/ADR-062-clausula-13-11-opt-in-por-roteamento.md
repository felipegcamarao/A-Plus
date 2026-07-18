# ADR-062 — Cláusula §13.11: OPT-IN POR ROTEAMENTO (decomposição condicional com monolítico preservado)

**Status:** Aceito | **Data:** 2026-07-01 | **Pipeline:** A+ v5.5.0 (REL-02.4 do roadmap-self-improving)
**Refina:** [[ADR-027]] · [[ADR-028]] · [[ADR-029]] · [[ADR-030]] · [[ADR-031]] (as 5 decomposições/opcionais que a citam)
**Origem histórica:** cláusula §13.11 do escopo `pipeline-a-plus-v43-v45` (arquivo removido no saneamento v5.3.0 — este ADR é a fonte sobrevivente)

> Materializado no ciclo `governanca-v550`. Fecha (parte §13.11 do) achado **PR-05**
> (cláusulas sem ADR de origem) e cria a fonte única para o **PR-04** (cláusula
> reproduzida palavra-por-palavra em 4 agentes — dedup executada no REL-04.1).

---

## Contexto

A cláusula §13.11 é o princípio arquitetural que permitiu decompor agentes grandes
(#02-Threat, #03-Plan, #10-Sentinel) e adicionar opcionais (#07, #09, #11) SEM
quebrar compatibilidade: a complexidade nova é **opt-in por roteamento** — só é
ativada por um critério objetivo do projeto; o caminho simples/monolítico permanece
**bit-a-bit** o comportamento anterior. Exemplos vivos:

- `#03-Plan`: decomposição SÓ quando `total_milestone_blocks > 6`; `<=6` roda
  monolítico idêntico à v3.0.3 ([[ADR-029]]).
- `#02-Threat`: Modo Simplificado permanece monolítico INVIOLÁVEL ([[ADR-028]]).
- `#07-Observability`/`#09-Docs`: fases inteiras opt-in por roteamento
  ([[ADR-030]]/[[ADR-031]], R-OBS-01).

O documento-fonte foi deletado na higiene v5.3.0; a cláusula sobreviveu como texto
verbatim em 4 prompts (02/03/07/11 — achado PR-04) e em 5 ADRs, sem origem
recuperável (PR-05).

## Decisão

**1. Este ADR é a fonte canônica da cláusula §13.11:**

> Toda decomposição, modo avançado ou fase opcional é **OPT-IN POR ROTEAMENTO**:
> (a) existe um critério de roteamento OBJETIVO e registrado (campo de schema,
> limiar, flag de operador); (b) o caminho não-roteado preserva o comportamento
> anterior **bit-a-bit** (R-12 backward-compat); (c) a ativação é auditável no
> artefato da fase. Complexidade nunca é default.

**2. Alinhamento com a pesquisa de mercado (deep-research 01/07/2026, fundamento
nº 1):** "complexidade ganha, não presumida" — a §13.11 é a materialização local
desse princípio e permanece válida no redesign v6 (REL-04).

**3. Rewrite futuro (REL-04.1):** os 4 agentes que reproduzem a cláusula verbatim
passam a citá-la por referência a este ADR (aqui nasce a fonte; a dedup é do REL-04).

## Alternativas

### Promover a decomposição a default (sempre decomposto)
- **Rejeitada:** refutada pela evidência empírica (2 de 3 projetos reais rodaram
  monolítico — Videos Agent 6 blocos, safetrip 5) e pela pesquisa (multi-agente
  ~15x tokens; padrões simples vencem — DR-01/DR-02).

### Formalizar cada opt-in num ADR separado sem cláusula-mãe
- **Rejeitada:** já existe (ADR-027..031) e não resolve a órfã — falta exatamente
  a REGRA-MÃE que os 5 citam.

## Invariantes

- **INV-062-01** — Roteamento sem critério objetivo registrado = violação.
- **INV-062-02** — Caminho não-roteado bit-a-bit preservado (R-12); mudança nele é
  BREAKING e exige MAJOR ([[ADR-056]]).
- **INV-062-03** — A decisão de roteamento fica auditável no artefato da fase
  (precedente-limite: safetrip rodou monolítico SEM registrar a decisão — o
  formato canônico exige o registro).

## Consequências positivas

- "De onde veio a §13.11?" tem resposta física; PR-04 ganha alvo de dedup.
- O princípio fica disponível para o redesign v6 citar como guardrail.

## Consequências negativas

- Nenhuma mudança de comportamento neste ciclo (a dedup verbatim é REL-04.1) —
  o inchaço PR-04 persiste até lá, agora com fonte única declarada.

## Critério de revisão

Revisar no fechamento do REL-04: confirmar dedup das 4 cópias verbatim e a
sobrevivência do princípio na arquitetura 13→7. Ajuste via ADR novo (RS-PA-010).

---

*ADR canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.4) — executado em modo
Fable 5 direto conforme recomendação do 00-INDEX do roadmap-self-improving.*
