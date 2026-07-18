---
ordem: <% tp.system.prompt("Ordem (1-16) — ADR-023") %>
bloco_tematico: <% tp.system.prompt("Bloco temático curto (3-200 chars)") %>
manifesto_path: "./00-INDEX.md"
pre_requisitos: []
passos_cobertos: <% tp.system.prompt("Passos cobertos (ex: 1.1 → 1.6)") %>
estimativa: <% tp.system.prompt("Estimativa (ex: 8-12 horas reais)") %>
versao_alvo: <% tp.system.prompt("Versão alvo (ex: vX.Y.Z)") %>
objetivo_bloco: "PREENCHER — objetivo do bloco, mínimo 50 caracteres, máximo 2000. Descreve o que o bloco entrega e por quê."
contexto_minimo:
  stack: ""
  adrs_aplicaveis: []
  rs_aplicaveis: []
  helpers_consumidos: []
  workflows_aplicaveis: []
passos:
  - numero: "1.1"
    titulo: "PREENCHER — título do passo (3-200 chars)"
    executado_por: "implementation-executor (#04)"
    tempo_estimado: "1-2 horas reais"
    dependencias: []
    objetivo: "PREENCHER — objetivo do passo, mínimo 10 caracteres."
    modo_execucao: "PREENCHER — modo de execução."
    tarefas: []
    arquivos: []
    criterio_conclusao:
      - "PREENCHER — ao menos 1 critério binário."
    testes_necessarios: []
criterio_conclusao_bloco:
  - "PREENCHER — ao menos 1 critério de conclusão do bloco (DoD)."
handoff_proximo: "PREENCHER — handoff para o próximo bloco."
---

<!--
  ExecutorTipo (enum — escolha 1 por passo):
    "implementation-executor (#04)"
    "usuário (manual)"
    "test-generator (#05) ou usuário (manual)"
    "security-agent (#06)"
    "staff-agent (#07)"
    "sentinel-agent (#09)"
-->

# Sub-Plano NN — <% tp.system.prompt("Bloco temático (cabeçalho)") %>

> Template Templater canônico → materializa `NN-<bloco>.md` em
> `plano-implementacao-<slug>/`, validado contra `SubPlanoSchema` (ADR-020 — 12
> campos obrigatórios). Obsidian é LENTE ([[ADR-032]]).

## OBJETIVO
*Recopia `objetivo_bloco` do frontmatter para leitura humana.*

## CONTEXTO MÍNIMO
- **Stack:** *(preencher)*
- **ADRs aplicáveis:** *(preencher)*
- **RS aplicáveis:** *(preencher)*
- **Helpers consumidos:** *(preencher)*
- **Workflows aplicáveis:** *(preencher)*

## PASSOS

### Passo N.1 — <título>
*Duplique este sub-bloco por passo. Campos PassoEntry: numero (regex `^\d+\.\d+$`),
titulo (3-200), executado_por (enum acima), tempo_estimado (1-40), dependencias,
objetivo (≥10), modo_execucao, tarefas, arquivos, criterio_conclusao (≥1), testes_necessarios.*

## CRITÉRIO DE CONCLUSÃO DO BLOCO
*DoD 4-dimensional: funcional / testes / docs / smoke real + `expected_artifacts` (opcional).*

## HANDOFF
*Template para o próximo bloco (pré-requisitos + desbloqueios + carry-overs).*

## APÓS PREENCHER:

| Ação | Comando exato |
|---|---|
| Validar sub-plano | `python -m helpers._validate_handoff "./plano-implementacao-<slug>/NN-<bloco>.md" SubPlanoSchema` — retorna `ok=True` ou gaps. CWD = `./engine/`. |

> **§13.6 AVISO INVIOLÁVEL — RS-PA-003 CRÍTICO** — Este template é GUIA. Sem
> `_validate_handoff` contra `SubPlanoSchema`, o frontmatter pode violar ADR-020 e
> passar despercebido até o consumo do plano. Se a entry derivada for registrada
> em `memory/<categoria>.md` via `memory_writer.append_entry(...)`,
> `hash_content` (SHA-256) é obrigatório lá — RS-PA-003 fiscaliza essa cadeia.
