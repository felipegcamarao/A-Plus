"""Testes para helpers/_sanitize.py — extraído de web_search (Sentinel v1.2.0 ADR-013/ADR-014)."""
from __future__ import annotations

import _sanitize


# ---- Passo 1.1: testes legacy preservados de SECRET_REGEXES ----


class TestSanitizeForOutput:
    def test_sanitize_for_output_redacts_tvly(self):
        out, n = _sanitize.sanitize_for_output("<REDACTED-CONFIG_KEY_GENERIC> end")
        assert "tvly-" not in out
        assert "[REDACTED]" in out
        assert n == 1

    def test_sanitize_for_output_redacts_akia(self):
        out, n = _sanitize.sanitize_for_output("<REDACTED-API_KEY_aws_AKIA> found")
        assert "AKIA" not in out
        assert n == 1

    def test_sanitize_for_output_redacts_ghp(self):
        out, n = _sanitize.sanitize_for_output("ghp_abc123 keep")
        assert "ghp_" not in out
        assert n == 1

    def test_sanitize_for_output_redacts_sk_long(self):
        out, n = _sanitize.sanitize_for_output("<REDACTED-API_KEY_openai_sk> stop")
        assert "sk-" not in out
        assert n == 1

    def test_sanitize_for_output_redacts_api_key_kv(self):
        out, n = _sanitize.sanitize_for_output('config: <REDACTED-CONFIG_KEY_GENERIC> other=z')
        # regex pega <REDACTED-CONFIG_KEY_GENERIC> + também SECRET_REGEXES[0] tvly-...
        assert "[REDACTED]" in out
        assert n >= 1

    def test_sanitize_for_output_returns_count(self):
        out, n = _sanitize.sanitize_for_output("nothing to redact")
        assert out == "nothing to redact"
        assert n == 0


class TestSanitizeReportOutput:
    def test_sanitize_report_output_alias(self):
        sample = "credential=tvly-ABCDEFG"
        a, na = _sanitize.sanitize_for_output(sample)
        b, nb = _sanitize.sanitize_report_output(sample)
        assert a == b
        assert na == nb


class TestSafeRedactPayloadLegacyContract:
    def test_safe_redact_payload_legacy_contract(self):
        """Mantém o `redactions` count quando n > 0."""
        payload = {"key": "tvly-LEAK", "ok": "x"}
        out = _sanitize._safe_redact_payload(payload)
        assert "[REDACTED]" in out["key"]
        assert out["redactions"] == 1
        # input não muta:
        assert payload["key"] == "tvly-LEAK"


# ---- Passo 1.3: Refactor B — _redact_in_place + _safe_redact_payload recursivo ----


class TestRedactInPlace:
    def test_redact_in_place_handles_nested_dict_with_credential(self):
        obj = {"outer": {"api_key": "tvly-deadbeef"}, "ok": "z"}
        out = _sanitize._redact_in_place(obj)
        assert "[REDACTED]" in out["outer"]["api_key"]
        assert out["ok"] == "z"

    def test_redact_in_place_handles_list_of_strings(self):
        obj = ["a", "tvly-LEAK", "b"]
        out = _sanitize._redact_in_place(obj)
        assert out[0] == "a"
        assert "[REDACTED]" in out[1]
        assert out[2] == "b"

    def test_redact_in_place_preserves_non_string_types(self):
        obj = {"i": 1, "f": 2.5, "b": True, "n": None}
        out = _sanitize._redact_in_place(obj)
        assert out == {"i": 1, "f": 2.5, "b": True, "n": None}


class TestSafeRedactPayloadRefactorB:
    def test_safe_redact_payload_preserves_redactions_field(self):
        """Back-compat: `redactions` count preservado quando n > 0."""
        payload = {"a": "tvly-X1", "b": ["tvly-Y2"]}
        out = _sanitize._safe_redact_payload(payload)
        assert out["redactions"] == 2

    def test_safe_redact_payload_does_not_mutate_input(self):
        """Deep-copy semantics — input não muta."""
        payload = {"key": "tvly-LEAK", "nested": {"x": "ghp_LEAK"}}
        original_key = payload["key"]
        original_nested_x = payload["nested"]["x"]
        _ = _sanitize._safe_redact_payload(payload)
        assert payload["key"] == original_key
        assert payload["nested"]["x"] == original_nested_x

    def test_redact_in_place_handles_credential_at_string_end_no_whitespace(self):
        """LACUNA-01 — Refactor B elimina edge case porque NÃO usa json.dumps."""
        # Cenário: credencial no fim absoluto de string em payload aninhado
        payload = {"value": 'something <REDACTED-CONFIG_KEY_GENERIC>}
        out = _sanitize._safe_redact_payload(payload)
        assert "tvly-XYZ123ABC" not in out["value"]
        assert "[REDACTED]" in out["value"]


class TestErrorMessageNoSecretLeak:
    """SEG-MIG-04 (MB-10/10.4): se um diagnóstico de erro (mensagem com error_code)
    porventura carregar uma credencial, o sanitizador a redige antes de qualquer
    output/log. Defesa em profundidade para os error_code canônicos do F10."""

    def test_sanitize_error_message_no_secret_leak(self):
        # Simula uma mensagem de erro hipotética que interpolou um segredo.
        msg = "VALIDATION_FAIL ao gravar handoff: <REDACTED-CONFIG_KEY_GENERIC> negado"
        redacted, n = _sanitize.sanitize_for_output(msg)
        assert n >= 1
        assert "tvly-DEADBEEF123" not in redacted
        assert "[REDACTED]" in redacted
        # O código canônico (rótulo fixo) permanece legível — não é segredo.
        assert "VALIDATION_FAIL" in redacted

    def test_sanitize_permission_error_message_redacts_embedded_key(self):
        msg = "PERMISSION_ERROR: acesso negado a <REDACTED-API_KEY_openai_sk>"
        redacted, n = _sanitize.sanitize_for_output(msg)
        assert n >= 1
        assert "<REDACTED-API_KEY_openai_sk>" not in redacted
        assert "PERMISSION_ERROR" in redacted
