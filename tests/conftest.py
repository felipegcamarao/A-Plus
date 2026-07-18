"""conftest raiz da suíte de testes (v5.0.0 / ADR-034 / MB-03).

Carrega ANTES de qualquer conftest de subpasta ou teste. Duas garantias:

1. Coloca `engine/` e `engine/helpers` em sys.path (bootstrap relativo a
   __file__ — não há _paths antes de _paths estar importável).
2. **Imuniza** a suíte contra os self-injects de sys.path legados espalhados em
   ~25 arquivos de teste (ex.: `Path(__file__).resolve().parents[2]`), que no
   layout pós-MB-03 passaram a inserir `A+ AGENTS/` ou `tests/` em sys.path[0] e
   sombreariam os pacotes-fonte `engine/schemas` e `engine/helpers` com os
   subpacotes de teste `tests/schemas` e `tests/helpers`. Importando `schemas` e
   `helpers` AQUI, cedo, fixamos `sys.modules['schemas'|'helpers'] = engine/*`;
   como sys.modules tem precedência sobre sys.path, qualquer insert tardio de
   um teste não reassocia mais esses nomes. (R-01 zero regressão; R-07 _paths
   permanece a SSOT — este conftest só garante a ordem de resolução.)
"""
import sys
from pathlib import Path

import pytest

_ENGINE = Path(__file__).resolve().parent.parent / "engine"  # tests -> A+ AGENTS -> engine
for _p in (str(_ENGINE), str(_ENGINE / "helpers")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Bind eager dos pacotes-fonte para fixar sys.modules antes de qualquer
# self-inject de teste (imunização contra sombreamento tests/{schemas,helpers}).
import helpers  # noqa: E402,F401
import schemas  # noqa: E402,F401


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """v5.6.0 (REL-03.7 — fecha TS-07/RS-TE-004): evals que não rodaram por
    falta de runtime NUNCA somem em skip silencioso — o sumário do pytest
    ganha uma seção explícita listando cada uma e como executá-las."""
    skipped = terminalreporter.stats.get("skipped", [])
    evals = [
        r for r in skipped
        if "PIPELINE_EVAL_MODE" in str(getattr(r, "longrepr", ""))
    ]
    if not evals:
        return
    terminalreporter.section("EVALS NAO EXECUTADAS (TS-07 — nunca silencioso)")
    terminalreporter.write_line(
        f"{len(evals)} teste(s) de eval nao rodaram por falta de runtime. "
        "Defina PIPELINE_EVAL_MODE=claude-code (quota local, $0) ou "
        "ANTHROPIC_API_KEY para executa-los:"
    )
    for r in evals:
        terminalreporter.write_line(f"  - {r.nodeid}")


@pytest.fixture
def workspace_mock(tmp_path, monkeypatch):
    """Fábrica canônica de workspace-mock (v5.6.0 / REL-03.3 / RS-TE-007).

    SSOT do setup que antes vivia inline em cada teste (marker + monkeypatch de
    `find_workspace_root` + cross-projeto + scaffold de fases). Parametrizável:

        ws = workspace_mock()                         # só marker + monkeypatch
        ws = workspace_mock(cross_project=True)       # + memory/ + engine/safelog.jsonl
        ws = workspace_mock(scaffold="meu-slug")      # + History-<slug>/ (13 fases
                                                      #   via ensure_project_scaffold —
                                                      #   o nº vem de PHASE_LABELS, SSOT)

    Retorna namespace com `.root` (raiz com marker), `.repo` (A+ AGENTS/ mock),
    `.slug` e `.phase_dir(fase)` (atalho para helpers._paths.phase_dir do slug).
    Tudo em tmp_path — nunca toca marker/safelog/memory reais (RS-TE-007).
    """
    from types import SimpleNamespace

    import helpers._paths as _paths_mod

    def _build(*, cross_project: bool = False, scaffold: str | None = None):
        (tmp_path / ".workspace-marker.json").write_text("{}", encoding="utf-8")
        monkeypatch.setattr(
            _paths_mod, "find_workspace_root", lambda *a, **k: tmp_path
        )
        repo = tmp_path / "A+ AGENTS"
        if cross_project:
            (repo / "memory").mkdir(parents=True, exist_ok=True)
            (repo / "memory" / "patterns.md").write_text("# patterns", encoding="utf-8")
            (repo / "engine").mkdir(parents=True, exist_ok=True)
            (repo / "engine" / "safelog.jsonl").write_text(
                '{"run_id":"x"}\n', encoding="utf-8"
            )
        if scaffold is not None:
            _paths_mod.ensure_project_scaffold(scaffold)
        return SimpleNamespace(
            root=tmp_path,
            repo=repo,
            slug=scaffold,
            phase_dir=(
                (lambda fase: _paths_mod.phase_dir(scaffold, fase))
                if scaffold is not None
                else None
            ),
        )

    return _build


@pytest.fixture(autouse=True)
def crossproject_safelog_dir(tmp_path, monkeypatch):
    """v5.2.0 / MB-03 (ADR-041 — gap #3): isola o destino CROSS-PROJETO do safelog.

    Após o desacople do gap #3, `auto_handoff.emit`/`emit_terminal` roteiam o
    safelog para `safelog_dir()` (engine/). Sem isolamento, CADA teste que invoca
    `emit` gravaria no `engine/safelog.jsonl` REAL — poluindo telemetria e sujando
    a árvore git (violando o espírito de R-01). Esta fixture autouse redireciona
    `helpers.auto_handoff.safelog_dir` para um diretório tmp por-teste, mantendo
    a suíte hermética. Retorna o diretório redirecionado para asserts explícitos
    (ex.: smoke do gap #3 — GR-V52-04). Patch best-effort: nunca quebra a coleta.

    2026-07-12 (trilha do security-hook — ADR-070): também redireciona
    `helpers._paths.safelog_dir`. Com "security-hook" no Literal AGENT_NAMES a
    trilha do hook passou a PERSISTIR; sem este patch, todo teste que dispara
    `_security_hook._log_detection` (test_security_hook, T1H/T5H) gravaria no
    `engine/safelog.jsonl` real. Não afeta `tests/helpers/test_paths.py`: lá o
    `safelog_dir` é importado por nome (binding próprio, resolve o original).
    """
    xproj = tmp_path / "_xproject_safelog"
    xproj.mkdir(parents=True, exist_ok=True)
    try:
        import helpers._paths as _paths_mod  # noqa: PLC0415
        import helpers.auto_handoff as _ah  # noqa: PLC0415

        monkeypatch.setattr(_ah, "safelog_dir", lambda: xproj, raising=False)
        monkeypatch.setattr(_paths_mod, "safelog_dir", lambda: xproj, raising=False)
    except Exception:  # pragma: no cover — best-effort
        pass
    return xproj
