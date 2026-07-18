"""ADR-057 (v5.5.0 / REL-02.2) — Gate de prefixos efêmeros-de-ciclo.

Idioma de baseline (como caps ADR-027 / G-a): ocorrência efêmera NOVA sem
qualificador de ciclo em doc permanente = FALHA; o estoque histórico fica
baselinado com proveniência em `fixtures/ephemeral_prefix_baseline.json`
(o baseline só pode DIMINUIR — INV-057-02). Controle negativo sintético
prova que o gate MORDE.
"""
from __future__ import annotations

import json
from pathlib import Path

from helpers import prompt_lint as pl

BASELINE_FILE = Path(__file__).parent / "fixtures" / "ephemeral_prefix_baseline.json"


def _baseline() -> set[str]:
    return set(json.loads(BASELINE_FILE.read_text(encoding="utf-8"))["occurrences"])


def test_no_new_unqualified_ephemeral_citation():
    """INV-057-03: nenhuma citação efêmera NOVA sem qualificador de ciclo."""
    findings = pl.check_ephemeral_prefixes(baseline=_baseline())
    assert not findings, (
        "citação efêmera nova sem qualificador de ciclo (adicione vX.Y.Z / "
        "REL-NN / 'ciclo <slug>' na linha):\n"
        + "\n".join(f.as_diff() for f in findings)
    )


def test_baseline_only_shrinks():
    """INV-057-02 (FreezingArchRule): todo item do baseline ainda existe na
    árvore OU deve ser removido do baseline (minimalidade — o baseline não
    acumula entradas mortas que mascarariam regressão futura)."""
    current = pl.collect_ephemeral_occurrences()
    stale = _baseline() - current
    assert not stale, (
        f"itens do baseline que já não existem (remova-os do baseline): {sorted(stale)}"
    )


def test_qualifier_legitimates_citation(tmp_path):
    """Uma citação efêmera COM qualificador de ciclo na linha não gera finding."""
    d = tmp_path / "agents"
    d.mkdir()
    (d / "ok.md").write_text(
        "Fechado por MB-77 no ciclo excelencia (v9.9.9).", encoding="utf-8"
    )
    assert pl.collect_ephemeral_occurrences(tmp_path) == set()


def test_negative_control_detects_new_unqualified(tmp_path):
    """Corpus sintético com efêmera órfã DEVE ser detectado (gate não-vácuo)."""
    d = tmp_path / "agents"
    d.mkdir()
    (d / "fake.md").write_text("Resolve o GAP-777 conforme combinado.", encoding="utf-8")
    occ = pl.collect_ephemeral_occurrences(tmp_path)
    assert occ == {"agents/fake.md::GAP-777"}
    findings = pl.check_ephemeral_prefixes(tmp_path, baseline=frozenset())
    assert [f.value for f in findings] == ["GAP-777"]
    assert findings[0].severity == "error"


def test_composite_tokens_are_not_false_positives(tmp_path):
    """`R-OBS-01` (regra perpétua) não é `OBS-01`; `GR-V52-09` não é órfão de
    lookbehind — precisão do EPHEMERAL_TOKEN_RE."""
    d = tmp_path / "docs"
    d.mkdir()
    (d / "x.md").write_text("Aplica R-OBS-01 e R-OBS-02 sem tocar em nada.", encoding="utf-8")
    assert pl.collect_ephemeral_occurrences(tmp_path) == set()


def test_changelog_and_adrs_are_exempt(tmp_path):
    """CHANGELOG e ADRs/ ficam FORA da varredura por design (ADR-057)."""
    (tmp_path / "CHANGELOG.md").write_text("MB-99 sem qualificador.", encoding="utf-8")
    a = tmp_path / "ADRs"
    a.mkdir()
    (a / "ADR-900-fake.md").write_text("GAP-901 sem qualificador.", encoding="utf-8")
    assert pl.collect_ephemeral_occurrences(tmp_path) == set()
