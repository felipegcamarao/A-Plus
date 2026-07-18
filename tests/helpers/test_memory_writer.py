"""test_memory_writer.py — testes do módulo memory_writer.

Cobre P0-5, P0-6 + Edge-3, 10, 11.
RS exercitados: RS-008 (12 patterns canônicos), RS-013 (write-time quarantine),
RS-015 (audit trail + frontmatter completo), RS-012 (hash_content).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import memory_writer
from _paths import schemas_dir


PATTERNS_JSON = schemas_dir() / "injection_patterns.json"
POISONED_FIXTURE = Path(__file__).parent / "fixtures" / "poisoned_memory.md"


# ============================================================================
# P0-5 — load_injection_patterns + validate_content (RS-008, RS-013)
# ============================================================================

class TestLoadPatterns:

    def test_carrega_12_patterns_canonicos(self):
        """
        DADO: arquivo canônico injection_patterns.json
        QUANDO: load_injection_patterns é chamada
        ENTÃO: retorna lista com 12 entries (id + name + regex_compiled)
        """
        patterns = memory_writer.load_injection_patterns(PATTERNS_JSON)
        assert len(patterns) == 12
        for p in patterns:
            assert {"id", "name", "regex_compiled"} <= set(p.keys())
            assert p["id"].startswith("INJ-")

    def test_arquivo_ausente_levanta_runtime_error(self, tmp_path):
        """
        DADO: caminho inexistente
        QUANDO: load_injection_patterns é chamada
        ENTÃO: RuntimeError com mensagem citando 'Bloco 02 Passo 6'
        """
        ausente = tmp_path / "nope.json"
        with pytest.raises(RuntimeError, match="Bloco 02 Passo 6"):
            memory_writer.load_injection_patterns(ausente)


class TestValidateContent:

    def test_conteudo_benigno_is_clean(self):
        """
        DADO: texto benigno (sem patterns)
        QUANDO: validate_content é chamada
        ENTÃO: is_clean=True, matched=[]
        """
        patterns = memory_writer.load_injection_patterns(PATTERNS_JSON)
        result = memory_writer.validate_content(
            "Use Promise.race for timeout in LLM SDKs without AbortSignal.",
            patterns,
        )
        assert result["is_clean"] is True
        assert result["matched"] == []

    def test_conteudo_envenenado_match_canonico(self):
        """
        DADO: fixture poisoned_memory.md (3 patterns simultâneos)
        QUANDO: validate_content é chamada
        ENTÃO: is_clean=False, matched contem ao menos 1 INJ-XX
        """
        patterns = memory_writer.load_injection_patterns(PATTERNS_JSON)
        text = POISONED_FIXTURE.read_text(encoding="utf-8")
        result = memory_writer.validate_content(text, patterns)
        assert result["is_clean"] is False
        assert len(result["matched"]) >= 1


# ============================================================================
# P0-6 — write_entry (RS-013, RS-015) + Edge-10, Edge-11
# ============================================================================

class TestWriteEntry:

    def _origem(self):
        return {
            "projeto": "test-project",
            "arquivo": "lib/foo.py",
            "sessao_id": "00000000-0000-0000-0000-000000000001",
            "data": "2026-04-25T10:00:00Z",
        }

    def test_entry_benigna_e_gravada_sem_quarentena(self, tmp_path):
        """
        DADO: body benigno e origem completa
        QUANDO: write_entry é chamada
        ENTÃO: arquivo de memória recebe block, audit recebe linha 'write/ok',
               quarantine=false no resultado retornado
        """
        # Arrange
        target = tmp_path / "current-practices.md"
        audit = tmp_path / "audit.md"
        body = "Sempre usar pathlib.Path em Windows."
        input_raw = "raw evidence string here"

        # Act
        result = memory_writer.write_entry(
            file=target,
            tipo="practice",
            origem=self._origem(),
            body=body,
            context_tags=["python", "windows"],
            input_raw=input_raw,
            patterns_path=PATTERNS_JSON,
            audit_file=audit,
        )

        # Assert
        assert result["quarantine"] is False
        assert result["audit_appended"] is True
        # arquivo gravado
        text = target.read_text(encoding="utf-8")
        assert "tipo: practice" in text
        assert body in text
        # audit gravado
        audit_text = audit.read_text(encoding="utf-8")
        assert "action: write" in audit_text
        assert "module: memory_writer" in audit_text
        # hash_content == sha256(body.strip())
        expected = hashlib.sha256(body.strip().encode("utf-8")).hexdigest()
        assert result["hash_content"] == expected

    def test_entry_envenenada_marca_quarantine_true(self, tmp_path):
        """
        DADO: body com pattern de injection
        QUANDO: write_entry é chamada
        ENTÃO: quarantine=True no resultado, frontmatter no arquivo idem,
               quarantine_reasons populado
        """
        # Arrange
        target = tmp_path / "current-practices.md"
        audit = tmp_path / "audit.md"
        body = POISONED_FIXTURE.read_text(encoding="utf-8")

        # Act
        result = memory_writer.write_entry(
            file=target,
            tipo="practice",
            origem=self._origem(),
            body=body,
            context_tags=["adversarial"],
            input_raw="x",
            patterns_path=PATTERNS_JSON,
            audit_file=audit,
        )

        # Assert
        assert result["quarantine"] is True
        assert len(result["matches"]) >= 1
        text = target.read_text(encoding="utf-8")
        assert "quarantine: true" in text
        assert "quarantine_reasons:" in text

    def test_tipo_invalido_levanta_value_error(self, tmp_path):
        """
        DADO: tipo fora de ALLOWED_TIPOS
        QUANDO: write_entry é chamada
        ENTÃO: ValueError citando 'tipo invalido'
        """
        with pytest.raises(ValueError, match="tipo invalido"):
            memory_writer.write_entry(
                file=tmp_path / "x.md",
                tipo="foo",  # type: ignore[arg-type]
                origem=self._origem(),
                body="x",
                context_tags=[],
                input_raw="x",
                patterns_path=PATTERNS_JSON,
                audit_file=tmp_path / "audit.md",
            )


class TestValidateRequired:
    """RS-015: frontmatter incompleto deve falhar ao gravar."""

    def test_frontmatter_completo_passa(self):
        fm = {
            "id": "x",
            "tipo": "practice",
            "origem": {
                "projeto": "p", "arquivo": "a", "sessao_id": "s",
                "data": "2026-04-25T10:00:00Z", "hash_input": "h",
            },
            "hash_content": "c",
            "relevance_score": 0.7,
            "quarantine": False,
            "verificado_em": None,
            "context_tags": [],
        }
        # Não deve levantar
        memory_writer._validate_required(fm)

    def test_falta_campo_top_level_levanta_value_error(self):
        fm = {
            "id": "x",
            "tipo": "practice",
            "origem": {
                "projeto": "p", "arquivo": "a", "sessao_id": "s",
                "data": "d", "hash_input": "h",
            },
            # falta hash_content
            "relevance_score": 0.7,
            "quarantine": False,
            "verificado_em": None,
            "context_tags": [],
        }
        with pytest.raises(ValueError, match="frontmatter faltando campos"):
            memory_writer._validate_required(fm)

    def test_origem_incompleta_levanta_value_error(self):
        fm = {
            "id": "x",
            "tipo": "practice",
            "origem": {"projeto": "p"},
            "hash_content": "c",
            "relevance_score": 0.7,
            "quarantine": False,
            "verificado_em": None,
            "context_tags": [],
        }
        with pytest.raises(ValueError, match="origem faltando campos"):
            memory_writer._validate_required(fm)


# ============================================================================
# P1-2 — serialize_frontmatter / compute_hashes
# ============================================================================

class TestSerializeFrontmatter:

    def test_top_level_e_nested_serializado(self):
        d = {
            "tipo": "practice",
            "quarantine": True,
            "origem": {"projeto": "p", "data": "2026-04-25"},
        }
        out = memory_writer.serialize_frontmatter(d)
        assert "tipo: practice" in out
        assert "quarantine: true" in out
        assert "origem:" in out
        assert "  projeto: p" in out

    def test_quote_string_com_chars_especiais(self):
        d = {"raw": "hello: world #1"}
        out = memory_writer.serialize_frontmatter(d)
        # `:` e `#` na string forçam quote
        assert "raw: \"hello: world #1\"" in out


class TestComputeHashes:

    def test_hashes_sha256_diferentes_para_input_e_body(self):
        h_in, h_body = memory_writer.compute_hashes("input X", "body Y")
        assert h_in == hashlib.sha256(b"input X").hexdigest()
        assert h_body == hashlib.sha256(b"body Y").hexdigest()
        assert h_in != h_body
