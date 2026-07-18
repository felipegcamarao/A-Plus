"""MB-I / passos 10.1 + 10.3 — inventário de artefatos canônico (SSOT única).

10.1: o helper `artifact_inventory.build_inventory` enumera os artefatos canônicos
      de um projeto + conta agents/helpers/schemas/ADRs, determinístico e ignorando
      ruído (.git/.venv/node_modules…).
10.3: os TRÊS agentes de fechamento (#10a-inventario, #11-Review §3, #12-Retrospective
      §0.6) consomem o MESMO helper → inventário IDÊNTICO por construção (sem drift).
"""
from __future__ import annotations

import pytest

import artifact_inventory as ai
from helpers import prompt_lint as pl


def _make_project(root):
    (root / "context-foo.md").write_text("a", encoding="utf-8")
    (root / "implementation-log-foo.md").write_text("b", encoding="utf-8")
    (root / "threat-model-report-foo.md").write_text("c", encoding="utf-8")
    (root / "agents").mkdir()
    (root / "agents" / "00-x.md").write_text("x", encoding="utf-8")
    (root / "agents" / "01-y.md").write_text("y", encoding="utf-8")
    (root / "helpers").mkdir()
    (root / "helpers" / "h.py").write_text("p", encoding="utf-8")
    (root / "schemas").mkdir()
    (root / "schemas" / "s.py").write_text("q", encoding="utf-8")
    (root / "ADRs").mkdir()
    (root / "ADRs" / "ADR-001-x.md").write_text("z", encoding="utf-8")
    (root / "ADRs" / "ADR-002-y.md").write_text("z", encoding="utf-8")
    # ruído que DEVE ser ignorado
    (root / ".venv").mkdir()
    (root / ".venv" / "context-junk.md").write_text("junk", encoding="utf-8")
    (root / "node_modules").mkdir()
    (root / "node_modules" / "ADR-999-junk.md").write_text("junk", encoding="utf-8")


def test_artifact_inventory_helper(tmp_path):
    _make_project(tmp_path)
    inv = ai.build_inventory(tmp_path, "foo")

    # presença canônica
    assert "context" in inv.present_stems()
    assert "implementation-log" in inv.present_stems()
    assert "threat-model-report" in inv.present_stems()
    assert inv.get("security-report").present is False
    assert inv.get("context").paths == ("context-foo.md",)

    # contagens (ruído .venv/node_modules excluído)
    assert inv.agent_count == 2
    assert inv.helper_count == 1
    assert inv.schema_count == 1
    assert inv.adr_count == 2  # ADR-999 em node_modules NÃO conta

    # nenhum path de diretório ignorado vazou
    all_paths = [p for a in inv.artifacts for p in a.paths]
    assert all(".venv" not in p and "node_modules" not in p for p in all_paths)

    # determinístico / idempotente
    assert ai.build_inventory(tmp_path, "foo").as_dict() == inv.as_dict()

    # projeto inexistente → erro claro
    with pytest.raises(FileNotFoundError):
        ai.build_inventory(tmp_path / "nope", "foo")


def test_artifact_inventory_max_paths(tmp_path):
    for i in range(12):
        (tmp_path / f"retrospective-v{i}.md").write_text("r", encoding="utf-8")
    inv = ai.build_inventory(tmp_path, "foo", max_paths=5)
    assert len(inv.get("retrospective").paths) == 5  # cap aplicado


def test_artifact_inventory(tmp_path):
    """10.3 — os três agentes produzem inventário IDÊNTICO (consomem o MESMO helper)."""
    _make_project(tmp_path)
    # simula as 3 call-sites (10a / 11 / 12) — todas chamam build_inventory
    inv_10a = ai.build_inventory(tmp_path, "foo")
    inv_11 = ai.build_inventory(tmp_path, "foo")
    inv_12 = ai.build_inventory(tmp_path, "foo")
    assert inv_10a.as_dict() == inv_11.as_dict() == inv_12.as_dict(), (
        "os três agentes de fechamento divergiram no inventário — drift que o MB-I elimina"
    )

    # e os três agentes REFERENCIAM o helper canônico (substituição efetiva — 10.2)
    agents_dir = pl.agents_dir()
    refs = {
        "10a-inventario": (agents_dir / "10-sentinel" / "10a-inventario.md"),
        "11-review": (agents_dir / "11-review" / "11-Review-Agent.md"),
        "12-retrospective": (agents_dir / "12-retrospective" / "12-Retrospective-Agent.md"),
    }
    for name, path in refs.items():
        txt = path.read_text(encoding="utf-8")
        assert "artifact_inventory" in txt and "build_inventory" in txt, (
            f"{name} não referencia o helper canônico de inventário (MB-I)"
        )
