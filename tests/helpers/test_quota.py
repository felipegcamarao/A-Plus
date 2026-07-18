"""test_quota.py — testes do módulo _quota (RS-021).

Cobre P1-1 + Edge-5.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

import _quota


class TestLoadDefaultsQuandoArquivoAusente:

    def test_load_arquivo_inexistente_retorna_struct_inicializada(self, tmp_path):
        """
        DADO: caminho sem quota.json
        QUANDO: _load é chamado
        ENTÃO: retorna dict com tavily_calls=0, duckduckgo_calls=0, threshold=800
        """
        out = _quota._load(tmp_path / "nope.json")
        assert out["tavily_calls"] == 0
        assert out["duckduckgo_calls"] == 0
        assert out["tavily_threshold_alert"] == _quota.TAVILY_THRESHOLD_DEFAULT
        assert "month" in out


class TestSaveAtomic:

    def test_save_e_load_round_trip(self, tmp_path):
        path = tmp_path / "quota.json"
        data = {"month": "2026-04", "tavily_calls": 7, "duckduckgo_calls": 0,
                "last_reset": "2026-04-25T00:00:00Z", "tavily_threshold_alert": 800}
        _quota._save_atomic(path, data)
        loaded = json.loads(path.read_text(encoding="utf-8"))
        assert loaded["tavily_calls"] == 7

    def test_save_cria_diretorio_pai(self, tmp_path):
        path = tmp_path / "nested" / "deeper" / "quota.json"
        _quota._save_atomic(path, {"k": "v"})
        assert path.exists()


class TestEnsureMonthReset:

    def test_mudanca_de_mes_zera_contadores(self):
        """
        DADO: data {month: '2026-04', tavily_calls: 500}
        QUANDO: _ensure_month_reset com now=2026-05-01
        ENTÃO: month='2026-05', tavily_calls=0
        """
        data = {
            "month": "2026-04", "tavily_calls": 500, "duckduckgo_calls": 100,
            "last_reset": "2026-04-25T00:00:00Z",
        }
        new_now = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
        result = _quota._ensure_month_reset(data, now=new_now)
        assert result["month"] == "2026-05"
        assert result["tavily_calls"] == 0
        assert result["duckduckgo_calls"] == 0

    def test_mesmo_mes_nao_altera_contador(self):
        data = {
            "month": "2026-04", "tavily_calls": 500, "duckduckgo_calls": 100,
            "last_reset": "2026-04-25T00:00:00Z",
        }
        same = datetime(2026, 4, 28, tzinfo=timezone.utc)
        result = _quota._ensure_month_reset(data, now=same)
        assert result["tavily_calls"] == 500


class TestEnsureDayCounter:

    def test_dia_diferente_zera_contador_diario(self):
        data = {
            "ddg_today_date": "2026-04-24", "ddg_today_calls": 30,
        }
        result = _quota._ensure_day_counter(
            data, now=datetime(2026, 4, 25, tzinfo=timezone.utc),
        )
        assert result["ddg_today_date"] == "2026-04-25"
        assert result["ddg_today_calls"] == 0


class TestIncrementQuota:

    def test_incrementa_tavily(self, isolated_quota_path):
        out = _quota.increment_quota("tavily")
        assert out["tavily_calls"] == 1
        out2 = _quota.increment_quota("tavily")
        assert out2["tavily_calls"] == 2

    def test_incrementa_ddg_e_dia(self, isolated_quota_path):
        out = _quota.increment_quota("duckduckgo")
        assert out["duckduckgo_calls"] == 1
        assert out["ddg_today_calls"] == 1

    def test_engine_invalido_levanta_value_error(self, isolated_quota_path):
        with pytest.raises(ValueError, match="engine invalido"):
            _quota.increment_quota("brave")


class TestGetQuota:

    def test_get_tavily_calls(self, isolated_quota_path):
        _quota.increment_quota("tavily")
        _quota.increment_quota("tavily")
        assert _quota.get_quota("tavily") == 2

    def test_get_ddg_today_specific(self, isolated_quota_path):
        _quota.increment_quota("duckduckgo")
        assert _quota.get_quota("duckduckgo", today=True) == 1

    def test_get_engine_invalido_levanta_value_error(self, isolated_quota_path):
        with pytest.raises(ValueError, match="engine invalido"):
            _quota.get_quota("brave")


class TestQuotaWarningMessage:

    def test_abaixo_do_threshold_retorna_none(self):
        data = {"tavily_calls": 100, "tavily_threshold_alert": 800}
        assert _quota.quota_warning_message(data) is None

    def test_no_threshold_retorna_string(self):
        data = {"tavily_calls": 800, "tavily_threshold_alert": 800}
        msg = _quota.quota_warning_message(data)
        assert msg is not None
        assert "80%" in msg

    def test_acima_do_threshold_calcula_percentual(self):
        data = {"tavily_calls": 854, "tavily_threshold_alert": 800}
        msg = _quota.quota_warning_message(data)
        assert msg is not None
        assert "85%" in msg
        assert "854/1000" in msg
