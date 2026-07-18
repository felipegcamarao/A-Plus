"""
Reconciliação template↔schema (MB-08 / F6 / ADR-038 / SEG-MIG-03).

Os templates Templater de `Templates/` materializam artefatos canônicos
(`escopo-<slug>.md`, `retrospective-<slug>-v<N>.md`, `threat-model-<slug>.md`)
validados pelos schemas Pydantic v2. Estes testes provam que o frontmatter de
cada template — uma vez materializado (placeholders Templater `<% ... %>`
substituídos) — valida contra o schema correspondente, sem campos extra
(`extra=forbid`). Drift template↔schema é uma forma de referência órfã (R-04).

Templater exprs NÃO são YAML válido enquanto presentes (ex.: `: `/`#` dentro de
strings de prompt), então a materialização é feita no NÍVEL DE TEXTO: cada
`<% ... %>` vira um token seguro ANTES do parse YAML — preservando as chaves
(campos extra continuam disparando `extra=forbid`).

Templates resolvidos via `_paths.templates_dir()` (SSOT R-07; nunca path absoluto).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from helpers import _paths
from schemas.retrospective_schema import RetrospectiveSchema
from schemas.threat_model_schema import ThreatModelSchema

TEMPLATES = _paths.templates_dir()

_FM_RE = re.compile(r"^---\s*\n(?P<yaml>.*?)\n---", re.DOTALL)
_TPL_EXPR_RE = re.compile(r"<%.*?%>", re.DOTALL)
_TPL_<REDACTED-CONFIG_KEY_GENERIC>

# Valores schema-válidos para os campos cujo valor é um placeholder Templater.
_SUBS = {
    "slug": "sample-template-slug",
    "nome_projeto": "Sample Template Project",
    "created_at": "2026-05-30T00:00:00+00:00",
    "updated_at": "2026-05-30T00:00:00+00:00",
    "tamanho_classificado": "MEDIUM",
}


def _materialize_template_frontmatter(path: Path) -> dict:
    """Carrega e materializa o frontmatter de um template Templater.

    Substitui cada `<% ... %>` por um token citado ANTES do parse YAML, depois
    troca os campos-placeholder por valores válidos do schema. Campos extra
    (não-placeholder) são preservados de propósito para acionar `extra=forbid`.
    """
    text = path.read_text(encoding="utf-8")
    m = _FM_RE.match(text)
    assert m, f"frontmatter ausente em {path}"
    fm_text = _TPL_EXPR_RE.sub(f'"{_TPL_TOKEN}"', m.group("yaml"))
    fm = yaml.safe_load(fm_text) or {}
    for key, val in list(fm.items()):
        if val == _TPL_TOKEN:
            fm[key] = _SUBS.get(key, "placeholder-value")
    return fm


def test_retrospective_template_frontmatter_valid():
    """MB-08/8.4: retrospective.md sem versao_release/status materializa e valida
    contra RetrospectiveSchema (extra=forbid)."""
    fm = _materialize_template_frontmatter(TEMPLATES / "retrospective.md")
    assert "versao_release" not in fm
    assert "status" not in fm
    model = RetrospectiveSchema.model_validate(fm)
    assert model.slug == "sample-template-slug"


def test_threat_model_template_frontmatter_valid():
    """MB-08/8.5: threat-model.md sem campo 'modo' materializa e valida contra
    ThreatModelSchema (extra=forbid)."""
    fm = _materialize_template_frontmatter(TEMPLATES / "threat-model.md")
    assert "modo" not in fm
    model = ThreatModelSchema.model_validate(fm)
    assert model.slug == "sample-template-slug"
    assert model.aprovado is False


def test_escopo_template_suggester_canonical_sizes():
    """MB-08/8.3: o suggester de tamanho do escopo.md oferece exatamente
    SMALL/MEDIUM/LARGE (EscopoSchema.tamanho_classificado) — zero XS/S/M/L/XL."""
    text = (TEMPLATES / "escopo.md").read_text(encoding="utf-8")
    fm = _FM_RE.match(text)
    assert fm, "frontmatter ausente em escopo.md"
    fm_text = fm.group("yaml")
    assert '["SMALL","MEDIUM","LARGE"]' in fm_text
    assert "XS" not in fm_text
    assert '"XL"' not in fm_text
