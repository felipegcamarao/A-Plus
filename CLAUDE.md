# CLAUDE.md — Pipeline A+ (C1)

Contexto operacional para sessões do Claude Code neste repositório. **PT-BR obrigatório**
nos artefatos. Este é o **C1** da regra de três camadas: a meta-ferramenta que constrói os
outros projetos (C2 = Camarada; C3 = empresa-alvo). Estado: **v6.2.0** (roadmap
self-improving encerrado 04/07/2026; carry-overs em [DEBT.md](DEBT.md) §8; Q6 — subagents
nativos nunca exercidos em ciclo real — segue aberto).

## Toolchain (a parte não-óbvia)

- **Python:** SEMPRE `.venv\Scripts\python.exe` deste repo (não o do Camarada).
- **Suíte:** só funciona com **CWD=`engine/`**:
  ```powershell
  cd engine
  ..\.venv\Scripts\python.exe -m pytest -c pytest.ini ..\tests -q
  ```
  Piso atual: **1265 passed / 21 skipped / 4 deselected** (evals #00–#12 skipam sem
  `PIPELINE_EVAL_MODE`/`ANTHROPIC_API_KEY`). Cobertura real ~91%; o gate exige só 60%.
- **Gate completo (9 passos):** `powershell -File tools\ci-local.ps1` — espelha
  `.github/workflows/ci.yml` (não há remote; CI é a sequência, não o hosting).
- **apoio-c3** (ferramenta de campo do discovery C3): suíte própria em `apoio-c3/tests`
  (42 testes, stdlib pura) — incluída no gate em 11/07/2026.

## Mapa mínimo

- `engine/` — helpers (33) + schemas Pydantic; imports exigem CWD=engine (fragilidade conhecida).
- `tests/` — suíte (razão teste/código ~1,6:1).
- `.claude/agents/` (8 subagents) + `.claude/skills/` (6 skills) — superfície v6 nativa; runner de ciclo = skill `/pipeline`.
- `ADRs/` — 64 ADRs; wikilinks validados por pre-commit + `helpers._validate_wikilinks`.
- `memory/` — **memória cross-projeto** (Camarada/Slides/Videos gravam AQUI via
  `engine/helpers/_paths.py`); commits de memória se misturam à trilha da engine — acoplamento
  conhecido da auditoria 2026-07.
- `apoio-c3/` — CLI `campo` de registro de discovery (norte 1).
- Workspaces de ciclos encerrados na raiz (`engine-v620/`, `memoria-v610/`, `testes-evals-v560/`,
  `roadmap-self-improving/`, `safetrip/`) — históricos, não editar.

## Avisos de defasagem (auditoria 2026-07-11; correções 2026-07-12)

- **README re-sincronizado à v6.2.0 em 12/07** e manual de uso novo em
  `manual/MANUAL-DE-USO-A-PLUS-v6.2.0.md` (o manual v5 está marcado como superado).
- Os **hooks** de `.claude/settings.json` (ADR-070) tiveram o **formato corrigido em
  12/07** (schema com `type: command` + invocação por caminho de arquivo, CWD-independente);
  scripts validados por execução direta (segredo ⇒ exit 2). Disparo pelo harness em sessão
  NOVA ainda não confirmado — validar na primeira sessão reiniciada.
