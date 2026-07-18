"""Portabilidade do workspace (v5.6.0 / REL-03.8 — fecha TS-12).

Prova que `find_workspace_root()` e os resolvers de `_paths` funcionam quando o
workspace vive em paths "hostis": com ESPAÇOS, com ACENTOS e com mix de
caracteres legais exóticos (parênteses, '#', '+'). Cada layout monta um
workspace-fixture completo em tmp_path e exercita resolução + scaffold + o gate
de zero-poluição (scan real sobre o layout).

LIMITAÇÃO DOCUMENTADA (aceite REL-03.8): o cenário "outra unidade de disco"
não é testável hermeticamente aqui — exigiria um segundo volume (subst/admin)
inexistente no runner. A resolução por marker é relativa-ao-arquivo (sobe
`Path.parents`), sem nenhuma âncora de unidade; os 3 layouts abaixo cobrem as
classes de falha reais de path (quoting/encoding/normalização).
"""
from __future__ import annotations

import pytest

import helpers._paths as _paths_mod
from helpers._zero_poluicao import find_phase_artifact_orphans

_SLUG = "fixture-portavel"

LAYOUTS = [
    pytest.param("pasta com espacos no caminho", id="espacos"),
    pytest.param("acentuação-çãé-übér", id="acentos"),
    pytest.param("mix (v5.6) #país+lab", id="mix-exotico"),
]


def _montar_workspace(base):
    """Workspace mínimo real: marker na raiz + árvore engine/ para o climb."""
    deep = base / "A+ AGENTS" / "engine" / "helpers"
    deep.mkdir(parents=True, exist_ok=True)
    (base / ".workspace-marker.json").write_text("{}", encoding="utf-8")
    return deep


@pytest.mark.parametrize("layout", LAYOUTS)
def test_find_workspace_root_resolve_em_path_hostil(tmp_path, layout):
    """O climb por marker acha a raiz correta partindo de subpasta funda,
    independente de espaços/acentos/exóticos no caminho."""
    root = tmp_path / layout
    deep = _montar_workspace(root)
    found = _paths_mod.find_workspace_root(start=deep)
    assert found == root


@pytest.mark.parametrize("layout", LAYOUTS)
def test_resolvers_e_scaffold_em_path_hostil(tmp_path, monkeypatch, layout):
    """Resolvers puros + ensure_project_scaffold criam e resolvem TODAS as
    fases da SSOT sob o path hostil; leitura/escrita UTF-8 funciona."""
    root = tmp_path / layout
    _montar_workspace(root)
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: root)

    created = _paths_mod.ensure_project_scaffold(_SLUG)
    assert len(created) == len(_paths_mod.PHASE_LABELS)
    for fase_id, d in created.items():
        assert d.is_dir(), f"fase {fase_id} não criada em path hostil: {d}"
        assert str(root) in str(d)

    # Escrita + leitura de artefato com conteúdo acentuado no path hostil.
    art = _paths_mod.phase_dir(_SLUG, "00-brief") / f"context-{_SLUG}.md"
    art.write_text("# passaporte — conteúdo açentuado çãé\n", encoding="utf-8")
    assert "açentuado" in art.read_text(encoding="utf-8")


@pytest.mark.parametrize("layout", LAYOUTS)
def test_gate_zero_poluicao_roda_em_path_hostil(tmp_path, monkeypatch, layout):
    """O gate de zero-poluição executa e MORDE igualmente num path hostil:
    fixture limpa → 0 órfãos; artefato plantado na raiz plana → detectado."""
    root = tmp_path / layout
    _montar_workspace(root)
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: root)
    _paths_mod.ensure_project_scaffold(_SLUG)

    proj = _paths_mod.project_dir(_SLUG)
    (_paths_mod.phase_dir(_SLUG, "01-brainstorm") / f"escopo-{_SLUG}.md").write_text(
        "# escopo", encoding="utf-8"
    )
    assert find_phase_artifact_orphans(proj) == []

    # Controle negativo: o gate continua mordendo em path hostil.
    leak = proj / f"context-{_SLUG}.md"
    leak.write_text("# vazou", encoding="utf-8")
    orphans = find_phase_artifact_orphans(proj)
    assert leak in orphans
