# Orçamento de tokens de instrução — v5.6.0 (baseline pré-redesign REL-04)

Instrumento: `tools/measure_tokens.py` — heurística `len(utf-8)//4`
(canônica de `helpers._context_budget`. ADR-024). Manifest:
`tools/token-manifests/v5.json`. Reproduzir:

```
python tools/measure_tokens.py --manifest tools/token-manifests/v5.json
```

Arquivos de prompt carregados por fase num ciclo da Pipeline A+ v5.x. Fonte: agents/ no commit pós-v5.6.0. Sub-agentes contam na fase que os invoca; _banco-perguntas.md conta no 01 (carregado por 01b/01c/01d — ADR-046).

> **Nota metodológica:** A análise de 01/07/2026 (matriz PR-01/PR-02) estimou '~76K tokens de instrução por ciclo' com método não preservado (retro-derivável de 48.6K boilerplate / 64%). ESTE instrumento (len(utf-8)//4. mesmo da engine) mede o baseline v5 em 106.668–141.837 tokens conforme o cenário — ou seja. o custo real é MAIOR que o estimado e a meta v6 (≤35K. medida com a MESMA régua) é mais exigente do que o previsto no REL-04. Comparações antes/depois válidas apenas intra-instrumento.

## Cenário `tipico-greenfield` — total **133.441 tokens**

Ciclo Greenfield típico: 13 fases. #02 em modo Simplificado (sem 02a-d). #03 monolítico ≤6 blocos (sem 03a-c). #01/#08/#10 sempre decompostos por desenho.

| Fase | Arquivos | Tokens |
|---|---:|---:|
| 00-brief | 1 | 11.308 |
| 01-brainstorm | 7 | 17.986 |
| 02-threat | 1 | 2.651 |
| 03-plan | 1 | 2.771 |
| 04-executor | 1 | 13.765 |
| 05-test | 1 | 12.148 |
| 06-security | 1 | 13.315 |
| 07-observability | 1 | 8.110 |
| 08-staff | 6 | 8.009 |
| 09-docs | 1 | 5.394 |
| 10-sentinel | 5 | 8.002 |
| 11-review | 1 | 13.269 |
| 12-retrospective | 1 | 16.713 |
| **TOTAL** | | **133.441** |

## Cenário `minimo-sem-opcionais` — total **106.668 tokens**

Ciclo mínimo: fases opcionais (#07. #09. #11) puladas com justificativa (cláusula §13.11); demais como no típico.

| Fase | Arquivos | Tokens |
|---|---:|---:|
| 00-brief | 1 | 11.308 |
| 01-brainstorm | 7 | 17.986 |
| 02-threat | 1 | 2.651 |
| 03-plan | 1 | 2.771 |
| 04-executor | 1 | 13.765 |
| 05-test | 1 | 12.148 |
| 06-security | 1 | 13.315 |
| 08-staff | 6 | 8.009 |
| 10-sentinel | 5 | 8.002 |
| 12-retrospective | 1 | 16.713 |
| **TOTAL** | | **106.668** |

## Cenário `completo-decomposto` — total **141.837 tokens**

Pior caso: #02 Completo (02a-d). #03 decomposto >6 blocos (03a-c). todas as opcionais executadas — os 35 arquivos de agents/.

| Fase | Arquivos | Tokens |
|---|---:|---:|
| 00-brief | 1 | 11.308 |
| 01-brainstorm | 7 | 17.986 |
| 02-threat | 5 | 7.466 |
| 03-plan | 4 | 6.352 |
| 04-executor | 1 | 13.765 |
| 05-test | 1 | 12.148 |
| 06-security | 1 | 13.315 |
| 07-observability | 1 | 8.110 |
| 08-staff | 6 | 8.009 |
| 09-docs | 1 | 5.394 |
| 10-sentinel | 5 | 8.002 |
| 11-review | 1 | 13.269 |
| 12-retrospective | 1 | 16.713 |
| **TOTAL** | | **141.837** |
