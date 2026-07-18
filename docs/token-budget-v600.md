# Orçamento de tokens de instrução — v6.0.0 (redesign harness-nativo)

Instrumento: `tools/measure_tokens.py` — heurística `len(utf-8)//4`
(canônica de `helpers._context_budget`. ADR-024). Manifest:
`tools/token-manifests/v6.json`. Reproduzir:

```
python tools/measure_tokens.py --manifest tools/token-manifests/v6.json
```

Tokens de instrucao carregados por um ciclo v6 (subagents em .claude/agents/ + skills com progressive disclosure). Medido com o MESMO instrumento e heuristica (len(utf-8)//4) do baseline v5. para comparacao intra-instrumento valida.

> **Nota metodológica:** Progressive disclosure (DR-04): cada subagent carrega ~300 linhas com invariantes de seguranca INLINE (3-5 linhas) + referencia a skill; os arquivos lazy (references/) sao carregados SO na fase que os usa. O cenario 'corpus-completo-v6' conta TODO arquivo de instrucao v6 uma vez (limite superior absoluto). O cenario 'tipico-greenfield-v6' modela a carga real por fase (cada referencia contada onde e efetivamente lida). Ambos ficam MUITO abaixo da meta <=35K e da linha de base v5 (106.668-141.837).

## Cenário `corpus-completo-v6` — total **18.690 tokens**

Limite superior: TODO o corpus de instrucao v6 (8 subagents + 6 skills + todos os references) contado uma vez. Um ciclo real carrega apenas um SUBCONJUNTO via progressive disclosure.

| Fase | Arquivos | Tokens |
|---|---:|---:|
| subagents | 8 | 8.958 |
| skills | 14 | 9.732 |
| **TOTAL** | | **18.690** |

## Cenário `tipico-greenfield-v6` — total **19.856 tokens**

Carga real de um ciclo Greenfield v6 por fase (progressive disclosure): orquestrador carregado uma vez; cada subagent na sua fase; cada reference lazy contada onde e efetivamente lida.

| Fase | Arquivos | Tokens |
|---|---:|---:|
| orquestrador | 4 | 2.270 |
| spec | 6 | 7.147 |
| threat | 2 | 1.625 |
| plan | 2 | 1.650 |
| execute | 3 | 2.216 |
| verify | 3 | 2.202 |
| review | 1 | 914 |
| retrospective | 3 | 1.832 |
| **TOTAL** | | **19.856** |
