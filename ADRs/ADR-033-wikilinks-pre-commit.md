# ADR-033 — Convenção wikilinks `[[..]]` opt-in + `_validate_wikilinks` + git pre-commit

**Status:** Aceito | **Data:** 2026-05-28 | **Pipeline:** A+ v4.5.0 | **Aceito em:** 2026-05-29 (pós-Sentinel Audit #10, passo 14.8)
**Canonizado em:** v4.5.0 (Bloco 13 passo 13.8 — promovido com Status=Proposto; **flipado para Aceito no passo 14.8 após Audit #10 ratificado** — subscore 2.7.4=9.5 confirma meta-harness wikilinks resolvíveis — respeitando cronologia §13)
**Refina / Replica:** [[ADR-032]] (Obsidian é LENTE — wikilinks alimentam Graph view sem mudar SSOT) · [[ADR-021]] (Claude Code primário — CI/pre-commit re-clonáveis)
**Esboço original:** `History/drafts/ADR-033-wikilinks-pre-commit-draft.md` (2026-05-28) — numeração planejada ADR-031, **renumerada para ADR-033** (DEC-PA-13.02, bump +2; slots ADR-030/031 ocupados por `agente-observability`/`agente-docs` no Bloco 13).

---

## Contexto

Cross-references no workspace usam `[texto](path)` (Markdown puro). Esse formato:

- **não vira backlink** no Obsidian (Graph view + painel Backlinks ficam cegos);
- exige **grep manual** ao refatorar/renomear um ADR;
- um link quebrado é **silencioso** em Markdown puro (nenhum erro até alguém clicar).

Com a Camada Obsidian operacional ([[ADR-032]]), wikilinks `[[ADR-NNN]]`
alimentam Graph view + Backlinks nativos. Mas reescrever todos os legados é
arriscado (regex sobre centenas de `.md` + viola cláusula §13.5 "legados
intactos"). É preciso uma política **opt-in para novos** + um validador
automatizado + um gate que não seja silenciosamente bypassável.

Métrica de oportunidade (escopo §10.3): **M45-D** — ≥70% dos ADRs com ≥1
backlink resolvível em 30 dias pós-release.

---

## Decisão

1. **Política OPT-IN para NOVOS** — artefatos canônicos criados pós-v4.5.0
   (ADRs / sub-planos / retrospectives) DEVEM usar `[[ADR-NNN]]` / `[[RS-NNN]]` /
   `[[WF-NN]]`. Legados PERMANECEM sem rewrite (cláusula §13.5 / §6.4.5).
2. **Helper canônico `helpers/_validate_wikilinks.py`** (Python stdlib only —
   `re` / `pathlib` / `subprocess` / `argparse`) é a fonte única de verdade da
   validação: parser regex `\[\[([^\]\n]+)\]\]` (ignora fenced ```...``` + inline
   `code`) + resolução cross-pasta em `ADRs/` + `agents/` +
   `plano-implementacao-*/` + `memory/` + raiz. 3 modos CLI:
   `--all` / `--staged` / `--scope=new`.
3. **Git pre-commit hook OPT-IN** (`tools/git-hooks/pre-commit.sample`) invoca
   `--staged --scope=new` — bloqueia apenas wikilinks quebrados em arquivos NOVOS.
4. **CI roda `--all` MANUALMENTE** (RS-PA-011) — não bypassável via `--no-verify`
   (CI não usa git hooks). Template `.github/workflows/validate-wikilinks.yml` +
   `docs/ci-setup.md` (4 CIs).
5. **Flag `--scope=new`** mitiga R-06: legados em `wikilinks-baseline.txt` são
   ignorados — devs editando arquivos legados com wikilink quebrado pré-existente
   NÃO são bloqueados.

---

## Alternativas

### Migração automática `[link](path)` → `[[link]]` em legados

- Ganho imediato de backlinks em todo o histórico.
- **Rejeitado** porque (a) regex sobre centenas de `.md` é arriscado (falsos
  positivos em URLs/code); (b) viola cláusula §13.5 (legados intactos) + §14.

### Sem pre-commit (validar só no CI)

- Menos fricção local.
- **Rejeitado** porque wikilink quebrado vira bug latente até o CI rodar; o
  pre-commit dá feedback imediato (e é opt-in, sem overhead via `--scope=new`).

### Wikilinks OBRIGATÓRIOS também em legados

- Consistência total.
- **Rejeitado** porque quebra backward-compat (cláusula §6.4.5 / §13.10) e
  geraria centenas de commits de rewrite ruidosos.

---

## Invariantes

- **INV-033-01** — Wikilinks `[[ADR-NNN]]` / `[[RS-NNN]]` / `[[WF-NN]]` são
  **OPT-IN para NOVOS** artefatos canônicos (pós-v4.5.0).
- **INV-033-02** — **Legados pré-v4.5.0 NÃO são reescritos** (cláusula §6.4.5 —
  preserva backward-compat §13.10).
- **INV-033-03** — `helpers/_validate_wikilinks.py` é a **fonte única** da
  validação (parser regex + resolução cross-pasta em 4 árvores + raiz).
- **INV-033-04** — Git pre-commit hook é **OPT-IN** (`cp tools/git-hooks/pre-commit.sample
  .git/hooks/pre-commit`); bypass via `--no-verify` é desencorajado e registrado.
- **INV-033-05** — CI roda `--all` **MANUALMENTE** além do pre-commit (RS-PA-011 —
  não bypassável). Flag `--scope=new` mitiga R-06.

---

## Consequências positivas

- **M45-D** viável: backlinks resolvíveis alimentam Graph view + painel Backlinks.
- Graph view operacional ([[ADR-032]] depende desta convenção para arestas ricas).
- Pre-commit **sem overhead** em devs editando legados (`--scope=new`).
- Validador stdlib only — zero deps novas (pip-audit preservado); CI-friendly (exit 0/1).

---

## Consequências negativas

- +1 helper novo (`_validate_wikilinks.py` ~280 LOC) + 13 testes pytest.
- Pre-commit pode bloquear um commit legítimo com wikilink quebrado em arquivo
  NOVO — **mitigado** por mensagem clara apontando `arquivo:linha:target`.
- Resolução de `RS-`/`WF-` depende de `rs-log.md`/`workflows.md` existirem; quando
  ausentes, o helper degrada para busca cross-pasta / retorna None (documentado).

---

## Custo PD

- **Estimado:** 1.2-1.6 PD (sub-plano Bloco 12 / 12-obsidian-wikilinks.md §estimativa).
- **Real (sessão única Opus 4.8 HÍBRIDO POLISH-DRIVEN):** parte do cohort v4.5.0
  Blocos 09-12; smoke de pre-commit ao vivo diferido (workspace ainda não é git —
  ver carry-overs). `sh -n` do hook + 13 testes pytest verdes.

---

## Rollback

1. **Relaxar pre-commit para warning-only** — alterar o hook para `exit 0` sempre
   (apenas imprime quebrados) se bloquear ≥3 commits/semana com legados.
2. **Desabilitar o hook** — remover `.git/hooks/pre-commit` (zero impacto SSOT).
3. **Remover a camada inteira** — `_validate_wikilinks.py` + testes + workflow YAML
   + `docs/ci-setup.md` + esboço; wikilinks novos viram cross-refs legados naturais
   (Obsidian é LENTE — [[ADR-032]] INV-032-01). Decisão registrada em `CHANGELOG.md`.

---

## Critério de revisão

O ADR-033 é re-avaliado em **6 meses** (2026-11-28) ou antes se:

- **M45-D < 70%** (ADRs com backlink resolvível) — investigar adesão à convenção;
- o pre-commit **bloquear ≥3 commits/semana** por causa de legados — relaxar para
  warning-only (cláusula de Rollback #1);
- o workspace virar multi-developer — considerar promover o hook para
  `.pre-commit-config.yaml` (framework pre-commit) — CO-V45-12-03.

Confirmação canônica no **Sentinel Audit #10** (subscore 2.7.4 inclui
meta-harness automation = wikilinks resolvíveis).

---

*ADR promovido por: `04-Executor-Agent` em Bloco 13 passo 13.8 — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação operador: <operador> / 2026-05-29 aprovou PROMOÇÃO com **Status=Proposto** (AskUserQuestion — "Promover c/ Status=Proposto").*
*FLIP para **Aceito**: <operador> / 2026-05-29 ratificou no passo 14.8 após Sentinel Audit #10 verde (Dim 2.7=9.305 ≥9.25 · 2.7.4=9.5 ≥9.5), respeitando a cronologia §13 (gate R-03 / [[ADR-015]]).*
