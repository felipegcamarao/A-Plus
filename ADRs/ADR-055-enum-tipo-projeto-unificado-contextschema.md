# ADR-055 — Enum `tipo_projeto` de #00-Brief unificado com ContextSchema + frontmatter YAML canônico (MB-J)

**Status:** Aceito | **Data:** 2026-06-16 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Refina:** ADR-004 (Pydantic v2 — `ContextSchema` é a SSOT executável) · ADR-008 (naming canônico `context-[slug].md`) · ADR-025 (`modo_execucao_pipeline`) · **Fiscalizado por:** [[ADR-048]] (lint transversal prompt↔código) · **Mesmo idioma de:** [[ADR-053]] (contrato preservado, drift queimado por teste)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> (faixa ADR-048..055) e materializado pelo #04-Executor ao implementar o MB-J.
> Texto ratificado; `status=Aceito`.

---

## Contexto

O prompt do **#00-Brief-Agent** declarava o enum `tipo_projeto` em PROSA divergente
da SSOT executável (`ContextSchema.TipoProjeto`, `engine/schemas/context_schema.py`):

| Local no #00-Brief | Valores citados | Problema |
|---|---|---|
| "valores canônicos" (regras de preenchimento) | `CLI \| API \| SaaS \| Ferramenta Interna \| Outro` | `Ferramenta Interna` (com espaço) ≠ `FerramentaInterna`; `Outro` não existe no enum; falta `AgenteIA` |
| Template inline (`tipo_projeto: "[...]"`) | idem | idem |
| Pergunta 3 (interativa) | sem opção "Agente de IA" | impossível capturar o tipo mais comum desta Pipeline (agentes de IA) |
| Inferência MODO RETRO | `"CLI / Script / Automação"`, `"Ferramenta Interna"` | strings de prosa, nunca membros do enum |

`ContextSchema.TipoProjeto` SEMPRE foi `Literal["CLI", "API", "SaaS",
"FerramentaInterna", "AgenteIA"]` — ou seja, a divergência vivia INTEIRAMENTE no
prompt, não no schema. A consequência (T1 do diagnóstico): um passaporte gerado
seguindo a prosa do #00 grava `tipo_projeto: "Ferramenta Interna"` / `"Outro"`,
que **falha `ContextSchema.model_validate`** (gate #00→#01 BLOQUEADO) ou — pior —
distorce o roteamento Fast-Track (cujo critério `is_interno_simples` já testava o
literal canônico `"FerramentaInterna"`, nunca casando a prosa). Além disso, o
template inline NÃO tinha frontmatter YAML `---`-delimitado, embora o gate
executável do próprio #00 faça `yaml.safe_load(...split("---")[1])` — expectativa
de frontmatter sem frontmatter.

## Decisão

**1. Unificar o enum com a SSOT (`ContextSchema`).** Todas as menções de
`tipo_projeto` em contexto de enum no #00-Brief passam a listar EXATAMENTE
`CLI | API | SaaS | FerramentaInterna | AgenteIA`. O `Outro` (sem correspondente
no schema) e o `Ferramenta Interna` (com espaço) são eliminados; a inferência do
MODO RETRO passa a emitir o literal canônico.

**2. Pergunta 3 ganha "Agente de IA → AgenteIA".** Cada opção interativa exibe o
valor canônico do enum entre parênteses, tornando o mapeamento prosa→enum
inequívoco para o agente.

**3. Frontmatter YAML canônico no template inline.** O template do passaporte ganha
um bloco `---`-delimitado no topo, com EXATAMENTE os campos do `ContextSchema`
(`nome_projeto`, `slug`, `caminho_projeto`, `tipo_projeto`, `modo_execucao_pipeline`,
`restricoes`, `stack_obrigatoria`, `integracoes_obrigatorias`, `requisitos_seguranca`,
`artefatos`, `pipeline_position`, `run_id`, `schema_version`, `adrs`, `created_at`,
`updated_at`). Esse bloco é a SSOT machine-validável lida por
`ContextSchema.model_validate(...)` e pelo gate executável (`split("---")[1]`); a
seção humana abaixo do segundo `---` permanece como espelho legível.

**4. Fiscalização permanente pelo lint MB-A ([[ADR-048]]).** `prompt_lint`
(`CANONICAL_TIPO_PROJETO = frozenset(TipoProjeto.__args__)`) reporta qualquer
valor de `tipo_projeto` fora do enum. O drift catalogado do #00-Brief (antes 6
findings `warn`) é **queimado para 0**; o teste `test_brief_tipo_projeto_enum`
(MB-J/9.1) trava a coerência e a presença do frontmatter canônico.

**Natureza do "breaking" (honesta).** Por o `ContextSchema` já ser a SSOT canônica,
NÃO há estado persistido legítimo a migrar: qualquer passaporte real já tinha de
satisfazer o schema (que nunca aceitou `Outro`/`Ferramenta Interna`). O ajuste é a
prosa do prompt convergindo para o schema já-canônico — não um *default flip* de
schema (diferente de ADR-050/051). Logo, a "migração 2 camadas" reduz-se à camada
de compat trivial (o schema não muda) + alinhamento do prompt; nenhum dado histórico
precisa de backfill. O teste que afirmava a EXISTÊNCIA do drift
(`test_prompt_lint_catches_known_drifts`) é atualizado para travar o **burn-down**,
preservando a capacidade de detecção via fixture sintética (controle não-vácuo).

Operacionaliza o fechamento de **T1** (enum divergente) para o #00-Brief.

## Alternativas

### Manter a divergência e mapear `Outro`/`Ferramenta Interna` no código
- **Rejeitada:** perpetua T1 e o risco de roteamento Fast-Track errado; adiciona uma
  camada de tradução em vez de uma SSOT única. O lint MB-A continuaria a apontar drift.

### Tipar o enum só no prompt, deixando o `ContextSchema` flexível
- **Rejeitada:** inverteria a SSOT (ADR-004 — o schema Pydantic `extra=forbid` é o
  gate determinístico). O prompt é que deve convergir ao schema, não o contrário.

### Não adicionar frontmatter canônico (manter só a seção humana)
- **Rejeitada:** o gate executável do próprio #00 já pressupõe `split("---")[1]`;
  sem frontmatter o passaporte gerado não é machine-validável de forma robusta.

## Invariantes

- **INV-055-01** — toda menção de `tipo_projeto` em contexto de enum no #00-Brief é
  um subconjunto de `ContextSchema.TipoProjeto`; o lint MB-A reporta 0 findings
  `tipo_projeto` e 0 `error` para o #00-Brief.
- **INV-055-02** — o template inline do passaporte começa com frontmatter YAML
  `---`-delimitado contendo os campos do `ContextSchema`, com `tipo_projeto`
  materializado num membro canônico.
- **INV-055-03** — a pergunta 3 do #00-Brief oferece a opção "Agente de IA" mapeada
  ao literal canônico `AgenteIA`.
- **INV-055-04** — `ContextSchema.TipoProjeto` permanece a SSOT; o prompt nunca
  introduz um valor de enum que o schema não aceite (fiscalizado por ADR-048).

## Consequências positivas

- Elimina a falha de gate #00→#01 e o roteamento Fast-Track errado (T1).
- O passaporte gerado é machine-validável por `ContextSchema` via frontmatter canônico.
- Captura nativa do tipo "Agente de IA" — o caso de uso mais comum desta Pipeline.
- O lint MB-A fiscaliza a coerência prompt↔schema para sempre (burn-down travado por teste).

## Consequências negativas

- Edição coordenada do prompt #00 (enum + pergunta + template) — risco mitigado pelo
  teste `test_brief_tipo_projeto_enum` e pelo gate no-new-drift do lint.
- A seção humana legada do template (campos `projeto`/`versao`) coexiste com o
  frontmatter canônico como espelho legível; a unificação total do corpo humano ao
  schema fica como carry-over v6.x (fora do escopo seguro do MB-J).

## Critério de revisão

Revisar o conjunto de valores de `tipo_projeto` se novos tipos de projeto entrarem
na Pipeline (manter `ContextSchema.TipoProjeto` e o prompt em lockstep, sempre com o
schema como SSOT).

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-J (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
