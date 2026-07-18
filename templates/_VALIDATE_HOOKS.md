# Validate Hooks — Pattern Triádico: Templater + memory_writer + _validate_handoff

> Documentação canônica do fluxo de captura assistida da Pipeline A+ via Obsidian.
> Obsidian é **LENTE, não SSOT** ([[ADR-032]]). Os Templates em `Templates/`
> SUGEREM estrutura; a gravação real é responsabilidade de `memory_writer`; a
> validação pré-gravação é responsabilidade de `_validate_handoff`.

Este documento explica como os 5 templates Templater (`passaporte.md`,
`escopo.md`, `threat-model.md`, `sub-plano.md`, `retrospective.md`) se encaixam
no SSOT canônico sem nunca substituí-lo.

---

## 1. PRINCÍPIO

O pattern triádico é: **Templater preenche → operador edita → `_validate_handoff`
valida → `memory_writer` grava (quando aplicável)**.

- **[[ADR-032]]** — "Obsidian é LENTE, NÃO SSOT". O `.md` no disco + git +
  `memory_writer` permanecem a fonte única de verdade. Templates apenas reduzem a
  fricção de capturar artefatos com a estrutura correta.
- **Cláusula §13.6** — `memory_writer` é o **SSOT de escrita** em
  `memory/*.md`. Obsidian Templates SUGEREM; **gravação real exige
  helper**. Nenhum template escreve direto em `memory/`.
- **RS-PA-003 (crítico v4.5)** — um artefato sem `hash_content` válido (SHA-256,
  64 chars hex) faz `MemoryEntrySchema.model_validate` **falhar**; a gravação via
  `memory_writer.append_entry(...)` é **bloqueada**. O smoke adversarial (passo
  10.7) prova essa barreira.

---

## 2. EXEMPLOS POR TEMPLATE

### 2.1 passaporte.md → ContextSchema
- **Input (`tp.system.prompt`):** `Slug (kebab-case)`, `Nome do projeto`, `Tipo de projeto`.
- **Output:** `memory/context-<slug>.md`.
- **Comando:** `python -m helpers._validate_handoff "./memory/context-<slug>.md" ContextSchema`
- **Esperado:** `ok=True` (ou lista de campos faltantes/inválidos).
- **Próximo passo:** `memory_writer.append_entry(category='projetos', title=<projeto>, body=<corpo>, tags=['passaporte'], source_path=<path>)`.

### 2.2 escopo.md → EscopoSchema
- **Input:** `Slug`, `Nome do projeto`, `Versão alvo inicial/final`, `Tamanho`.
- **Output:** `escopo-<slug>.md` (raiz do workspace).
- **Comando:** `python -m helpers._validate_handoff "./escopo-<slug>.md" EscopoSchema`
- **Esperado:** `ok=True`.
- **Próximo passo:** consumido por **#03-Plan-Agent** (não vai para `memory/`).

### 2.3 threat-model.md → ThreatModelSchema
- **Input:** `Slug`, `Modo` (Simplificado|Completo).
- **Output:** `threat-model-<slug>.md` (raiz).
- **Comando:** `python -m helpers._validate_handoff "./threat-model-<slug>.md" ThreatModelSchema`
- **Esperado:** `ok=True`.
- **Próximo passo:** consolidar RS no escopo; patterns/antipatterns de segurança → `memory_writer.append_entry(...)`.

### 2.4 sub-plano.md → SubPlanoSchema
- **Input:** `Ordem (1-16)`, `Bloco temático`, `Passos cobertos`, `Estimativa`, `Versão alvo`.
- **Output:** `plano-implementacao-<slug>/NN-<bloco>.md`.
- **Comando:** `python -m helpers._validate_handoff "./plano-implementacao-<slug>/NN-<bloco>.md" SubPlanoSchema`
- **Esperado:** `ok=True`.
- **Próximo passo:** atualizar `00-INDEX.md` (validado pelo gate da fase plan do orquestrador `/pipeline` — `_cycle_gate`) e validar cada `NN-<bloco>.md` com o comando acima (R-10). O smoke em lote `_smoke_subplanos` foi APOSENTADO no MB-8 v6.2.0 (uso zero medido; snapshot em `History/helpers-aposentados-v620/`). Se a entry derivada for para `memory/`, use `memory_writer.append_entry(...)`.

### 2.5 retrospective.md → RetrospectiveSchema
- **Input:** `Slug`, `Versão release`.
- **Output:** `retrospective-<slug>-v<N>.md` (raiz).
- **Comando:** `python -m helpers._validate_handoff "./retrospective-<slug>-v<N>.md" RetrospectiveSchema`
- **Esperado:** `ok=True`.
- **Próximo passo:** lições → `memory_writer.append_entry(category=<patterns|antipatterns|tech-decisions|workflows>, ...)`.

---

## 3. TROUBLESHOOTING — 3 CENÁRIOS

### 3.1 Variável Templater não preencheu (R-04)
- **Sintoma:** o arquivo gerado contém `<% tp.* %>` literal não-expandido.
- **Causa:** plugin Templater desabilitado/desatualizado, ou template aberto sem a hotkey apropriada.
- **Solução:** confirmar Templater ≥2.0 ativo (MANUAL §18.2); habilitar "user scripts"; acionar via `Ctrl+P → Templater: Create new note from template`.

### 3.2 `_validate_handoff` retorna `ok=False`
- **Sintoma:** o helper aponta erros Pydantic.
- **Causa:** campo obrigatório ausente, tipo inválido, ou `hash_content` vazio.
- **Solução:** editar o arquivo conforme o schema-alvo, recomputar `hash_content` se aplicável, e re-rodar.

### 3.3 `memory_writer` bloqueia a gravação (RS-PA-003)
- **Sintoma:** `MemoryEntrySchema.model_validate` raise em `memory_writer.append_entry`.
- **Causa:** `hash_content` ausente/inválido, campo extra (`extra=forbid` LITERAL — R-06), ou `title` > limite.
- **Solução:** validar via `_validate_handoff` antes; `memory_writer` é SSOT e **não negocia** (cláusula §13.6). É o comportamento correto, não um bug.

---

## 4. RELAÇÃO COM CLÁUSULAS §13

| Cláusula | Como este pattern a fiscaliza |
|---|---|
| **§13.1** (Obsidian é LENTE) | Templates não escrevem no vault; apenas geram `.md` para o operador editar/validar ([[ADR-032]]). |
| **§13.6** (memory_writer SSOT) | Gravação em `memory/` só via `memory_writer.append_entry`; templates SUGEREM. Bloco "§13.6 AVISO INVIOLÁVEL" presente nos 5 templates. |
| **§13.7** (SafeLog inalterado) | Templates não emitem dados sensíveis; nenhum campo PROIBIDO (`extra=forbid` R-06) é introduzido. |
