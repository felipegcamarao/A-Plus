"""test_audit.py — testes do utilitário _audit.

Cobre P0-9 + Edge-13.
RS-015 enforça schema; só 5 actions, 3 modules, 2 status permitidos.
"""
from __future__ import annotations

import pytest

import _audit


def _entry(action="write", entry_id="abc", module="memory_writer",
           status="ok", detail="x"):
    return _audit.make_audit_entry(
        action=action, entry_id=entry_id, module=module,
        status=status, detail=detail,
    )


class TestAppendAudit:

    def test_entry_valida_anexada_em_modo_append(self, tmp_path):
        """
        DADO: 2 entries válidas
        QUANDO: append_audit é chamado em sequência
        ENTÃO: arquivo cresce, ambas as entries presentes
        """
        # Arrange
        f = tmp_path / "audit.md"
        f.write_text("# header existente\n", encoding="utf-8")

        # Act
        _audit.append_audit(f, _entry(detail="primeira"))
        _audit.append_audit(f, _entry(detail="segunda"))

        # Assert
        text = f.read_text(encoding="utf-8")
        assert "# header existente" in text  # header preservado
        assert "primeira" in text
        assert "segunda" in text
        assert text.count("action: write") == 2

    def test_action_invalida_levanta_value_error(self, tmp_path):
        """
        DADO: action='rm -rf' fora de ALLOWED_ACTIONS
        QUANDO: append_audit é chamado
        ENTÃO: ValueError citando 'action invalida'
        """
        with pytest.raises(ValueError, match="action invalida"):
            _audit.append_audit(tmp_path / "a.md", _entry(action="rm -rf"))

    def test_module_invalido_levanta_value_error(self, tmp_path):
        with pytest.raises(ValueError, match="module invalido"):
            _audit.append_audit(tmp_path / "a.md", _entry(module="hacker"))

    def test_status_invalido_levanta_value_error(self, tmp_path):
        with pytest.raises(ValueError, match="status invalido"):
            _audit.append_audit(tmp_path / "a.md", _entry(status="leak"))

    def test_campo_obrigatorio_faltando_levanta_value_error(self, tmp_path):
        entry = {
            "timestamp": "2026-04-25T10:00:00Z",
            "action": "write",
            "entry_id": "x",
            "module": "memory_writer",
            "status": "ok",
            # falta detail
        }
        with pytest.raises(ValueError, match="campos faltando"):
            _audit.append_audit(tmp_path / "a.md", entry)


class TestMakeAuditEntry:

    def test_helper_inclui_timestamp_iso8601(self):
        entry = _audit.make_audit_entry(
            action="read", entry_id="x", module="memory_reader",
            status="ok", detail="y",
        )
        assert entry["timestamp"].endswith("Z")
        assert "T" in entry["timestamp"]
        assert entry["action"] == "read"
        assert entry["module"] == "memory_reader"


class TestYamlQuoteEscape:
    """detail com aspas simples deve ser escapado (parser YAML válido)."""

    def test_detail_com_apostrofo_grava_corretamente(self, tmp_path):
        f = tmp_path / "audit.md"
        _audit.append_audit(f, _entry(detail="user's note"))
        text = f.read_text(encoding="utf-8")
        # YAML escape: ' → ''
        assert "user''s note" in text
