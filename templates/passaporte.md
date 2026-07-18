---
nome_projeto: <% tp.system.prompt("Nome do projeto") %>
slug: <% tp.system.prompt("Slug (kebab-case)") %>
caminho_projeto: "<workspace>/<PREENCHER>/"
tipo_projeto: <% tp.system.suggester(["python_cli","web_app","agente_ia","biblioteca","script","outro"], ["python_cli","web_app","agente_ia","biblioteca","script","outro"], false, "Tipo de projeto") %>
modo_execucao_pipeline: <% tp.system.suggester(["completo","fast_track"], ["completo","fast_track"], false, "Modo do pipeline (ADR-025)") %>
restricoes: []
stack_obrigatoria: []
integracoes_obrigatorias: []
requisitos_seguranca: []
artefatos: {}
pipeline_position: "00-brief"
run_id: "PREENCHER-run_id-UUID4-da-sessao-real"
schema_version: "1.0.0"
adrs: []
created_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
updated_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
hash_content: "TBD-COMPUTAR-VIA-VALIDATE-HANDOFF"
---

# Passaporte — <% tp.system.prompt("Nome do projeto (cabeçalho)") %>

> Template Templater canônico → materializa `context-<slug>.md` (passaporte do
> projeto), validado contra `ContextSchema`. Obsidian é LENTE ([[ADR-032]]); este
> arquivo é **guia de captura**, não substitui `memory_writer`.

## 1. IDENTIFICAÇÃO
*Nome + slug do projeto (kebab-case). Lido por todos os agentes #00..#10.*

## 2. PROJETO
*Descrição curta do objetivo de negócio. `caminho_projeto` aponta para a pasta canônica.*

## 3. STATUS DE INPUTS
*Quais inputs (brief / brainstorm / threat / plano) já existem e estão validados.*

## 4. ETAPA ATUAL
*`pipeline_position` — agente/fase corrente (ex.: `00-brief`, `04-executor`).*

## 5. RUN_ID
*Preencha com o `run_id` (UUID4) real da sessão Pipeline A+. (Templater não tem `uuid4` nativo — cole o run_id da sessão.)*

## 6. AGENTE RESPONSÁVEL
*Agente que atualizou o passaporte por último.*

## 7. DECISÕES CHAVE
*Decisões arquiteturais relevantes (ADRs candidatos em `adrs`).*

## 8. RESTRIÇÕES INVIOLÁVEIS
*Lista em `restricoes` — cláusulas de custo, hosting, segurança, etc.*

## 9. LINKS CANÔNICOS
*`artefatos` — mapa de paths para escopo / threat-model / plano / etc.*

## 10. DATA DE CRIAÇÃO
*`created_at` / `updated_at` em ISO-8601 (preenchidos por Templater).*

## 11. HASH DE CONTEÚDO
*`hash_content` é computado pós-preenchimento — ver "APÓS PREENCHER".*

## 12. PRÓXIMOS PASSOS
*Próxima fase do pipeline + pendências.*

## APÓS PREENCHER:

| Ação | Comando exato |
|---|---|
| Validar passaporte | `python -m helpers._validate_handoff "./memory/context-<slug>.md" ContextSchema` — retorna `ok=True` ou aponta gaps. CWD = `./engine/`. |

> **§13.6 AVISO INVIOLÁVEL** — Este template é GUIA DE CAPTURA. A gravação real
> em `memory/context-<slug>.md` exige `memory_writer.append_entry(...)`
> (cláusula §13.6 — Obsidian Templates SUGEREM; gravação real exige helper). Sem
> `hash_content` válido (SHA-256, computado pós-preenchimento), `MemoryEntrySchema.model_validate`
> rejeita — **RS-PA-003**.
