"""test_memory_reader.py — testes do módulo memory_reader.

Cobre P0-7, P0-8, P1-2, P1-5 + Edge-4, 9, 12.
RS exercitados: RS-012 (hash mismatch quarantine), RS-014 (read-time
adaptive filtering — 5 filtros, MAX_ENTRIES=5, TOKEN_BUDGET=2000).
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import memory_reader
import memory_writer


# ============================================================================
# Helpers (DRY para construção de fixtures de memória)
# ============================================================================

def _make_entry_block(
    *,
    entry_id: str,
    tipo: str = "practice",
    body: str,
    relevance: float = 0.7,
    quarantine: bool = False,
    verificado_em=None,
    hash_content: str | None = None,
    tags=None,
) -> str:
    body_canonical = body.strip()
    h = hash_content or hashlib.sha256(body_canonical.encode("utf-8")).hexdigest()
    fm = {
        "id": entry_id,
        "tipo": tipo,
        "origem": {
            "projeto": "test", "arquivo": "x", "sessao_id": "s",
            "data": "2026-04-25T10:00:00Z", "hash_input": "deadbeef",
        },
        "hash_content": h,
        "relevance_score": relevance,
        "quarantine": quarantine,
        "verificado_em": verificado_em,
        "context_tags": tags or [],
    }
    return (
        "\n---\n"
        + memory_writer.serialize_frontmatter(fm)
        + "\n---\n\n"
        + body_canonical
        + "\n"
    )


# ============================================================================
# P1-2 — parse_frontmatter / parse_entries
# ============================================================================

class TestParseFrontmatter:

    def test_parse_top_level_e_nested(self):
        """
        DADO: frontmatter com top-level + nested 1 nível
        QUANDO: parse_frontmatter é chamado
        ENTÃO: dict reflete a estrutura
        """
        text = (
            "id: abc\n"
            "tipo: practice\n"
            "relevance_score: 0.7\n"
            "quarantine: false\n"
            "verificado_em: null\n"
            "context_tags: [\"a\", \"b\"]\n"
            "origem:\n"
            "  projeto: test\n"
            "  data: \"2026-04-25\"\n"
        )
        out = memory_reader.parse_frontmatter(text)
        assert out["id"] == "abc"
        assert out["tipo"] == "practice"
        assert out["relevance_score"] == 0.7
        assert out["quarantine"] is False
        assert out["verificado_em"] is None
        assert out["context_tags"] == ["a", "b"]
        assert out["origem"]["projeto"] == "test"


class TestParseEntries:

    def test_arquivo_inexistente_retorna_lista_vazia(self, tmp_path):
        """Arquivo não existe → lista vazia (idempotente)."""
        result = memory_reader.parse_entries(tmp_path / "nope.md")
        assert result == []

    def test_arquivo_com_2_entries(self, tmp_path):
        """
        DADO: arquivo com 2 blocos delimitados por ---
        QUANDO: parse_entries é chamado
        ENTÃO: retorna lista com 2 entries (frontmatter + body)
        """
        f = tmp_path / "mem.md"
        block1 = _make_entry_block(entry_id="e1", body="Body one.")
        block2 = _make_entry_block(entry_id="e2", body="Body two.")
        f.write_text(
            "# header\n" + block1 + block2,
            encoding="utf-8",
        )

        entries = memory_reader.parse_entries(f)
        assert len(entries) == 2
        assert entries[0]["frontmatter"]["id"] == "e1"
        assert entries[1]["frontmatter"]["id"] == "e2"


# ============================================================================
# P0-7 — verify_hash_content (RS-012) + Edge-4
# ============================================================================

class TestVerifyHashContent:

    def test_hash_correto_retorna_true(self, tmp_path):
        """
        DADO: entry com hash_content correto
        QUANDO: verify_hash_content é chamado
        ENTÃO: retorna True
        """
        body = "Conteudo legitimo"
        h = hashlib.sha256(body.encode("utf-8")).hexdigest()
        entry = {
            "frontmatter": {"id": "e1", "hash_content": h},
            "body": body,
            "_file": tmp_path / "x.md",
        }
        assert memory_reader.verify_hash_content(entry) is True

    def test_hash_mismatch_quarentena_in_place_e_audit(self, tmp_path):
        """
        DADO: entry cujo body foi alterado (hash não bate)
        QUANDO: verify_hash_content é chamado
        ENTÃO: retorna False, arquivo é re-escrito com quarantine=true
                e audit recebe entrada 'quarantine'
        """
        # Arrange — gravar entry legitima e depois mutar o body no arquivo
        f = tmp_path / "mem.md"
        audit = tmp_path / "audit.md"
        block = _make_entry_block(entry_id="e1", body="Original body")
        f.write_text("# header\n" + block, encoding="utf-8")

        # Mutate body diretamente (simula tampering)
        text = f.read_text(encoding="utf-8")
        f.write_text(text.replace("Original body", "TAMPERED body"), encoding="utf-8")

        # Reler entry com novo body mas hash antigo
        entries = memory_reader.parse_entries(f)
        entry = entries[0]

        # Act
        ok = memory_reader.verify_hash_content(entry, audit_file=audit)

        # Assert
        assert ok is False
        new_text = f.read_text(encoding="utf-8")
        assert "quarantine: true" in new_text
        assert "HASH_MISMATCH" in new_text
        audit_text = audit.read_text(encoding="utf-8")
        assert "action: quarantine" in audit_text
        assert "module: memory_reader" in audit_text


# ============================================================================
# P1-5 — apply_decay (RS-014.e) + Edge-9
# ============================================================================

class TestApplyDecay:

    def test_verificado_em_null_aplica_decay(self, tmp_path):
        """
        DADO: entry com verificado_em=null
        QUANDO: apply_decay é chamada
        ENTÃO: relevance_score é multiplicado por 0.5
        """
        entry = {
            "frontmatter": {"id": "e1", "relevance_score": 0.8, "verificado_em": None},
            "body": "x",
            "_file": tmp_path / "x.md",
        }
        out = memory_reader.apply_decay(entry, datetime.now(timezone.utc))
        assert out["frontmatter"]["relevance_score"] == pytest.approx(0.4)

    def test_verificado_recente_nao_aplica_decay(self, tmp_path):
        """
        DADO: verificado_em há 30 dias
        QUANDO: apply_decay é chamada
        ENTÃO: relevance_score inalterado
        """
        now = datetime.now(timezone.utc)
        recente = (now - timedelta(days=30)).isoformat()
        entry = {
            "frontmatter": {
                "id": "e1", "relevance_score": 0.8, "verificado_em": recente,
            },
            "body": "x",
            "_file": tmp_path / "x.md",
        }
        out = memory_reader.apply_decay(entry, now)
        assert out["frontmatter"]["relevance_score"] == pytest.approx(0.8)

    def test_verificado_antigo_aplica_decay(self, tmp_path):
        """verificado_em > 90 dias atrás → decay 0.5x."""
        now = datetime.now(timezone.utc)
        antigo = (now - timedelta(days=120)).isoformat()
        entry = {
            "frontmatter": {
                "id": "e1", "relevance_score": 1.0, "verificado_em": antigo,
            },
            "body": "x",
            "_file": tmp_path / "x.md",
        }
        out = memory_reader.apply_decay(entry, now)
        assert out["frontmatter"]["relevance_score"] == pytest.approx(0.5)


class TestCountTokensApprox:

    def test_aproximacao_baseada_em_palavras(self):
        # 3 palavras → int(3 * 1.33) + 1 = int(3.99) + 1 = 4
        assert memory_reader.count_tokens_approx("a b c") == 4

    def test_string_vazia_minimo_1(self):
        # 0 palavras → 1 (offset por +1)
        assert memory_reader.count_tokens_approx("") == 1


# ============================================================================
# P0-8 — read_for_surfacing (RS-014) + Edge-12, 13
# ============================================================================

class TestReadForSurfacing:

    def test_memoria_vazia_count_zero(self, tmp_path):
        """
        DADO: arquivo de memória vazio
        QUANDO: read_for_surfacing é chamada
        ENTÃO: count=0, tokens_used=0
        """
        f = tmp_path / "mem.md"
        f.write_text("# header sem entries\n", encoding="utf-8")
        result = memory_reader.read_for_surfacing(
            [f], audit_file=tmp_path / "audit.md",
        )
        assert result["count"] == 0
        assert result["tokens_used"] == 0

    def test_filtros_50_entries_resulta_5_surfaced(self, tmp_path):
        """
        DADO: 50 entries (10 quarentena, 30 low-relevance, 5 recent, 5 old)
        QUANDO: read_for_surfacing é chamada
        ENTÃO: count=5, skipped_quarantine=10, skipped_low_relevance=30
        """
        # Arrange
        f = tmp_path / "mem.md"
        audit = tmp_path / "audit.md"
        blocks = ["# header\n"]

        # 10 quarantine
        for i in range(10):
            blocks.append(_make_entry_block(
                entry_id=f"q-{i}", body=f"q body {i}", quarantine=True,
            ))
        # 30 low-relevance (0.1 < 0.3)
        for i in range(30):
            blocks.append(_make_entry_block(
                entry_id=f"low-{i}", body=f"low body {i}", relevance=0.1,
            ))
        # 5 recent (verificado_em -10 dias)
        recent = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        for i in range(5):
            blocks.append(_make_entry_block(
                entry_id=f"r-{i}", body=f"recent body {i}",
                relevance=0.9, verificado_em=recent,
            ))
        # 5 old (verificado_em -120 dias) — sofre decay 0.9*0.5=0.45 (ainda passa)
        old = (datetime.now(timezone.utc) - timedelta(days=120)).isoformat()
        for i in range(5):
            blocks.append(_make_entry_block(
                entry_id=f"o-{i}", body=f"old body {i}",
                relevance=0.9, verificado_em=old,
            ))
        f.write_text("".join(blocks), encoding="utf-8")

        # Act
        result = memory_reader.read_for_surfacing([f], audit_file=audit)

        # Assert
        assert result["count"] == 5  # MAX_ENTRIES=5
        assert result["skipped_quarantine"] == 10
        assert result["skipped_low_relevance"] == 30
        # Surfaced não expõe campos internos (RS-014)
        for surf in result["surfaced"]:
            assert set(surf.keys()) <= {
                "id", "tipo", "context_tags", "relevance_score", "body",
            }

    def test_token_budget_respeitado(self, tmp_path):
        """
        DADO: 10 entries cada ~3000 tokens
        QUANDO: read_for_surfacing é chamada (TOKEN_BUDGET=2000)
        ENTÃO: 0 entries surface (cada uma estoura sozinha o budget)
        """
        # Arrange
        f = tmp_path / "mem.md"
        big_body = " ".join(["palavra"] * 2000)  # ~2660 tokens
        blocks = ["# header\n"]
        for i in range(10):
            blocks.append(_make_entry_block(
                entry_id=f"big-{i}", body=big_body, relevance=0.9,
                verificado_em=(datetime.now(timezone.utc) - timedelta(days=10)).isoformat(),
            ))
        f.write_text("".join(blocks), encoding="utf-8")

        # Act
        result = memory_reader.read_for_surfacing([f], audit_file=None)

        # Assert
        assert result["count"] == 0
        assert result["tokens_used"] == 0


# ============================================================================
# ADR-007 v4.0.0 — multi-dimensional token budget (per-type / per-file).
# Resolve GAP-NEW final do Sentinel Roadmap §3.
# ============================================================================

class TestMultiDimensionalTokenBudget:

    def test_budget_for_file_workflows_700(self):
        """workflows.md → TOKEN_BUDGET=700 (cap mais agressivo do tripé)."""
        assert memory_reader._budget_for_file(Path("workflows.md")) == 700

    def test_budget_for_file_patterns_1500(self):
        """patterns.md → TOKEN_BUDGET=1500."""
        assert memory_reader._budget_for_file(Path("patterns.md")) == 1500

    def test_budget_for_file_projetos_800(self):
        """projetos.md (e variante projects) → TOKEN_BUDGET=800."""
        assert memory_reader._budget_for_file(Path("projetos.md")) == 800
        assert memory_reader._budget_for_file(Path("projects.md")) == 800

    def test_budget_for_file_unknown_fallback_global(self):
        """Arquivo não categorizado → fallback para TOKEN_BUDGET (2000)."""
        assert memory_reader._budget_for_file(Path("anything-else.md")) == 2000

    def test_workflows_cap_700_aplica_em_surfacing(self, tmp_path):
        """
        DADO: 5 entries em workflows.md cada ~400 tokens (5 × 400 = 2000)
        QUANDO: read_for_surfacing é chamada
        ENTÃO: apenas entries até budget de 700 tokens são surfacing
              (file budget < global; aplicação per-file restringe primeiro)
        """
        f = tmp_path / "workflows.md"
        body = " ".join(["palavra"] * 300)  # ~400 tokens
        blocks = ["# Workflows\n"]
        recent = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        for i in range(5):
            blocks.append(_make_entry_block(
                entry_id=f"wf-{i}", tipo="workflow", body=body,
                relevance=0.9, verificado_em=recent,
            ))
        f.write_text("".join(blocks), encoding="utf-8")

        result = memory_reader.read_for_surfacing([f], audit_file=None)

        # Per-file budget (700) é menor que global (2000); deve restringir.
        # 1 entry de ~400 tokens cabe; 2 estouram (400+400=800 > 700)
        assert result["count"] == 1
        assert result["tokens_used"] <= 700
        assert "workflows.md" in result.get("tokens_used_by_file", {})
