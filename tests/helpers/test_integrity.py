"""test_integrity.py — testes do utilitário _integrity (RS-011).

Cobre P0-10 + Edge-7.
"""
from __future__ import annotations

import hashlib
import json

import pytest

import _integrity


class TestComputeFileSha256:

    def test_hash_consistente_com_hashlib(self, tmp_path):
        """
        DADO: arquivo arbitrário
        QUANDO: compute_file_sha256 é chamado
        ENTÃO: retorna sha256 hex igual ao hashlib direto
        """
        # Arrange
        content = b"Conteudo qualquer\nlinha 2"
        f = tmp_path / "x.bin"
        f.write_bytes(content)

        # Act
        h = _integrity.compute_file_sha256(f)

        # Assert
        assert h == hashlib.sha256(content).hexdigest()


class TestRecordIntegrity:

    def test_grava_integrity_md_com_3_arquivos(self, tmp_path):
        """
        DADO: 3 arquivos
        QUANDO: record_integrity é chamado
        ENTÃO: integrity.md criado com last_setup + 3 entries
                e retorno traz a lista completa
        """
        # Arrange
        a = tmp_path / "a.txt"; a.write_text("aaa", encoding="utf-8")
        b = tmp_path / "b.txt"; b.write_text("bbb", encoding="utf-8")
        c = tmp_path / "c.txt"; c.write_text("ccc", encoding="utf-8")
        integrity_md = tmp_path / "integrity.md"

        # Act
        result = _integrity.record_integrity([a, b, c], integrity_md)

        # Assert
        assert result["last_setup"]
        assert len(result["files"]) == 3
        text = integrity_md.read_text(encoding="utf-8")
        assert "last_setup:" in text
        for fname in ("a.txt", "b.txt", "c.txt"):
            assert f"file: {fname}" in text

    def test_arquivo_ausente_levanta_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            _integrity.record_integrity(
                [tmp_path / "nope.txt"], tmp_path / "integrity.md",
            )


class TestVerifyIntegrity:

    def _seed(self, tmp_path):
        a = tmp_path / "a.txt"; a.write_text("aaa", encoding="utf-8")
        b = tmp_path / "b.txt"; b.write_text("bbb", encoding="utf-8")
        integrity_md = tmp_path / "integrity.md"
        _integrity.record_integrity([a, b], integrity_md)
        return a, b, integrity_md

    def test_clean_retorna_ok_true_e_checked_correto(self, tmp_path):
        """
        DADO: arquivos não modificados
        QUANDO: verify_integrity é chamado
        ENTÃO: ok=True, checked=2, mismatches=[]
        """
        a, b, integrity_md = self._seed(tmp_path)
        result = _integrity.verify_integrity(integrity_md, tmp_path)
        assert result["ok"] is True
        assert result["checked"] == 2
        assert result["mismatches"] == []

    def test_mutacao_detecta_mismatch(self, tmp_path):
        """
        DADO: 1 arquivo modificado após o record
        QUANDO: verify_integrity é chamado
        ENTÃO: ok=False, mismatches contém o arquivo
        """
        a, b, integrity_md = self._seed(tmp_path)
        a.write_text("aaa MUTATED", encoding="utf-8")  # mutate

        result = _integrity.verify_integrity(integrity_md, tmp_path)
        assert result["ok"] is False
        assert any(m["file"] == "a.txt" for m in result["mismatches"])

    def test_arquivo_removido_aparece_em_mismatches(self, tmp_path):
        a, b, integrity_md = self._seed(tmp_path)
        a.unlink()

        result = _integrity.verify_integrity(integrity_md, tmp_path)
        assert result["ok"] is False
        assert any(
            m["file"] == "a.txt" and m["reason"] == "arquivo ausente"
            for m in result["mismatches"]
        )

    def test_audit_recebe_fail_em_mismatch(self, tmp_path):
        a, b, integrity_md = self._seed(tmp_path)
        a.write_text("aaa MUTATED", encoding="utf-8")
        audit = tmp_path / "audit.md"

        _integrity.verify_integrity(integrity_md, tmp_path, audit)

        audit_text = audit.read_text(encoding="utf-8")
        assert "action: integrity_check" in audit_text
        assert "status: fail" in audit_text

    def test_integrity_md_ausente_retorna_ok_false_com_reason(self, tmp_path):
        result = _integrity.verify_integrity(
            tmp_path / "nope.md", tmp_path,
        )
        assert result["ok"] is False
        assert result["checked"] == 0
        assert "vazio ou ausente" in result["reason"]


class TestParseIntegrity:

    def test_parser_extrai_file_e_sha256(self, tmp_path):
        f = tmp_path / "integrity.md"
        f.write_text(
            "# Hashes de Integridade\n"
            "- file: web_search.py\n"
            f"  sha256: {'a' * 64}\n"
            "  recorded_at: 2026-04-25T00:00:00Z\n"
            "- file: memory_writer.py\n"
            f"  sha256: {'b' * 64}\n"
            "  recorded_at: 2026-04-25T00:00:00Z\n",
            encoding="utf-8",
        )
        out = _integrity.parse_integrity(f)
        assert len(out) == 2
        assert out[0]["file"] == "web_search.py"
        assert out[1]["file"] == "memory_writer.py"


class TestMainCli:
    """CLI: record + verify."""

    def test_record_e_verify_clean(self, tmp_path, capsys):
        a = tmp_path / "a.txt"; a.write_text("a", encoding="utf-8")
        integrity_md = tmp_path / "integrity.md"

        # record
        rc = _integrity.main([
            "record",
            "--integrity-md", str(integrity_md),
            "--files", str(a),
        ])
        assert rc == 0

        # verify
        rc = _integrity.main([
            "verify",
            "--integrity-md", str(integrity_md),
            "--project-root", str(tmp_path),
        ])
        assert rc == 0

    def test_verify_mismatch_retorna_exit_3(self, tmp_path):
        a = tmp_path / "a.txt"; a.write_text("a", encoding="utf-8")
        integrity_md = tmp_path / "integrity.md"
        _integrity.main([
            "record", "--integrity-md", str(integrity_md), "--files", str(a),
        ])

        a.write_text("MUTATED", encoding="utf-8")  # tamper

        rc = _integrity.main([
            "verify",
            "--integrity-md", str(integrity_md),
            "--project-root", str(tmp_path),
        ])
        assert rc == 3
