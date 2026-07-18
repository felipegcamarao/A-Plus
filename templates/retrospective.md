---
slug: <% tp.system.prompt("Slug (kebab-case)") %>
score_pipeline: {}
score_global: 0.0
licoes_aprendidas: []
backlog_gerado: []
patterns_propostos: []
antipatterns_propostos: []
workflows_propostos: []
artefatos_validados: {}
created_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
updated_at: <% tp.date.now("YYYY-MM-DDTHH:mm:ssZ") %>
---

# Retrospective — <% tp.system.prompt("Projeto + versão (cabeçalho)") %>

> Template Templater canônico → materializa `retrospective-<slug>-v<N>.md` (raiz),
> validado contra `RetrospectiveSchema`. Obsidian é LENTE ([[ADR-032]]).

> **Versão / status:** registre a versão de release (`vN.N.N`) e o status (`draft`→`final`)
> AQUI no corpo — NÃO no frontmatter. `RetrospectiveSchema` é `extra=forbid` e não declara
> `versao_release`/`status`; mantê-los no YAML faria a validação falhar (MB-08 / SEG-MIG-03).

## 1. O QUE FUNCIONOU
- *(bullet — o que entregou valor)*
- *(bullet)*
- *(bullet)*

## 2. O QUE NÃO FUNCIONOU
- *(bullet — fricções / bugs / retrabalho / desvios → input para Audit Sentinel)*
- *(bullet)*
- *(bullet)*

## 3. PRÓXIMOS PASSOS
- [ ] TODO-<slug>-01: *(acionável para próxima versão; alimenta `backlog_gerado`)*
- [ ] TODO-<slug>-02: *(acionável)*
- [ ] TODO-<slug>-03: *(acionável)*

## 4. MÉTRICAS

| Métrica | Valor |
|---|---|
| Testes passing | X/Y |
| Cobertura | NN% |
| pip-audit CVE | 0 |
| Multiplicador real vs PD planejado | ~Nx |
| Latência / wall-time | *(preencher)* |

*`score_pipeline` (dict por dimensão) + `score_global` (0-10) no frontmatter.*

## 5. LIÇÕES
- *(pattern / antipattern / tech-decision candidato — alimenta `patterns_propostos` /
  `antipatterns_propostos` / `workflows_propostos`)*
- *(bullet)*
- *(bullet)*

## APÓS PREENCHER:

| Ação | Comando exato |
|---|---|
| Validar retrospective | `python -m helpers._validate_handoff "./retrospective-<slug>-v<N>.md" RetrospectiveSchema` — retorna `ok=True` ou gaps. CWD = `./engine/`. |

> **§13.6 AVISO INVIOLÁVEL** — Lições / patterns / antipatterns / tech-decisions
> extraídos DEVEM ser registrados em `memory/<categoria>.md`
> (`patterns.md` / `antipatterns.md` / `tech-decisions.md` / `workflows.md` /
> `projetos.md`) SEMPRE via `memory_writer.append_entry(category, title, body, tags, source_path)`
> — NUNCA edição direta. `hash_content` (SHA-256) é computado pelo helper. RS-PA-003
> fiscaliza essa cadeia.
