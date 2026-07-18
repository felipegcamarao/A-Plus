---
slug: <% tp.system.prompt("Slug (kebab-case)") %>
nome_projeto: <% tp.system.prompt("Nome do projeto") %>
versao_alvo_inicial: <% tp.system.prompt("Versão alvo inicial (ex: v4.3.0)") %>
versao_alvo_final: <% tp.system.prompt("Versão alvo final (ex: v4.5.0)") %>
mvp: []
funcionalidades_completas: []
tamanho_classificado: <% tp.system.suggester(["SMALL","MEDIUM","LARGE"], ["SMALL","MEDIUM","LARGE"], false, "Tamanho classificado") %>
perguntas_pendentes: []
decisoes_aprovadas: []
adrs_candidatos: []
versionamento_strategy: "Template H — escopo detalhado por versão"
harness_target: "Claude Code (CLI/IDE) — primário canônico (ADR-021)"
created_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
updated_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
---

# Escopo — <% tp.system.prompt("Nome do projeto (cabeçalho)") %>

> Template Templater canônico → materializa `escopo-<slug>.md` (raiz do workspace,
> NÃO em `memory/`), validado contra `EscopoSchema`. Obsidian é LENTE ([[ADR-032]]).

## 1. VISÃO GERAL
*Resumo do produto + público-alvo + valor central.*

## 2. JUSTIFICATIVA E CONTEXTO
*Por que agora; o que muda vs. status quo.*

## 3. VERSIONAMENTO — TEMPLATE H

| Versão | Tema canônico | Pré-requisito | Audit alvo |
|---|---|---|---|
| `vX.Y.0` | *(tema da versão inicial)* | — | *(Audit #N)* |
| `vX.Y+1.0` | *(tema da versão seguinte)* | `vX.Y.0` ✅ | *(Audit #N+1)* |

## 4. FUNCIONALIDADES POR VERSÃO
*`mvp` + `funcionalidades_completas` (FuncionalidadeEntry: nome / prioridade / descrição / fluxo / validações / regras_negocio).*

## 5. CRITÉRIOS GATE RELEASE
*Checklist binário GR-NN-NN por versão.*

## 6. CLÁUSULAS INVIOLÁVEIS
*Custo / hosting / segurança / backward-compat.*

## 7. MAPEAMENTO RS PRELIMINARES
*RS-XXX preliminares (consolidados pelo #02-Threat).*

## 8. ADRs CANDIDATOS
*`adrs_candidatos` — decisões a canonizar.*

## 9. FORA DO ESCOPO
*O que explicitamente NÃO entra.*

## 10. PRÉ-REQUISITOS BLOQUEANTES
*Pré-requisitos operacionais (PR-NN).*

## APÓS PREENCHER:

| Ação | Comando exato |
|---|---|
| Validar escopo | `python -m helpers._validate_handoff "./escopo-<slug>.md" EscopoSchema` — retorna `ok=True` ou gaps. CWD = `./engine/`. |

> **§13.6 AVISO INVIOLÁVEL** — Este template é GUIA. O escopo vive na **raiz do
> workspace** (`escopo-<slug>.md`), NÃO em `memory/`. Lições/patterns
> extraídos do escopo só entram em `memory/*.md` via
> `memory_writer.append_entry(...)` (cláusula §13.6 — RS-PA-003).
