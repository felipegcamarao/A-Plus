"""
Testes do `_base.py` e `_md_loader.py` — Passo 2.1 do Block 2 (v3.1.0).
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas._base import (
    StrictModel,
    TimestampedModel,
    absolute_path_validator,
    path_exists_validator,
    slug_validator,
)
from schemas._md_loader import (
    load_md_with_frontmatter,
    save_md_with_frontmatter,
    validate_md_against_schema,
)


# --- StrictModel ---

class _SampleModel(StrictModel):
    name: str
    count: int


def test_strict_model_rejects_extra_fields():
    with pytest.raises(ValidationError) as exc:
        _SampleModel.model_validate({"name": "x", "count": 1, "extra_field": "boom"})
    assert "extra_field" in str(exc.value)


def test_strict_model_strips_whitespace():
    m = _SampleModel.model_validate({"name": "  hello  ", "count": 3})
    assert m.name == "hello"


# --- slug_validator ---

@pytest.mark.parametrize(
    "valid_slug",
    ["abc", "pipeline-a-plus-evolucao", "x-1", "abc123-def-456"],
)
def test_slug_validator_accepts_valid(valid_slug):
    assert slug_validator(valid_slug) == valid_slug


def test_slug_validator_rejects_uppercase():
    with pytest.raises(ValueError, match="slug inválido"):
        slug_validator("Pipeline-A")


def test_slug_validator_rejects_short():
    with pytest.raises(ValueError, match="entre 3 e 60"):
        slug_validator("ab")


def test_slug_validator_rejects_long():
    with pytest.raises(ValueError, match="entre 3 e 60"):
        slug_validator("a" * 61)


def test_slug_validator_rejects_underscores_and_spaces():
    with pytest.raises(ValueError, match="slug inválido"):
        slug_validator("pipeline_a")
    with pytest.raises(ValueError, match="slug inválido"):
        slug_validator("pipeline a")


# --- path validators ---

def test_path_exists_validator_passes_existing(tmp_path: Path):
    f = tmp_path / "x.txt"
    f.write_text("hi", encoding="utf-8")
    assert path_exists_validator(f) == f


def test_path_exists_validator_rejects_missing(tmp_path: Path):
    with pytest.raises(ValueError, match="não existe"):
        path_exists_validator(tmp_path / "ghost.txt")


def test_absolute_path_validator_accepts_absolute(tmp_path: Path):
    assert absolute_path_validator(tmp_path) == tmp_path


def test_absolute_path_validator_rejects_relative():
    with pytest.raises(ValueError, match="absoluto"):
        absolute_path_validator(Path("relative/x"))


# --- TimestampedModel ---

class _SampleStamped(TimestampedModel):
    label: str


def test_timestamped_model_requires_created_at():
    with pytest.raises(ValidationError):
        _SampleStamped.model_validate({"label": "x"})


def test_timestamped_model_accepts_iso_strings():
    m = _SampleStamped.model_validate(
        {"label": "x", "created_at": "2026-04-26T10:00:00"}
    )
    assert isinstance(m.created_at, datetime)
    assert m.updated_at is None


# --- _md_loader roundtrip ---

def test_md_loader_roundtrip(tmp_path: Path):
    target = tmp_path / "sample.md"
    fm = {"name": "demo", "count": 7}
    body = "# Header\n\nCorpo livre — não interpretado pelo schema."
    save_md_with_frontmatter(target, fm, body)
    parsed_fm, parsed_body = load_md_with_frontmatter(target)
    assert parsed_fm["name"] == "demo"
    assert parsed_fm["count"] == 7
    assert "Corpo livre" in parsed_body


def test_md_loader_validates_against_schema(tmp_path: Path):
    target = tmp_path / "sample.md"
    save_md_with_frontmatter(target, {"name": "demo", "count": 7}, "body")
    instance = validate_md_against_schema(target, _SampleModel)
    assert instance.name == "demo"
    assert instance.count == 7


def test_md_loader_validate_propagates_validation_error(tmp_path: Path):
    target = tmp_path / "broken.md"
    save_md_with_frontmatter(
        target, {"name": "demo", "count": 7, "rogue": "x"}, "body"
    )
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, _SampleModel)


def test_md_loader_raises_on_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_md_with_frontmatter(tmp_path / "ghost.md")
