"""Testes para helpers/_yaml_codec.py — extraído de memory_writer/reader (Sentinel v1.2.0 ADR-015)."""
from __future__ import annotations

import _yaml_codec


class TestEmitScalar:
    def test_emit_null_bool_int_float(self):
        assert _yaml_codec._emit_scalar(None) == "null"
        assert _yaml_codec._emit_scalar(True) == "true"
        assert _yaml_codec._emit_scalar(False) == "false"
        assert _yaml_codec._emit_scalar(42) == "42"
        assert _yaml_codec._emit_scalar(2.5) == "2.5"

    def test_emit_str_no_quotes_when_safe(self):
        assert _yaml_codec._emit_scalar("hello") == "hello"

    def test_emit_str_quotes_when_needs_escaping(self):
        out = _yaml_codec._emit_scalar("has: colon")
        assert out.startswith('"')
        assert out.endswith('"')

    def test_emit_list_uses_json(self):
        out = _yaml_codec._emit_scalar(["a", "b", 1])
        assert out == '["a", "b", 1]'


class TestParseScalar:
    def test_parse_null_bool(self):
        assert _yaml_codec._parse_scalar("null") is None
        assert _yaml_codec._parse_scalar("true") is True
        assert _yaml_codec._parse_scalar("false") is False

    def test_parse_int_float(self):
        assert _yaml_codec._parse_scalar("42") == 42
        assert _yaml_codec._parse_scalar("2.5") == 2.5

    def test_parse_quoted_string(self):
        assert _yaml_codec._parse_scalar('"has: colon"') == "has: colon"

    def test_parse_list(self):
        assert _yaml_codec._parse_scalar('["a", "b"]') == ["a", "b"]


class TestSerializeFrontmatter:
    def test_top_level_only(self):
        out = _yaml_codec.serialize_frontmatter({"k": "v", "n": 1})
        assert out == "k: v\nn: 1"

    def test_nested_one_level(self):
        out = _yaml_codec.serialize_frontmatter({"origem": {"projeto": "x", "data": "2026-01-01"}})
        assert "origem:" in out
        assert "  projeto: x" in out


class TestParseFrontmatter:
    def test_skips_comments_and_blank(self):
        text = "# comment\n\nk: v\n  # nested-comment ignored\n"
        out = _yaml_codec.parse_frontmatter(text)
        assert out == {"k": "v"}

    def test_nested_one_level(self):
        text = "k: v\norigem:\n  projeto: x\n  data: 2026-01-01"
        out = _yaml_codec.parse_frontmatter(text)
        assert out["k"] == "v"
        assert out["origem"]["projeto"] == "x"


class TestRoundTripProperty:
    """parse_frontmatter(serialize_frontmatter(d)) == d para 5 fixtures variadas."""

    def test_roundtrip_simple(self):
        d = {"key": "value", "num": 42}
        rt = _yaml_codec.parse_frontmatter(_yaml_codec.serialize_frontmatter(d))
        assert rt == d

    def test_roundtrip_with_nested(self):
        d = {"id": "abc", "origem": {"projeto": "p", "sessao": "s"}}
        rt = _yaml_codec.parse_frontmatter(_yaml_codec.serialize_frontmatter(d))
        assert rt == d

    def test_roundtrip_with_bool_and_null(self):
        d = {"active": True, "deprecated": False, "owner": None}
        rt = _yaml_codec.parse_frontmatter(_yaml_codec.serialize_frontmatter(d))
        assert rt == d

    def test_roundtrip_with_float(self):
        d = {"score": 0.7}
        rt = _yaml_codec.parse_frontmatter(_yaml_codec.serialize_frontmatter(d))
        assert rt == d

    def test_roundtrip_with_quoted_string(self):
        d = {"raw": "has: colon and #hash"}
        rt = _yaml_codec.parse_frontmatter(_yaml_codec.serialize_frontmatter(d))
        assert rt == d
