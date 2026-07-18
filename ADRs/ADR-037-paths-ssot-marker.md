# ADR-037 — `_paths.py` como SSOT de caminhos ancorada em `.workspace-marker.json` (resolvers completos; warning em memória ausente) — canonizado retroativamente em v5.2.1

**Status:** Aceito (canonizado retroativamente em v5.2.1) | **Data:** 2026-05-29 | **Pipeline:** A+ v5.0.0
**Refina / Replica:** [[ADR-034]] (taxonomia top-level — os resolvers a materializam) · fundamenta [[ADR-040]] (resolvers de projeto/fase) e [[ADR-041]] (`safelog_dir()`)
**Atualizada por:** [[ADR-043]] (v5.3.0 — o marker âncora passa para a RAIZ de `A+ AGENTS`; os resolvers usam `WORKSPACE_SUBDIR`/`_aplus_root()` em vez do literal `"A+ AGENTS"`, mantendo os alvos absolutos IDÊNTICOS)
**Proveniência:** decisão v5.0.0 (2026-05-29), pointer em `memory/tech-decisions.md:22`; refina a SSOT de caminhos da v3.0.0 (ADR-003). **Backfill Nygard físico** em v5.2.1 (fecha parte de GAP-NEW-096).

---

## Contexto

Paths absolutos **hardcoded** espalhados em agentes/helpers eram frágeis a mover o repo
(violavam R-07). A decisão de centralizar a resolução de caminhos foi registrada só
como pointer. Este ADR **precede e fundamenta** [[ADR-040]]/[[ADR-041]]/[[ADR-042]].

---

## Decisão

`_paths.py` é a **SSOT de caminhos**, ancorada em `.workspace-marker.json` via
`find_workspace_root()` (sobe a árvore de diretórios até achar o marker). Expõe
**resolvers completos** (`engine_dir` / `agents_dir` / `memory_dir` / `adrs_dir` /
`history_dir` / `tests_dir` / `templates_dir` / …). Emite um **warning** explícito
quando `memory/` está ausente (`memory_dir_or_warn()`) em vez de **falhar duro**
(degradação graciosa — matou o fallback silencioso que degradava #06-security e
#09-docs). **PROIBIDO** hardcodar path absoluto de output.

---

## Alternativas

### Variáveis de ambiente por path
- **Rejeitada:** configuração externa frágil/esquecível; o marker no repo é
  auto-descobrível e versionado.

---

## Invariantes

- **INV-037-01** — `find_workspace_root()` é a única âncora de caminhos (via
  `.workspace-marker.json`); nenhum path absoluto de output é hardcoded (R-07).
- **INV-037-02** — Memória ausente emite **`RuntimeWarning`** (degradação graciosa),
  nunca falha dura; a mensagem contém só o caminho — nunca conteúdo/segredo (ADR-006).
- **INV-037-03** — Todos os resolvers derivam de `find_workspace_root()` — repo
  relocável de um único ponto.
- **INV-037-04** — (v5.3.0 / [[ADR-043]]) O `.workspace-marker.json` vive na RAIZ de
  `A+ AGENTS` (workspace self-contained); os resolvers compõem via `WORKSPACE_SUBDIR`
  (vazio) + `_aplus_root()`, sem o literal `"A+ AGENTS"` — alvos absolutos IDÊNTICOS.

---

## Consequências positivas

- Repo é **relocável**; um único ponto resolve todos os caminhos (anti-drift).

---

## Consequências negativas

- Todos os callers acoplam a `_paths` (intencional — é o objetivo SSOT do R-07).

---

## Custo PD

- **Estimado:** parte da reestruturação v5.0.0 (resolvers + warning + migração de
  call-sites).
- **Real (v5.0.0):** GR-50 9/9 PASS; `test_paths.py` (incl. anti-hardcode
  `test_paths_source_has_no_hardcoded_vscode_path`) verde. Canonização Nygard
  retroativa em v5.2.1 = custo marginal.

---

## Rollback

1. Reintroduzir paths absolutos hardcoded (viola R-07 — desencorajado; o teste
   anti-hardcode falharia).
2. Substituir o marker por env vars por path (alternativa rejeitada) — registrado em
   `CHANGELOG.md`.

---

## Critério de revisão

Revisar se o marker precisar de **múltiplas raízes** (mono-repo) ou se um resolver novo
for exigido a cada projeto (sinal de que a SSOT precisa de parametrização).

---

*ADR canonizado retroativamente por: `04-Executor-Agent` em Bloco MB-01 — Pipeline A+ v5.2.1. Decisão original: v5.0.0, 2026-05-29 (pointer em `memory/tech-decisions.md:22`).*
