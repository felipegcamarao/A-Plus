"""MB-3 (v6.2.0 / REL-06.4 — ADR-076): stress multi-processo do SafeLog.

Condição de release 3 do passaporte engine-v620 (EN-06): N processos REAIS
escrevendo concorrentemente no MESMO safelog de teste (tmp_path, NUNCA o real)
sem NENHUMA linha corrompida, perdida ou duplicada — o benchmark do MB-3 mediu
que o mecanismo anterior (`O_APPEND` emulado pela CRT do Windows) perdia/
corrompia linhas sob contenção (563 perdidas + 12 corrompidas em 2000).

Cobertura:
  1. Stress N×M com processos reais (subprocess, RS-SEG-013: argv list +
     timeout + shell=False): contagem EXATA, todas as linhas parseáveis
     contra `SafeLogEntry`, zero duplicata (ids únicos), nenhum intermediário
     (`.part`/`.merging`) sobrevivente ao merge (RS-SLG-004).
  2. Caminho de contenção determinístico (lock seguro pelo teste): a linha
     vai para a fila do PRÓPRIO PID, o conteúdo intermediário é schema-válido
     (MESMA cadeia de sanitização do principal — RS-SLG-004) e o merge da
     leitura consome e REMOVE a fila.
  3. Anti-leak sob contenção: entrada inválida NÃO gera fila nem linha
     (a validação `SafeLogEntry` precede qualquer byte em disco).

Sem asserção de TEMPO (RS-DOS-001) — integridade, não latência.
100% em tmp_path (RS-TE-007).
"""
from __future__ import annotations

import json
import subprocess
import sys
import warnings
from pathlib import Path
from uuid import uuid4

from helpers import safelog as safelog_mod
from helpers.safelog import (
    SAFELOG_FILENAME,
    _release_merge_lock,
    _try_acquire_merge_lock,
    log_execution,
    read_safelog,
)
from schemas.safelog_schema import SafeLogEntry

# Diretório engine/ (cwd dos workers — mesmo idioma PROC-04 da suíte).
ENGINE_DIR = Path(safelog_mod.__file__).resolve().parents[1]

N_PROCS = 6
M_LINES = 80

# Worker: espera a largada (go-file) e loga M linhas com ids únicos wid-i.
# Recebe TUDO por argv (nenhum path interpolado em código — RS-SEG-013).
_WORKER_SRC = """
import sys, time
from pathlib import Path
from uuid import UUID
from helpers.safelog import log_execution

project_dir = Path(sys.argv[1]); wid = int(sys.argv[2]); n = int(sys.argv[3])
run_id = UUID(sys.argv[4]); go_file = Path(sys.argv[5])
deadline = time.monotonic() + 60.0
while not go_file.exists():
    if time.monotonic() > deadline:
        sys.exit(3)
    time.sleep(0.002)
for i in range(n):
    entry = log_execution(run_id=run_id, agent_name="04-executor", phase="F04",
                          step="mp-{}-{}".format(wid, i), status="success",
                          latency_ms=1 + i, cost_usd=0.0001,
                          project_path=project_dir)
    if entry is None:
        sys.exit(2)
sys.exit(0)
"""


def _leftover_intermediates(project_dir: Path) -> list[Path]:
    """Filas por-PID e claims de merge remanescentes (deve ser vazio pós-merge)."""
    return sorted(project_dir.glob(SAFELOG_FILENAME + ".*.part")) + sorted(
        project_dir.glob(SAFELOG_FILENAME + ".*.part.merging")
    )


def test_stress_n_processos_zero_perda_corrupcao_duplicata(tmp_path: Path):
    """N processos reais × M linhas com largada simultânea: integridade TOTAL."""
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    go_file = tmp_path / "go"
    rid = uuid4()

    procs = [
        subprocess.Popen(  # noqa: S603 — argv list literal, shell=False (RS-SEG-013)
            [sys.executable, "-c", _WORKER_SRC,
             str(project_dir), str(wid), str(M_LINES), str(rid), str(go_file)],
            cwd=str(ENGINE_DIR),
            shell=False,
        )
        for wid in range(N_PROCS)
    ]
    go_file.write_text("go", encoding="utf-8")  # largada: contenção máxima
    for p in procs:
        assert p.wait(timeout=120) == 0, "worker de stress falhou (linha None?)"

    # Leitura canônica (faz o merge final das filas pendentes).
    entries, errors = read_safelog(project_dir)

    # ZERO linha corrompida (nenhum erro de parse/validação).
    assert errors == [], f"linhas corrompidas no safelog sob concorrência: {errors}"
    # ZERO linha perdida e ZERO duplicada: contagem exata + ids únicos.
    expected = {f"mp-{w}-{i}" for w in range(N_PROCS) for i in range(M_LINES)}
    got = [e.step for e in entries]
    assert len(got) == N_PROCS * M_LINES
    assert len(set(got)) == len(got), "linha DUPLICADA no safelog"
    assert set(got) == expected, "linha PERDIDA no safelog"
    assert all(isinstance(e, SafeLogEntry) for e in entries)

    # Higiene RS-SLG-004: nenhum intermediário sobrevive ao merge da leitura
    # (o lockfile sidecar é permanente por design e não contém dados).
    assert _leftover_intermediates(project_dir) == []
    lock_file = project_dir / (SAFELOG_FILENAME + ".lock")
    if lock_file.exists():
        assert lock_file.stat().st_size == 0, "lockfile não pode conter dados"

    # Arquivo FÍSICO íntegro linha a linha (além do parse do read_safelog):
    raw = (project_dir / SAFELOG_FILENAME).read_text(encoding="utf-8")
    physical = [ln for ln in raw.splitlines() if ln.strip()]
    assert len(physical) == N_PROCS * M_LINES
    for ln in physical:
        SafeLogEntry.model_validate(json.loads(ln))


def test_contencao_usa_fila_propria_sanitizada_e_merge_consome(tmp_path: Path):
    """Contenção determinística: com o lock OCUPADO, a linha vai para a fila do
    próprio PID; o intermediário é schema-válido (mesma cadeia de sanitização —
    RS-SLG-004) e o merge da leitura o consome e REMOVE."""
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    rid = uuid4()

    lock_fd = _try_acquire_merge_lock(project_dir)
    assert lock_fd is not None
    try:
        entry = log_execution(
            run_id=rid, agent_name="04-executor", phase="F04",
            step="contido-1", status="success", project_path=project_dir,
        )
        assert entry is not None
        # Sob contenção a linha vai para um arquivo de fila ÚNICO por escrita
        # (`safelog.jsonl.<pid>.<uuid>.part`), publicado por rename atômico.
        parts = list(project_dir.glob(SAFELOG_FILENAME + ".*.part"))
        assert len(parts) == 1, "a escrita contida deve produzir 1 arquivo de fila"
        part = parts[0]
        # Principal ainda NÃO tem a linha (ela está na fila, aguardando merge).
        main = project_dir / SAFELOG_FILENAME
        assert (not main.exists()) or ("contido-1" not in
                                       main.read_text(encoding="utf-8"))
        # Intermediário passa pela MESMA cadeia: linha jsonl schema-válida.
        for ln in part.read_text(encoding="utf-8").splitlines():
            parsed = SafeLogEntry.model_validate(json.loads(ln))
            assert parsed.step == "contido-1"
    finally:
        _release_merge_lock(lock_fd)

    # Merge-on-read consome a fila: entrada visível, intermediário REMOVIDO.
    entries, errors = read_safelog(project_dir)
    assert errors == []
    assert [e.step for e in entries] == ["contido-1"]
    assert _leftover_intermediates(project_dir) == []


def test_contencao_nao_grava_entrada_invalida(tmp_path: Path):
    """Anti-leak preservado no caminho de contenção: entrada que falha a
    validação `SafeLogEntry` NÃO produz fila nem linha (a validação precede
    qualquer byte em disco — cadeia idêntica ao caminho direto)."""
    project_dir = tmp_path / "proj"
    project_dir.mkdir()

    lock_fd = _try_acquire_merge_lock(project_dir)
    assert lock_fd is not None
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = log_execution(
                run_id=uuid4(), agent_name="04-executor",
                phase="fase-invalida-fora-do-regex", step="x",
                status="success", project_path=project_dir,
            )
        assert result is None
        assert any("validação falhou" in str(w.message) for w in caught)
        # Entrada inválida não gera fila (nem .part nem .tmp) nem principal.
        assert not list(project_dir.glob(SAFELOG_FILENAME + ".*.part"))
        assert not list(project_dir.glob(SAFELOG_FILENAME + ".*.tmp"))
        assert not (project_dir / SAFELOG_FILENAME).exists()
    finally:
        _release_merge_lock(lock_fd)


def test_stress_repetido_e_estavel_em_leituras_sucessivas(tmp_path: Path):
    """Estabilidade: segunda rodada de escrita + leituras repetidas não geram
    re-merge espúrio (idempotência da leitura) nem alteram a contagem."""
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    rid = uuid4()
    for i in range(5):
        assert log_execution(
            run_id=rid, agent_name="04-executor", phase="F04",
            step=f"warm-{i}", status="success", project_path=project_dir,
        ) is not None
    first, errors_first = read_safelog(project_dir)
    assert errors_first == []
    for _ in range(3):
        again, errors = read_safelog(project_dir)
        assert errors == []
        assert [e.step for e in again] == [e.step for e in first]
    assert _leftover_intermediates(project_dir) == []
