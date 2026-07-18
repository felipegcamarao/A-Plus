"""test_artifact_inventory_docs_report.py — fix do glob `docs-report` (MB-5).

Carry-over ENGINE do Videos Agent (PR-26/REL-06.6): o `#09-Docs` gerava
`docs-report.md` com nome PLANO (sem sufixo de slug) e o inventário canônico
(`artifact_inventory.build_inventory`) só casava `docs-report-*.md` — o
artefato PRESENTE era reportado como AUSENTE (falso-ausente do #09 no
inventário do Sentinel/Review/Retrospective). Fixture reproduz o layout real.
"""
from __future__ import annotations

from pathlib import Path

from helpers.artifact_inventory import build_inventory


def _projeto(tmp_path: Path) -> Path:
    root = tmp_path / "videos-agent-like"
    root.mkdir()
    (root / "context-videos-agent.md").write_text("passaporte", encoding="utf-8")
    return root


def test_docs_report_nome_plano_e_encontrado(tmp_path):
    """O caso REAL do Videos Agent: docs-report.md (plano) → present=True."""
    root = _projeto(tmp_path)
    (root / "docs-report.md").write_text("# docs report", encoding="utf-8")
    inv = build_inventory(root, "videos-agent-like")
    entry = inv.get("docs-report")
    assert entry is not None and entry.present
    assert entry.paths == ("docs-report.md",)
    assert "docs-report" in inv.present_stems()


def test_docs_report_sufixado_continua_encontrado(tmp_path):
    """Compat: o padrão canônico docs-report-<slug>.md segue casando (o fix é
    ADITIVO — mesmo idioma dos pares context.md/implementation-log.md)."""
    root = _projeto(tmp_path)
    (root / "docs-report-videos-agent.md").write_text("#", encoding="utf-8")
    inv = build_inventory(root, "videos-agent-like")
    entry = inv.get("docs-report")
    assert entry is not None and entry.present
    assert entry.paths == ("docs-report-videos-agent.md",)


def test_ausencia_real_continua_ausente(tmp_path):
    """Controle negativo: sem arquivo algum, o stem segue present=False —
    o fix não inventa presença."""
    inv = build_inventory(_projeto(tmp_path), "videos-agent-like")
    entry = inv.get("docs-report")
    assert entry is not None and not entry.present and entry.paths == ()
