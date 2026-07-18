"""Progress file do orquestrador (REL-05.2 / MB-2 do ciclo memoria-v610).

Cobre os passos:
  * 2.1 — `helpers._progress_file`: render com as 4 seções obrigatórias
    (Feito / Falta / Bloqueios / Proximo passo unico — decisão Q3), timestamp
    interno do escritor (PROC-02), parser FAIL-CLOSED (seção faltante,
    próximo passo ≠ 1 item, truncamento) e escrita atômica (RS-ATM-004);
  * 2.2 — integração no trilho do orquestrador: `helpers._cycle_gate.main`
    escreve/atualiza o progress a cada avaliação de gate (pass E bloqueio),
    nunca por honra do agente (CA-07).

Todos os testes de escrita rodam em `tmp_path` — o arquivo REAL do ciclo é
lido em modo read-only (dogfooding, mesmo idioma do teste CA-06).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

from helpers import _cycle_gate as cg
from helpers import _progress_file as pf
from schemas._base import StrictModel

_SLUG = "memoria-v610"
_NOW = datetime(2026, 7, 3, 12, 0, 0, tzinfo=timezone.utc)


def _render_kwargs(**overrides) -> dict:
    base = dict(
        slug=_SLUG,
        fase="4 (execute) — status running",
        feito=["MB-1 concluido (CA-01..CA-06 verdes)"],
        falta=["MB-2..MB-7"],
        bloqueios=[],
        proximo_passo_unico="iniciar o MB-2 (progress file + recovery)",
        now=_NOW,
    )
    base.update(overrides)
    return base


# ─────────────────────────────────────────────────────────────────────────────
# 2.1 — render: 4 seções, timestamp interno (PROC-02)
# ─────────────────────────────────────────────────────────────────────────────

def test_render_4_secoes():
    """Documento renderizado contém as 4 seções obrigatórias e re-parseia
    para os mesmos dados (round-trip render → parse)."""
    text = pf.render_progress(**_render_kwargs())
    for title in pf.REQUIRED_SECTIONS:
        assert f"### {title}" in text
    doc = pf.parse_progress(text)
    assert doc.slug == _SLUG
    up = doc.latest
    assert up.fase == "4 (execute) — status running"
    assert up.feito == ["MB-1 concluido (CA-01..CA-06 verdes)"]
    assert up.falta == ["MB-2..MB-7"]
    assert up.bloqueios == [pf.EMPTY_ITEM]  # lista vazia nunca some a seção
    assert up.proximo_passo_unico == "iniciar o MB-2 (progress file + recovery)"


def test_render_timestamp_interno_do_escritor():
    """PROC-02: sem `now` explícito, o timestamp é do RELÓGIO de quem escreve
    (o orquestrador), no momento da escrita — nunca dado externo do agente."""
    antes = datetime.now(timezone.utc)
    text = pf.render_progress(**_render_kwargs(now=None))
    depois = datetime.now(timezone.utc)
    ts = datetime.fromisoformat(pf.parse_progress(text).latest.timestamp)
    assert antes.replace(microsecond=0) <= ts <= depois


@pytest.mark.parametrize("secao", list(pf.REQUIRED_SECTIONS))
def test_parse_rejeita_secao_faltante(secao):
    """Fail-closed: remover QUALQUER uma das 4 seções obrigatórias rejeita o
    documento inteiro (recovery nunca retoma de progress incompleto)."""
    text = pf.render_progress(**_render_kwargs())
    lines = text.splitlines()
    idx = lines.index(f"### {secao}")
    del lines[idx : idx + 2]  # header da seção + sua linha de item
    with pytest.raises(pf.ProgressFormatError, match="secao"):
        pf.parse_progress("\n".join(lines))


def test_proximo_passo_unico_exatamente_um_item():
    """Q3: 'Proximo passo unico' com 2 bullets é rejeitado; vazio nem renderiza."""
    text = pf.render_progress(**_render_kwargs())
    adulterado = text + "- segundo passo contrabandeado\n"
    with pytest.raises(pf.ProgressFormatError, match="EXATAMENTE 1"):
        pf.parse_progress(adulterado)
    with pytest.raises(pf.ProgressFormatError, match="1 item"):
        pf.render_progress(**_render_kwargs(proximo_passo_unico="  "))


def test_parse_rejeita_truncado_e_timestamp_invalido():
    """Progress truncado no meio (write não-atômico simulado) e timestamp
    não-ISO são rejeitados — nunca viram base de retomada."""
    text = pf.render_progress(**_render_kwargs())
    with pytest.raises(pf.ProgressFormatError):
        pf.parse_progress(text[: text.index("### Bloqueios") + 15])
    with pytest.raises(pf.ProgressFormatError, match="timestamp"):
        pf.parse_progress(
            text.replace(_NOW.isoformat(timespec="seconds"), "ontem-de-tarde")
        )


def test_update_progress_append_e_latest(tmp_path):
    """Append: cria o documento na 1ª escrita e apenda blocos nas seguintes;
    `latest` é sempre o último bloco (estado de retomada)."""
    p = tmp_path / f"progress-{_SLUG}.md"
    kw = _render_kwargs()
    kw.pop("slug")
    pf.update_progress(p, _SLUG, **kw, label="gate da fase 4")
    pf.update_progress(
        p, _SLUG,
        fase="5 (verify) — status running",
        feito=["fase 4 passed"], falta=["fases 5-7"], bloqueios=[],
        proximo_passo_unico="spawnar verify-test e verify-security",
        now=_NOW, label="gate da fase 4: passed",
    )
    doc = pf.load_progress(p)
    assert len(doc.updates) == 2
    assert doc.latest.fase == "5 (verify) — status running"
    assert doc.latest.proximo_passo_unico == "spawnar verify-test e verify-security"
    assert doc.updates[0].label == "gate da fase 4"


def test_update_progress_fail_closed_sobre_arquivo_corrompido(tmp_path):
    """Histórico corrompido NÃO recebe append (bytes intocados) e slug
    divergente é rejeitado — erro sobe para o chamador diagnosticar."""
    p = tmp_path / f"progress-{_SLUG}.md"
    p.write_text("# Progress — memoria-v610\n\n## Atualizacao 2026-07-03T",
                 encoding="utf-8")
    corrompido = p.read_bytes()
    kw = _render_kwargs()
    kw.pop("slug")
    with pytest.raises(pf.ProgressFormatError):
        pf.update_progress(p, _SLUG, **kw)
    assert p.read_bytes() == corrompido

    p2 = tmp_path / "progress-outro.md"
    pf.update_progress(p2, "outro-slug", **kw)
    with pytest.raises(pf.ProgressFileError, match="slug"):
        pf.update_progress(p2, "slug-errado", **kw)


def test_escrita_atomica_interrupcao_nao_trunca(tmp_path, monkeypatch):
    """RS-ATM-004 (CA-03 parte progress): OSError injetado ENTRE o temp e o
    os.replace mantém a versão anterior íntegra/parseável e não deixa temp
    órfão do helper."""
    p = tmp_path / f"progress-{_SLUG}.md"
    kw = _render_kwargs()
    kw.pop("slug")
    pf.update_progress(p, _SLUG, **kw)
    antes = p.read_bytes()

    real_replace = os.replace

    def _boom(src, dst, *a, **k):
        if Path(dst) == p:
            raise OSError("interrupcao simulada entre temp e replace")
        return real_replace(src, dst, *a, **k)

    with monkeypatch.context() as m:
        m.setattr(os, "replace", _boom)
        with pytest.raises(OSError, match="interrupcao"):
            pf.update_progress(
                p, _SLUG,
                fase="5 (verify)", feito=["x"], falta=["y"], bloqueios=[],
                proximo_passo_unico="z", now=_NOW,
            )
    assert p.read_bytes() == antes
    assert pf.load_progress(p).latest.fase == "4 (execute) — status running"
    assert not list(tmp_path.glob(p.name + ".*.tmp"))  # zero temp órfão


# ─────────────────────────────────────────────────────────────────────────────
# Dogfooding: o arquivo REAL do ciclo parseia no formato Q3 (CA-07)
# ─────────────────────────────────────────────────────────────────────────────

_REAL_PROGRESS = (
    Path(__file__).resolve().parents[2]
    / "memoria-v610" / f"progress-{_SLUG}.md"
)


@pytest.mark.skipif(
    not _REAL_PROGRESS.is_file(),
    reason="arquivo real do ciclo memoria-v610 ausente (projeto arquivado)",
)
def test_dogfooding_progress_real_valido():
    """CA-07 (parte arquivo real): o progress-memoria-v610.md escrito pelo
    orquestrador nas fases 1-3 parseia — read-only, zero alteração."""
    doc = pf.load_progress(_REAL_PROGRESS)
    assert doc.slug == _SLUG
    assert len(doc.updates) >= 1
    up = doc.latest
    assert up.proximo_passo_unico  # exatamente 1 item, não-vazio
    assert datetime.fromisoformat(up.timestamp)


# ─────────────────────────────────────────────────────────────────────────────
# 2.2 — trilho do orquestrador: gate escreve o progress (CA-07)
# ─────────────────────────────────────────────────────────────────────────────

class _TrivialArtifact(StrictModel):
    ok: bool


_STUB_SCHEMAS: dict[str, dict[str, type]] = {
    "execute": {"impl_log": _TrivialArtifact},
}


def _seed_state(tmp_path: Path) -> None:
    from schemas.cycle_state import CycleState

    cg.save_state(tmp_path, CycleState(
        slug=_SLUG, fase_atual=4, status="running",
        created_at=datetime(2026, 7, 3, tzinfo=timezone.utc),
    ))


def test_gate_escreve_progress_no_pass(tmp_path, monkeypatch):
    """CA-07: gate que PASSA escreve o progress pelo trilho (4 seções +
    timestamp do orquestrador); o próximo passo único aponta a próxima fase."""
    monkeypatch.setattr(cg, "PHASE_ARTIFACT_SCHEMAS", _STUB_SCHEMAS)
    _seed_state(tmp_path)
    impl = tmp_path / "impl.md"
    impl.write_text("---\nok: true\n---\n# artefato\n", encoding="utf-8")

    antes = datetime.now(timezone.utc)
    assert cg.main([
        "--project-dir", str(tmp_path), "--phase", "4",
        "--artifact", f"impl_log={impl}",
        "--feito", "MB-1..MB-7 commitados",
    ]) == 0

    doc = pf.load_progress(cg.progress_path(tmp_path, _SLUG))
    up = doc.latest
    assert up.fase is not None and "verify" in up.fase  # estado já avançou
    assert up.feito == ["MB-1..MB-7 commitados"]  # enriquecimento do chamador
    assert up.bloqueios == [pf.EMPTY_ITEM]
    assert "verify" in up.proximo_passo_unico  # aponta a próxima fase
    ts = datetime.fromisoformat(up.timestamp)
    assert ts >= antes.replace(microsecond=0)  # relógio do trilho (PROC-02)


def test_gate_escreve_bloqueio(tmp_path, monkeypatch):
    """CA-07: gate BLOQUEADO também escreve o progress — seção Bloqueios recebe
    o error_code/diagnóstico e o próximo passo único é corrigir e re-rodar."""
    monkeypatch.setattr(cg, "PHASE_ARTIFACT_SCHEMAS", _STUB_SCHEMAS)
    _seed_state(tmp_path)
    impl = tmp_path / "impl.md"
    impl.write_text("---\nok: nao-e-bool\n---\n", encoding="utf-8")

    assert cg.main([
        "--project-dir", str(tmp_path), "--phase", "4",
        "--artifact", f"impl_log={impl}",
    ]) == 3

    up = pf.load_progress(cg.progress_path(tmp_path, _SLUG)).latest
    assert up.fase is not None and "execute" in up.fase  # não avançou
    assert any("VALIDATION_FAIL" in b for b in up.bloqueios)
    assert "re-rodar o gate" in up.proximo_passo_unico

    # Duas avaliações = duas atualizações (append, histórico preservado).
    impl.write_text("---\nok: true\n---\n# ok\n", encoding="utf-8")
    assert cg.main([
        "--project-dir", str(tmp_path), "--phase", "4",
        "--artifact", f"impl_log={impl}",
    ]) == 0
    doc = pf.load_progress(cg.progress_path(tmp_path, _SLUG))
    assert len(doc.updates) == 2
    assert doc.latest.bloqueios == [pf.EMPTY_ITEM]
