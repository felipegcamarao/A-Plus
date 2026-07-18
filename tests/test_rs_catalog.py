"""ADR-058 (v5.5.0 / REL-02.1) — Gate do catálogo de RS-* e R-* (padrão G-a).

Todo token RS-*/R-* citado nas fontes canônicas (`agents/**`, `ADRs/**`,
`manual/**`, `README.md`) DEVE existir no `RS_CATALOG`/`R_CATALOG` ou na lista
explícita de placeholders de formato. Controle negativo sintético prova que o
gate MORDE (não é vácuo). Invariantes de sunset (INV-058-02/03) fiscalizados.

Stdlib + pathlib only — zero deps novas (pip-audit preservado).
"""
from __future__ import annotations

from pathlib import Path

import helpers._paths as _paths
from schemas._rs_catalog import (
    PLACEHOLDER_RS_TOKENS,
    R_CATALOG,
    RS_CATALOG,
    CatalogEntry,
    entries_due_for_review,
    find_uncatalogued_r,
    find_uncatalogued_rs,
    r_tokens_in_text,
    rs_tokens_in_text,
)

_STATUS_VALIDOS = {"ativo", "aposentado"}


def collect_source_files(aplus_root: Path | None = None) -> list[Path]:
    """Fontes canônicas do gate (determinística, ordenada): `agents/**/*.md` +
    `ADRs/**/*.md` + `manual/**/*.md` + `README.md`. History/tests/memory ficam
    FORA por design (IDs efêmeros-de-projeto e fixtures — ADR-057/INV-058-04)."""
    root = Path(aplus_root) if aplus_root is not None else _paths._aplus_root()
    files: set[Path] = set()
    for sub in ("agents", "ADRs", "manual"):
        d = root / sub
        if d.is_dir():
            files.update(p for p in d.rglob("*.md") if p.is_file())
    readme = root / "README.md"
    if readme.is_file():
        files.add(readme)
    return sorted(files)


def _tokens_in_files(files: list[Path]) -> tuple[set[str], set[str]]:
    rs: set[str] = set()
    r: set[str] = set()
    for p in files:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rs |= rs_tokens_in_text(text)
        r |= r_tokens_in_text(text)
    return rs, r


# ─────────────────────────────────────────────────────────────────────────────
# Controle POSITIVO — árvore real ⊆ catálogo
# ─────────────────────────────────────────────────────────────────────────────


def test_all_cited_rs_are_catalogued():
    """INV-058-01 (parte RS): todo RS citado nas fontes canônicas existe no
    catálogo ou é placeholder de formato."""
    files = collect_source_files()
    assert files, "fontes canônicas vazias — coleta provavelmente quebrada"
    rs, _ = _tokens_in_files(files)
    assert rs, "nenhum token RS coletado — regex provavelmente quebrada"
    dangling = find_uncatalogued_rs(rs)
    assert dangling == set(), (
        "RS citado sem entrada no RS_CATALOG (catalogue em _rs_catalog.py ou "
        f"classifique como placeholder): {sorted(dangling)}"
    )


def test_all_cited_r_rules_are_catalogued():
    """INV-058-01 (parte R): toda regra R-* citada tem entrada no catálogo
    (aceite REL-02.3: 'toda regra R-* citada em doc permanente tem ADR ou
    entrada no catálogo')."""
    files = collect_source_files()
    _, r = _tokens_in_files(files)
    assert r, "nenhum token R-* coletado — regex provavelmente quebrada"
    dangling = find_uncatalogued_r(r)
    assert dangling == set(), (
        f"Regra R-* citada sem entrada no R_CATALOG: {sorted(dangling)}"
    )


def test_collection_is_deterministic():
    files = collect_source_files()
    assert _tokens_in_files(files) == _tokens_in_files(files)


# ─────────────────────────────────────────────────────────────────────────────
# Invariantes do catálogo (sunset — ADR-058)
# ─────────────────────────────────────────────────────────────────────────────


def test_catalog_entries_are_complete():
    """INV-058-03: 100% das entradas com origem + revisar_em; status válido;
    aposentada exige aposentado_em (INV-058-02); chave == id."""
    for name, catalog in (("RS_CATALOG", RS_CATALOG), ("R_CATALOG", R_CATALOG)):
        for key, e in catalog.items():
            assert key == e.id, f"{name}: chave {key!r} != id {e.id!r}"
            assert e.titulo.strip(), f"{name}[{key}]: titulo vazio"
            assert e.origem.strip(), f"{name}[{key}]: origem vazia (INV-058-03)"
            assert e.revisar_em.startswith("v"), f"{name}[{key}]: revisar_em inválido"
            assert e.status in _STATUS_VALIDOS, f"{name}[{key}]: status {e.status!r}"
            if e.status == "aposentado":
                assert e.aposentado_em, f"{name}[{key}]: aposentado sem aposentado_em"


def test_no_project_scoped_ids_in_catalog():
    """INV-058-04: IDs de projeto-alvo (RS-SS-* e análogos) nunca entram."""
    assert not [k for k in RS_CATALOG if k.startswith("RS-SS-")]


def test_placeholders_and_catalog_are_disjoint():
    assert PLACEHOLDER_RS_TOKENS.isdisjoint(RS_CATALOG), (
        sorted(PLACEHOLDER_RS_TOKENS & set(RS_CATALOG))
    )


def test_sunset_query_works():
    """entries_due_for_review é o motor do passe de sunset (INV-058-05):
    em v9.9.9 tudo que é ativo está vencido; em v0.0.1 nada está."""
    all_active = [e for e in list(RS_CATALOG.values()) + list(R_CATALOG.values())
                  if e.status == "ativo"]
    assert len(entries_due_for_review("v9.9.9")) == len(all_active)
    assert entries_due_for_review("v0.0.1") == []


# ─────────────────────────────────────────────────────────────────────────────
# Controle NEGATIVO — o gate MORDE (não é vácuo)
# ─────────────────────────────────────────────────────────────────────────────


def test_negative_control_detects_unknown_rs():
    """Um corpus sintético que cita RS-ZZ-999 (inexistente) DEVE ser detectado."""
    tokens = rs_tokens_in_text(
        "Este agente implementa RS-ZZ-999 (sintético) e RS-PA-010 (real)."
    )
    assert "RS-ZZ-999" in tokens
    dangling = find_uncatalogued_rs(tokens)
    assert dangling == {"RS-ZZ-999"}, dangling  # o real não bita; o fake sim


def test_negative_control_detects_unknown_r_rule():
    tokens = r_tokens_in_text("Aplica R-99 (regra sintética) e R-SEQ (real).")
    assert find_uncatalogued_r(tokens) == {"R-99"}


def test_placeholder_does_not_mask_negative_control():
    """Placeholders não cegam o gate: RS-XXX é ignorado, RS-ZZ-999 ainda bita."""
    tokens = rs_tokens_in_text("Template: RS-XXX. Fake: RS-ZZ-999.")
    assert find_uncatalogued_rs(tokens) == {"RS-ZZ-999"}


def test_negative_control_synthetic_corpus_on_disk(tmp_path):
    """Fim-a-fim com arquivo real em disco (mesmo idioma do G-a)."""
    d = tmp_path / "agents"
    d.mkdir()
    (d / "fake-agent.md").write_text(
        "Cumpre RS-QQ-777 e a regra R-77 (ambos sintéticos).", encoding="utf-8"
    )
    rs, r = _tokens_in_files(sorted(d.rglob("*.md")))
    assert find_uncatalogued_rs(rs) == {"RS-QQ-777"}
    assert find_uncatalogued_r(r) == {"R-77"}


def test_retired_status_is_representable():
    """Aposentadoria é mudança de status, nunca deleção (INV-058-02) — o modelo
    aceita e valida o estado aposentado."""
    e = CatalogEntry(
        id="RS-TESTE-000", titulo="sintético", origem="teste",
        agentes_afetados=("tests",), status="aposentado",
        revisar_em="v5.7.0", aposentado_em="v5.5.0",
    )
    assert e.status == "aposentado" and e.aposentado_em == "v5.5.0"
