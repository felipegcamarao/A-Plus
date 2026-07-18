"""MB-3 / passo 3.1 (REL-05.5) — CLI de memória funcional nos DOIS modos de invocação.

Bug conhecido da fase spec (CA-20): os imports bare de `_audit`/`_paths`/`_yaml_codec`
só resolviam em modo script (`python helpers\\memory_reader.py`, helpers/ em
sys.path[0]); em modo pacote (`python -m helpers.memory_reader`, cwd engine/ —
PROC-04) o processo morria com `ModuleNotFoundError: _audit`. A correção é o
padrão híbrido try/except ImportError já usado em `_cycle_gate.py` e
`_validate_wikilinks.py`.

Estes testes provam o contrato por SUBPROCESS real (argv-list, RS-009/RS-SEG-013;
nunca shell=True), sempre com cwd em `engine/` (PROC-04): as 4 combinações
(2 módulos x 2 modos) retornam exit 0 no `--help`. `_integrity` (Módulo 3 do
pipeline de validação de memória, RS-011) compartilhava o defeito e entra na
mesma prova. `--help` não escreve nada — nenhum sentinel-memory/ órfão nasce.
"""
from __future__ import annotations

import subprocess
import sys

from helpers._paths import engine_dir


def _run_help(argv_prefix: list[str]) -> subprocess.CompletedProcess:
    """Executa `<python> <argv_prefix> --help` com cwd=engine/ (PROC-04)."""
    return subprocess.run(
        [sys.executable, *argv_prefix, "--help"],
        capture_output=True,
        text=True,
        cwd=str(engine_dir()),
    )


def _assert_help_ok(proc: subprocess.CompletedProcess, <REDACTED-CONFIG_KEY_GENERIC> -> None:
    assert proc.returncode == 0, (
        f"esperado exit 0, veio {proc.returncode} — stderr:\n{proc.stderr}"
    )
    assert "ModuleNotFoundError" not in proc.stderr, proc.stderr
    assert token in proc.stdout, f"usage esperado no stdout:\n{proc.stdout}"


def test_memory_reader_module_mode():
    """CA-20: python -m helpers.memory_reader --help, cwd engine/ → exit 0."""
    _assert_help_ok(_run_help(["-m", "helpers.memory_reader"]), "--files")


def test_memory_reader_script_mode():
    """CA-20: python helpers/memory_reader.py --help, cwd engine/ → exit 0."""
    _assert_help_ok(_run_help(["helpers/memory_reader.py"]), "--files")


def test_memory_writer_module_mode():
    """CA-20: python -m helpers.memory_writer --help, cwd engine/ → exit 0."""
    _assert_help_ok(_run_help(["-m", "helpers.memory_writer"]), "--tipo")


def test_memory_writer_script_mode():
    """CA-20: python helpers/memory_writer.py --help, cwd engine/ → exit 0."""
    _assert_help_ok(_run_help(["helpers/memory_writer.py"]), "--tipo")


def test_integrity_dual_mode():
    """_integrity compartilhava o defeito (from _audit / import _paths bare):
    os dois modos de invocação retornam exit 0 no --help (mesma correção)."""
    _assert_help_ok(_run_help(["-m", "helpers._integrity"]), "usage")
    _assert_help_ok(_run_help(["helpers/_integrity.py"]), "usage")
