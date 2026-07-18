"""test_cycle_gate_clock.py — MB-5 passo 5.6 (ciclo engine-v620, v6.2.0/REL-06).

Duas extensões ADITIVAS (CA-15):
  * `TestReportSchema.deselected` (int >=0, default 0) — o piso "4 deselected"
    da suíte vira rastreável pelo schema; `extra="forbid"` preservado (K-01).
  * Relógio de frontmatter MONOTÔNICO por ciclo (PROC-02 estendido aos
    artefatos): `evaluate_frontmatter_clock` no trilho do `_cycle_gate` —
    `created_at` regressivo vs a avaliação anterior BLOQUEIA; opt-in
    (baseline=None → ciclos legados/E2E intactos); artefato sem frontmatter
    legível fica fora da checagem (zero breaking).

Fixtures sintéticas em tmp_path (RS-TE-007). Nenhum teste existente editado.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from helpers import _cycle_gate as cg
from helpers._error_codes import ErrorCode
from schemas._base import StrictModel
from schemas.test_report_schema import TestReportSchema


# ═════════════════════════════════════════════════════════════════════════════
# TestReportSchema.deselected — extensão aditiva
# ═════════════════════════════════════════════════════════════════════════════
def _report_kwargs(**extra) -> dict:
    base = dict(slug="engine-v620", cobertura=90.0, testes_passing=1411,
                fixtures_count=10, created_at=datetime(2026, 7, 3, 12, 0, 0))
    base.update(extra)
    return base


class TestDeselectedAditivo:

    def test_default_zero_compat_com_artefatos_existentes(self):
        """Sem o campo (todo test-report anterior ao MB-5): default 0."""
        rel = TestReportSchema(**_report_kwargs())
        assert rel.deselected == 0

    def test_aceita_deselected_do_piso(self):
        rel = TestReportSchema(**_report_kwargs(deselected=4))
        assert rel.deselected == 4

    def test_negativo_rejeitado(self):
        with pytest.raises(ValidationError, match="deselected"):
            TestReportSchema(**_report_kwargs(deselected=-1))

    def test_extra_forbid_preservado_k01(self):
        """A extensão é aditiva: campo DESCONHECIDO segue rejeitado (K-01)."""
        with pytest.raises(ValidationError):
            TestReportSchema(**_report_kwargs(campo_desconhecido=1))


# ═════════════════════════════════════════════════════════════════════════════
# Relógio de frontmatter monotônico (PROC-02 → artefatos)
# ═════════════════════════════════════════════════════════════════════════════
BASELINE = datetime(2026, 7, 3, 12, 0, 0)


def _md(tmp_path: Path, name: str, created_at: str | None) -> Path:
    p = tmp_path / name
    fm = f"created_at: \"{created_at}\"\n" if created_at else "outro: campo\n"
    p.write_text(f"---\nslug: engine-v620\n{fm}---\ncorpo\n", encoding="utf-8")
    return p


class TestRelogioFrontmatterMonotonico:

    def test_regressivo_detectado_bloqueia(self, tmp_path):
        """created_at ANTERIOR ao baseline → VALIDATION_FAIL com saída
        acionável (nome do artefato + os dois timestamps)."""
        art = _md(tmp_path, "retro.md", "2026-07-03T11:00:00")
        ran, code, detail = cg.evaluate_frontmatter_clock(
            {"retro": art}, BASELINE)
        assert ran is True
        assert code == ErrorCode.VALIDATION_FAIL.value
        assert "retro" in detail and "2026-07-03T11:00:00" in detail
        assert "PROC-02" in detail

    def test_monotonico_passa(self, tmp_path):
        art = _md(tmp_path, "retro.md", "2026-07-03T13:00:00")
        ran, code, _ = cg.evaluate_frontmatter_clock({"retro": art}, BASELINE)
        assert ran is True and code is None

    def test_opt_in_sem_baseline_nao_aplicavel(self, tmp_path):
        """baseline=None → não-aplicável: ciclos legados/E2E intactos."""
        art = _md(tmp_path, "retro.md", "2020-01-01T00:00:00")
        ran, code, _ = cg.evaluate_frontmatter_clock({"retro": art}, None)
        assert ran is False and code is None

    def test_artefato_sem_created_at_fica_fora_da_checagem(self, tmp_path):
        """Compat: quem não declara o campo não entra na convenção (nem
        arquivo sem frontmatter) — zero quebra de artefato existente."""
        sem_campo = _md(tmp_path, "a.md", None)
        sem_fm = tmp_path / "b.md"
        sem_fm.write_text("corpo sem frontmatter", encoding="utf-8")
        ran, code, _ = cg.evaluate_frontmatter_clock(
            {"a": sem_campo, "b": sem_fm}, BASELINE)
        assert ran is True and code is None

    def test_aware_e_naive_comparados_em_utc(self, tmp_path):
        """created_at tz-aware é normalizado p/ UTC-naive antes de comparar:
        11:00Z < baseline 12:00 (naive-UTC) → regressivo."""
        art = _md(tmp_path, "retro.md", "2026-07-03T11:00:00Z")
        ran, code, _ = cg.evaluate_frontmatter_clock(
            {"retro": art},
            datetime(2026, 7, 3, 12, 0, 0, tzinfo=timezone.utc))
        assert ran is True and code == ErrorCode.VALIDATION_FAIL.value


class _TrivialArtifact(StrictModel):
    ok: bool
    created_at: str | None = None  # o stub aceita o campo do relógio


class TestRelogioNoTrilhoDoGate:
    """Integração: evaluate_phase com clock_baseline opt-in."""

    _STUB = {"spec": {"escopo": _TrivialArtifact}}

    def test_fase_bloqueia_com_timestamp_regressivo(self, tmp_path):
        # artefato JSON trivial p/ o schema stub + created_at regressivo
        p = tmp_path / "escopo.json"
        p.write_text('{"ok": true, "created_at": "2026-07-03T11:00:00"}',
                     encoding="utf-8")
        res = cg.evaluate_phase(
            "spec", {"escopo": p}, schemas_override=self._STUB,
            clock_baseline=BASELINE)
        assert res.outcome == "blocked"
        assert res.subresults["frontmatter_clock"] == "blocked"
        assert res.error_code == ErrorCode.VALIDATION_FAIL.value

    def test_fase_passa_sem_baseline_e_com_monotonico(self, tmp_path):
        p = tmp_path / "escopo.json"
        p.write_text('{"ok": true, "created_at": "2026-07-03T13:00:00"}',
                     encoding="utf-8")
        sem = cg.evaluate_phase(
            "spec", {"escopo": p}, schemas_override=self._STUB,
            human_approval="GO — aprovado")  # spec é gate humano (ADR-060)
        assert sem.outcome == "passed"
        assert "frontmatter_clock" not in sem.subresults  # opt-in
        com = cg.evaluate_phase(
            "spec", {"escopo": p}, schemas_override=self._STUB,
            human_approval="GO — aprovado", clock_baseline=BASELINE)
        assert com.outcome == "passed"
        assert com.subresults["frontmatter_clock"] == "passed"
