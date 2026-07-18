"""REL-02.8 (v5.5.0) — SSOT da sequência canônica de agentes (fecha GV-07).

Contagens e posições derivam de PHASE_LABELS (ADR-067) — nenhum literal de
quantidade/número de fase aqui (REL-04/C1).

CÓDIGO é a fonte (`PHASE_LABELS` + `SEQUENCE_SPEC` → `render_sequence_table()`):
o README contém a tabela RENDERIZADA (byte-idêntica) e o MANUAL apenas
REFERENCIA o README (nunca duplica). Editar a sequência exige tocar 1 fonte —
qualquer drift manual quebra aqui.
"""
from __future__ import annotations

import helpers._paths as _paths
from config import PHASE_LABELS  # SSOT de layout (ADR-075) — consumo direto da config
from helpers._docs_generator import (
    SEQUENCE_SPEC,
    render_sequence_rows,
    render_sequence_table,
)


def _read(rel: str) -> str:
    return (_paths._aplus_root() / rel).read_text(encoding="utf-8", errors="replace")


def test_spec_keys_mirror_phase_labels():
    """A SSOT auxiliar (SEQUENCE_SPEC) espelha EXATAMENTE PHASE_LABELS —
    agente novo/removido sem atualizar o spec = FALHA imediata."""
    assert set(SEQUENCE_SPEC) == set(PHASE_LABELS)


def test_render_is_deterministic_and_complete():
    rows = render_sequence_rows()
    assert len(rows) == len(PHASE_LABELS)
    assert rows == render_sequence_rows()
    # terminal: última linha é a última fase da SSOT com emit_terminal (ADR-018)
    last_nn = sorted(PHASE_LABELS)[-1].split("-", 1)[0]
    assert "emit_terminal" in rows[-1] and rows[-1].startswith(f"| {last_nn} |")


def test_readme_contains_generated_table_verbatim():
    """README ⊇ tabela gerada byte-idêntica (a tabela é ARTEFATO da SSOT)."""
    readme = _read("README.md")
    table = render_sequence_table()
    assert table in readme, (
        "tabela do README divergiu da SSOT — regenere com "
        "render_sequence_table() (não edite linhas à mão):\n" + table
    )


def test_manual_references_readme_and_does_not_duplicate():
    """MANUAL referencia o README como SSOT e NÃO tem cópia da tabela."""
    manual = _read("manual/MANUAL-OPERACIONAL-PIPELINE-A-PLUS.md")
    assert "SSOT da tabela de sequência" in manual
    # nenhuma linha de dado da tabela duplicada no manual
    for row in render_sequence_rows():
        assert row not in manual, f"linha da tabela duplicada no MANUAL: {row}"


def test_negative_control_drift_is_detectable():
    """Controle negativo: uma linha adulterada NÃO está no README (mordida)."""
    readme = _read("README.md")
    second_nn = sorted(PHASE_LABELS)[1].split("-", 1)[0]
    fake = render_sequence_rows()[0].replace(f"#{second_nn}", "#99")
    assert fake != render_sequence_rows()[0], "controle negativo inerte"
    assert fake not in readme
