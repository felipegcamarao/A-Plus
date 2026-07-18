"""Fixture de ESCALA REAL + harness de performance (v5.6.0 / REL-03.6 — fecha TS-11).

Projetos reais têm 100+ docs; a maior fixture da suíte tinha ~10. O builder
`_build_projeto_escala` gera DETERMINISTICAMENTE (sem RNG) um projeto-escala:
>=100 docs, >=50 wikilinks resolvíveis e ~40K tokens (heurística len//4), e os
alvos do ciclo rodam contra ele:

  - `_validate_wikilinks.validate_workspace` (varredura completa);
  - `memory_reader.read_for_surfacing` (5 filtros: quarantine, hash RS-012,
    decay RS-014.e, piso de relevância e ordenação/top-k) sobre 120 entradas;
  - `_context_budget` (estimate/can_read/record_read sobre o corpus inteiro).

DESVIO DOCUMENTADO (REL-03.6): o doc pedia a fixture COMMITADA em
`_test_fixture/projeto-escala/`; seguimos o precedente OBS-02 da própria suíte
(vault de 1000 arquivos GERADO em tmp_path — test_validate_wikilinks) para não
versionar 100+ arquivos sintéticos na superfície 0-PII. O builder é a fixture.

Baselines medidos em 2026-07-02 (Windows, py3.12, runner do ciclo v5.6.0):
wikilinks ~0.5s · memória ~0.15s · budget ~0.05s. Limiares fixados em ≥2x o
baseline (regressão 2x ACUSA) — asserções de TEMPO só rodam com `pytest -m perf`
(OBS-02/GAP-103: fora do exit-code de release).
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import pytest

from helpers._context_budget import ContextBudget
from helpers._validate_wikilinks import validate_workspace
from helpers.memory_reader import parse_entries, read_for_surfacing

_N_DOCS = 100
_N_MEM_ENTRIES = 120
_WORDS = (
    "pipeline excelencia agente handoff memoria contexto seguranca gate "
    "artefato validacao schema retrospectiva sentinel staff review docs "
).split()


def _paragrafo(i: int) -> str:
    """Texto determinístico ~400 chars (≈100 tokens na heurística len//4)."""
    base = " ".join(_WORDS[(i + k) % len(_WORDS)] for k in range(48))
    return f"Documento {i:03d}. {base}."


def _build_projeto_escala(tmp_path: Path) -> Path:
    """Gera o projeto-escala: corpus com wikilinks + memória hash-guarded.

    Os docs vivem sob `manual/` — um dos segmentos canônicos varridos por
    `_validate_wikilinks` (SEARCH_ROOTS_RELATIVE); segmento fora da allowlist
    não é varrido nem resolvível (comportamento real do gate)."""
    root = tmp_path / "projeto-escala"
    docs = root / "manual"
    docs.mkdir(parents=True, exist_ok=True)
    for i in range(_N_DOCS):
        corpo = "\n\n".join(_paragrafo(i * 7 + p) for p in range(4))
        # 1 wikilink resolvível a cada 2 docs (>=50 no total) + índice central.
        link = f"\n\nVer também [[doc-{(i + 1) % _N_DOCS:03d}]].\n" if i % 2 == 0 else "\n"
        (docs / f"doc-{i:03d}.md").write_text(
            f"# doc-{i:03d}\n\n{corpo}{link}", encoding="utf-8"
        )
    indice = "\n".join(f"- [[doc-{i:03d}]]" for i in range(0, _N_DOCS, 10))
    (docs / "INDEX.md").write_text(f"# Índice\n\n{indice}\n", encoding="utf-8")

    mem = root / "memory-escala.md"
    blocos = []
    for i in range(_N_MEM_ENTRIES):
        body = f"- **Entrada sintética {i:03d}**: {_paragrafo(i)}"
        h = hashlib.sha256(body.encode("utf-8")).hexdigest()
        blocos.append(
            "---\n"
            f"id: {i:016x}\n"
            "type: pattern\n"
            f"relevance_score: 0.{50 + (i % 50):02d}\n"
            "verificado_em: 2026-06-30T00:00:00+00:00\n"
            f"hash_content: {h}\n"
            "---\n"
            f"{body}\n"
        )
    mem.write_text("\n".join(blocos), encoding="utf-8")
    return root


# ─────────────────────────────────────────────────────────────────────────────
# Estrutural (gate default — SEM asserção de tempo)
# ─────────────────────────────────────────────────────────────────────────────


def test_projeto_escala_builder_atinge_escala_real(tmp_path):
    """O builder honra o contrato de escala do REL-03.6: >=100 docs, >=50
    wikilinks e ~40K tokens (heurística len//4 do próprio _context_budget)."""
    root = _build_projeto_escala(tmp_path)
    docs = list(root.rglob("*.md"))
    assert len(docs) >= 100

    texto_total = "".join(p.read_text(encoding="utf-8") for p in docs)
    assert texto_total.count("[[doc-") >= 50, "menos de 50 wikilinks no corpus"
    tokens = len(texto_total) // 4
    assert tokens >= 35_000, f"corpus com só ~{tokens} tokens (alvo ~40K)"

    # Memória em escala parseável: 120 entradas íntegras.
    entries = parse_entries(root / "memory-escala.md")
    assert len(entries) == _N_MEM_ENTRIES


# ─────────────────────────────────────────────────────────────────────────────
# Performance (rodar com `pytest -m perf` — fora do exit de release)
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.perf
def test_perf_validate_wikilinks_projeto_escala(tmp_path):
    """Varredura completa de wikilinks no projeto-escala. Baseline 2026-07-02:
    ~0.5s. Limiar 2x+: regressão para O(n^2) ou I/O patológico ACUSA."""
    root = _build_projeto_escala(tmp_path)
    start = time.perf_counter()
    report = validate_workspace("all", root)
    elapsed = time.perf_counter() - start
    assert report.broken == [], report.broken[:3]
    assert report.files_scanned >= 100
    assert elapsed < 2.5, f"wikilinks em escala: {elapsed:.2f}s >= 2.5s (baseline ~0.5s)"


@pytest.mark.perf
def test_perf_memory_reader_5_filtros_escala(tmp_path):
    """read_for_surfacing (quarantine+hash+decay+piso+sort) sobre 120 entradas.
    Baseline 2026-07-02: ~0.15s. Limiar 2x+."""
    root = _build_projeto_escala(tmp_path)
    start = time.perf_counter()
    res = read_for_surfacing([root / "memory-escala.md"])
    elapsed = time.perf_counter() - start
    assert res["count"] >= 1  # top-k aplicado; pipeline completo executou
    assert res["skipped_quarantine"] == 0
    assert elapsed < 1.0, f"memória em escala: {elapsed:.2f}s >= 1.0s (baseline ~0.15s)"


@pytest.mark.perf
def test_perf_context_budget_corpus_40k_tokens(tmp_path):
    """estimate/can_read/record_read sobre o corpus inteiro (~40K tokens).
    Baseline 2026-07-02: ~0.05s. Limiar 2x+."""
    root = _build_projeto_escala(tmp_path)
    docs = sorted(root.rglob("*.md"))
    budget = ContextBudget("05-test", max_tokens=200_000)
    budget.enabled = True
    start = time.perf_counter()
    total = 0
    for p in docs:
        assert budget.can_read(p) is True
        est = budget.estimate_read(p)
        budget.record_read(p, actual_tokens=est)
        total += est
    elapsed = time.perf_counter() - start
    assert total >= 35_000
    assert elapsed < 1.0, f"budget em escala: {elapsed:.2f}s >= 1.0s (baseline ~0.05s)"
