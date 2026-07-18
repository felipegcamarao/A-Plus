# ADR-057 — Taxonomia formal de nomenclaturas: classes perpétua, efêmera-de-ciclo e aposentada

**Status:** Aceito | **Data:** 2026-07-01 | **Pipeline:** A+ v5.5.0 (REL-02.2 do roadmap-self-improving)
**Refina:** [[ADR-034]] (taxonomia top-level de pastas) · [[ADR-048]] (lint transversal prompt↔código)
**Fiscalizado por:** `helpers/prompt_lint.check_ephemeral_prefixes` + `tests/test_ephemeral_prefixes.py` (baseline anti-crescimento)

> Materializado no ciclo `governanca-v550` (Fable 5 direto, modo recomendado pelo
> 00-INDEX do roadmap). Fecha o achado **GV-01** (10 prefixos de nomenclatura ativos,
> só 2 formais) da matriz de rastreabilidade.

---

## Contexto

A análise de governança de 01/07/2026 encontrou **10 prefixos de nomenclatura ativos
com apenas 2 formalmente especificados** (ADR-NNN e WF-NN). RS-, R-, GAP-, CO-, OBS-,
AT-, MB-, F44- e GR-VXX- vivem inline na prosa sem especificação centralizada; um
leitor novo não consegue distinguir um identificador de contrato permanente (ex.:
RS-PA-010) de um identificador de trabalho de um ciclo já encerrado (ex.: MB-09,
GAP-101). O resultado é inchaço cognitivo e citações órfãs: IDs efêmeros continuam
sendo citados em docs permanentes anos-luz depois do ciclo que os criou, sem link
para o contexto que os explicaria.

## Decisão

**1. Três classes formais de nomenclatura:**

| Classe | Prefixos | Regime |
|---|---|---|
| **Perpétua** | `ADR-NNN` (decisões, Nygard, imutáveis), `WF-NN` (workflows procedurais, `[[ADR-007]]` lógico), `RS-*` (Requisitos de Segurança — registro vivo no `RS_CATALOG`, [[ADR-058]]), `R-*` (Regras Invioláveis de processo — registro no `R_CATALOG`, [[ADR-058]]), `INJ-NN` (patterns anti-injection, `injection_patterns.json`), `G01..G12`/`G-a`/`G-b`/`GATE G10` (gates canônicos) | Especificação centralizada obrigatória (arquivo físico, catálogo executável ou contrato JSON). Citável em qualquer doc. |
| **Efêmera-de-ciclo** | `GAP-*`, `MB-*`, `GR-V*`, `CO-*`, `OBS-NN`, `AT-NN`, `F44-*`, `DESV-*`, `DESC-*`, `INFO-*`, `LACUNA-*`, `M44-*`, `DEC-*` | Válida APENAS dentro dos artefatos do ciclo que a criou (CHANGELOG da versão, History do ciclo, ADRs que a canonizam). Em doc permanente, SÓ com qualificador de ciclo na mesma linha (`vX.Y.Z`, `REL-NN` ou "ciclo <slug>"). |
| **Aposentada** | Qualquer ID cujo status no catálogo correspondente seja `aposentado` | Permanece no registro histórico (nunca deletada); PROIBIDO usá-la em material novo. |

**2. Identificadores por-ADR (`INV-NNN-NN`) herdam a classe do ADR que os define**
(perpétuos, pois ADRs são imutáveis). Identificadores por-projeto (ex.: `RS-SS-*` do
safetrip, RS de threat-model de projeto-alvo) são **efêmeros-de-projeto**: vivem na
árvore `History-<slug>` do projeto e NUNCA entram no catálogo do workspace.

**3. Estancamento, não reescrita de histórico.** As citações efêmeras pré-existentes
em docs permanentes NÃO são reescritas (ADRs são imutáveis — RS-PA-010; CHANGELOG é
registro por-versão onde o qualificador de ciclo é a própria seção). Elas ficam
**baselinadas com proveniência** em `tests/fixtures/ephemeral_prefix_baseline.json`
(house pattern: mesmo idioma de `prompt_lint_caps_baseline.json` e
`wikilinks-baseline.txt`). O baseline é o registro central de anotação exigido pelo
REL-02.2 — ele só pode DIMINUIR (burn-down no rewrite REL-04), nunca crescer.

**4. Lint executável.** `prompt_lint.check_ephemeral_prefixes()` varre os docs
permanentes vivos (`README.md`, `manual/**`, `docs/**/*.md`, `agents/**/*.md`) e acusa
**erro** para ocorrência efêmera NOVA (fora do baseline) sem qualificador de ciclo na
linha. O CHANGELOG é isento por design (cada seção É o contexto de ciclo); `ADRs/` é
isento por imutabilidade (a data/versão do cabeçalho é o qualificador).

## Alternativas

### Reescrever todas as citações efêmeras existentes
- **Rejeitada:** viola a imutabilidade dos ADRs (RS-PA-010), tem custo alto de regex
  sobre centenas de `.md` (mesmo racional da rejeição em `[[ADR-033]]`) e destrói
  contexto histórico sem ganho — o problema é o CRESCIMENTO, não o estoque.

### Formalizar cada prefixo efêmero com spec própria
- **Rejeitada:** institucionalizaria o inchaço (10 specs para IDs descartáveis).
  A classe efêmera existe exatamente para permitir nomenclatura de trabalho barata
  SEM promessa de permanência.

## Invariantes

- **INV-057-01** — Todo prefixo novo de identificador nasce classificado em uma das
  3 classes; prefixo perpétuo novo exige ADR + especificação centralizada.
- **INV-057-02** — `ephemeral_prefix_baseline.json` só diminui (FreezingArchRule,
  mesmo regime de `LEGACY_LOGICAL_ADRS`); crescimento = erro de lint.
- **INV-057-03** — ID efêmero em doc permanente novo exige qualificador de ciclo na
  mesma linha; sem qualificador = erro de lint (`check_ephemeral_prefixes`).
- **INV-057-04** — IDs de projeto-alvo (`RS-SS-*` e análogos) nunca entram nos
  catálogos do workspace.

## Consequências positivas

- Leitor distingue contrato permanente de resíduo de ciclo sem arqueologia.
- O crescimento de citações órfãs é bloqueado por gate executável, não por disciplina.
- O rewrite REL-04 tem critério objetivo do que pode sumir dos prompts (efêmeras).

## Consequências negativas

- Fricção ao citar um GAP/MB antigo em doc permanente (exige qualificador) — aceita:
  é exatamente a fricção que força o link de contexto.
- Baseline inicial grande (estoque histórico) — aceito como dívida documentada com
  burn-down no REL-04.

## Critério de revisão

Revisar no fechamento do REL-04 (rewrite dos prompts): medir o burn-down do baseline
e decidir se a classe efêmera-de-ciclo precisa de sub-classes (por artefato vs. por
release). Ajuste via ADR novo (nunca editando este — RS-PA-010).

---

*ADR canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.2) — executado em modo
Fable 5 direto conforme recomendação do 00-INDEX do roadmap-self-improving.*
