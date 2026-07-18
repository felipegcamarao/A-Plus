---
slug: <% tp.system.prompt("Slug (kebab-case)") %>
escopo_resumo: "PREENCHER — resumo do escopo com no mínimo 100 caracteres descrevendo o sistema sob análise, seus assets e fronteiras de confiança para contextualizar a modelagem de ameaças."
assets_protegidos: []
atores: []
threats: []
requisitos_seguranca: []
aprovado: false
created_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
updated_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
---

# Threat Model — <% tp.system.prompt("Nome do projeto (cabeçalho)") %>

> Template Templater canônico → materializa `threat-model-<slug>.md` (raiz do
> workspace), validado contra `ThreatModelSchema`. Obsidian é LENTE ([[ADR-032]]).

> **Modo do #02-Threat-Agent** (`Simplificado` | `Completo`): registre AQUI no corpo —
> NÃO no frontmatter. `ThreatModelSchema` é `extra=forbid` e não declara `modo`;
> mantê-lo no YAML faria a validação falhar (MB-08 / SEG-MIG-03).

## 1. STRIDE

### 1.1 Spoofing
| Componente | Ameaça | Mitigação |
|---|---|---|
| *(preencher)* | *(preencher)* | *(preencher)* |

### 1.2 Tampering
| Componente | Ameaça | Mitigação |
|---|---|---|
| *(preencher)* | *(preencher)* | *(preencher)* |

### 1.3 Repudiation
| Componente | Ameaça | Mitigação |
|---|---|---|
| *(preencher)* | *(preencher)* | *(preencher)* |

### 1.4 Information disclosure
| Componente | Ameaça | Mitigação |
|---|---|---|
| *(preencher)* | *(preencher)* | *(preencher)* |

### 1.5 Denial of service
| Componente | Ameaça | Mitigação |
|---|---|---|
| *(preencher)* | *(preencher)* | *(preencher)* |

### 1.6 Elevation of privilege
| Componente | Ameaça | Mitigação |
|---|---|---|
| *(preencher)* | *(preencher)* | *(preencher)* |

## 2. OWASP Top-10 + ASI

### 2.1 A01 Broken Access Control
### 2.2 A02 Cryptographic Failures
### 2.3 A03 Injection
### 2.4 A04 Insecure Design
### 2.5 A05 Security Misconfiguration
### 2.6 A06 Vulnerable & Outdated Components
### 2.7 A07 Identification & Authentication Failures
### 2.8 A08 Software & Data Integrity Failures
### 2.9 A09 Security Logging & Monitoring Failures
### 2.10 A10 Server-Side Request Forgery
### 2.11 ASI — Agentic Security Initiative (projetos com agentes IA)

| Categoria | Achado | Mitigação |
|---|---|---|
| *(preencher por categoria acima)* | *(preencher)* | *(preencher)* |

## 3. DREAD SCORING

| RS-ID | Damage | Reproducibility | Exploitability | Affected users | Discoverability | Score | Prioridade |
|---|---|---|---|---|---|---|---|
| RS-SEG-001 | 8 | 7 | 6 | 9 | 4 | 6.8 | importante |

*Score = média D/R/E/A/D. Prioridade: crítico ≥8 · importante 5-7 · recomendado <5.*

## 4. RS CONSOLIDADOS

*Mapeado para `requisitos_seguranca` (lista de `RSDetailEntry`). Cada item: `id` no formato
`RS-XXX` ou `RS-SEG-XXX` (regex `^RS-([A-Z]+-)?\d{3}$`), `severity`, `criterio_aceitacao`,
`pertinencia`, e `vinculado_a` com IDs de ameaça `AT-NN` (regex `^AT-\d{2}$`).*

| id | severity | pertinência | vinculado_a | critério de aceitação |
|---|---|---|---|---|
| `RS-SEG-001` | critico | auth | `AT-01`, `AT-03` | *(preencher)* |

## 5. ADRs SUGERIDOS
*Decisões de mitigação a canonizar.*

## APÓS PREENCHER:

| Ação | Comando exato |
|---|---|
| Validar threat-model | `python -m helpers._validate_handoff "./threat-model-<slug>.md" ThreatModelSchema` — retorna `ok=True` ou gaps. CWD = `./engine/`. |

> **§13.6 AVISO INVIOLÁVEL** — Este template é GUIA. O threat-model vive na raiz
> do workspace, NÃO em `memory/`. Patterns/antipatterns de segurança
> identificados só entram em `memory/*.md` via
> `memory_writer.append_entry(...)` (cláusula §13.6 — RS-PA-003).
