"""MB-3 / passo 3.2 (REL-05.5) — caminho ÚNICO de escrita de memória (CA-19).

Duas garantias que fecham a parte código do PR-08 (docs/memoria-apis.md):

1. **Fitness de superfície** (AST, mesmo idioma de `test_mbj_subprocess.py`):
   nenhum call-site de escrita em arquivo do engine referencia path de memória
   fora do trio sancionado do pipeline de validação — `memory_writer.py`
   (write_entry, RS-012/013), `memory_reader.py` (`_quarantine_in_place`,
   quarentena read-time RS-012/014) e `_audit.py` (trilho RS-015). Controle
   positivo com snippet sintético violador prova que o scanner não é vácuo.

2. **CLI wrapper FINO 1:1**: `memory_writer.main()` delega 100% a `write_entry`
   — nenhuma defesa (hash/quarantine/audit) duplicada nem desviada no caminho
   da CLI; exit codes estáveis (0 ok / 1 runtime / 2 validação) preservados.
"""
from __future__ import annotations

import ast
import json

from helpers._paths import engine_dir

# Módulos SANCIONADOS a tocar arquivos de memória (pipeline de validação ADR-007):
_SANCTIONED = {"memory_writer.py", "memory_reader.py", "_audit.py"}

_WRITE_MODES = ("w", "a", "x", "+")
_COPY_FUNCS = {"copy", "copy2", "copyfile", "copyfileobj", "move", "replace"}
_MEMORY_TOKENS = ("memory", "patterns.md", "antipatterns.md", "workflows.md")


def _mode_is_write(call: ast.Call, mode_pos: int) -> bool:
    """Extrai o argumento `mode` de open/fdopen; ausente => leitura (não-write)."""
    mode_node = None
    if len(call.args) > mode_pos:
        mode_node = call.args[mode_pos]
    else:
        for kw in call.keywords:
            if kw.arg == "mode":
                mode_node = kw.value
    if isinstance(mode_node, ast.Constant) and isinstance(mode_node.value, str):
        return any(m in mode_node.value for m in _WRITE_MODES)
    # mode dinâmico (variável): conservador — trata como possível write.
    return mode_node is not None


def _is_write_sink(call: ast.Call) -> bool:
    func = call.func
    if isinstance(func, ast.Name) and func.id == "open":
        return _mode_is_write(call, 1)
    if isinstance(func, ast.Attribute):
        if func.attr in {"write_text", "write_bytes"}:
            return True
        if isinstance(func.value, ast.Name):
            if func.value.id == "os" and func.attr in {"replace", "rename"}:
                return True
            if func.value.id == "os" and func.attr == "fdopen":
                return _mode_is_write(call, 1)
            if func.value.id == "shutil" and func.attr in _COPY_FUNCS:
                return True
        if func.attr == "open":  # Path.open / io.open
            return _mode_is_write(call, 1)
    return False


def _memory_write_violations(tree: ast.AST, filename: str) -> list[str]:
    """Write-sinks cuja expressão referencia path de memória (heurística textual
    sobre o unparse do call — pega literais e nomes como memory_dir())."""
    out: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not _is_write_sink(node):
            continue
        rendered = ast.unparse(node).lower()
        if any(tok in rendered for tok in _MEMORY_TOKENS):
            out.append(f"{filename}:{node.lineno} escreve em path de memoria: {rendered[:120]}")
    return out


def test_single_write_path_engine():
    """CA-19: zero escrita em memory/*.md fora do trio sancionado no engine."""
    violations: list[str] = []
    scanned = 0
    for path in sorted(engine_dir().rglob("*.py")):
        if path.name in _SANCTIONED:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        scanned += 1
        violations.extend(_memory_write_violations(tree, path.name))
    assert scanned >= 20, f"varredura leu poucos .py ({scanned}) — engine_dir errado?"
    assert not violations, (
        "escrita de memoria FORA do memory_writer/memory_reader/_audit "
        "(RS-012/013/015 exigem o caminho unico):\n  " + "\n  ".join(violations)
    )


def test_single_write_path_scanner_positive_control():
    """Anti-vácuo: o scanner FLAGRA um violador sintético (edição direta)."""
    snippet = (
        "from pathlib import Path\n"
        "def burla(memory_dir):\n"
        "    (memory_dir() / 'patterns.md').write_text('injetado')\n"
        "    open('../memory/antipatterns.md', 'a').write('x')\n"
    )
    tree = ast.parse(snippet)
    found = _memory_write_violations(tree, "sintetico.py")
    assert len(found) == 2, f"scanner deixou passar violacao sintetica: {found}"


def test_cli_wrapper_thin_1to1(tmp_path, monkeypatch):
    """CA-19: main() da CLI delega 100% a write_entry — mesmos argumentos, mesmo
    resultado, nenhuma defesa própria no caminho (wrapper fino 1:1)."""
    from helpers import memory_writer

    input_raw = tmp_path / "input.txt"
    body = tmp_path / "body.md"
    input_raw.write_text("bruto original", encoding="utf-8")
    body.write_text("licao aprendida sem inline-code", encoding="utf-8")

    recorded: dict = {}
    sentinel = {
        "entry_id": "fake-id", "quarantine": False,
        "hash_content": "fake-hash", "audit_appended": True, "matches": [],
    }

    def _fake_write_entry(**kwargs):
        recorded.update(kwargs)
        return sentinel

    monkeypatch.setattr(memory_writer, "write_entry", _fake_write_entry)
    argv = [
        "--file", str(tmp_path / "mem" / "patterns.md"),
        "--tipo", "pattern",
        "--projeto", "slug-x", "--arquivo", "a/b.md",
        "--sessao_id", "s-1", "--data", "2026-07-03T00:00:00",
        "--input-raw-file", str(input_raw), "--body-file", str(body),
        "--tags", "t1, t2",
        "--audit-file", str(tmp_path / "audit.md"),
    ]
    rc = memory_writer.main(argv)

    assert rc == 0
    # Delegação 1:1: tudo que a CLI faz é parsear/ler arquivos e repassar.
    assert recorded["tipo"] == "pattern"
    assert recorded["origem"] == {
        "projeto": "slug-x", "arquivo": "a/b.md",
        "sessao_id": "s-1", "data": "2026-07-03T00:00:00",
    }
    assert recorded["body"] == "licao aprendida sem inline-code"
    assert recorded["input_raw"] == "bruto original"
    assert recorded["context_tags"] == ["t1", "t2"]
    assert str(recorded["audit_file"]) == str(tmp_path / "audit.md")
    # Nenhuma defesa duplicada: com write_entry mockado, NADA foi escrito.
    assert not (tmp_path / "mem").exists()
    assert not (tmp_path / "audit.md").exists()


def test_cli_exit_codes_map_write_entry_errors(tmp_path, monkeypatch, capsys):
    """Exit codes do doc (memoria-apis.md): validação → 2; runtime → 1."""
    from helpers import memory_writer

    input_raw = tmp_path / "i.txt"
    body = tmp_path / "b.md"
    input_raw.write_text("x", encoding="utf-8")
    body.write_text("y", encoding="utf-8")
    argv = [
        "--file", str(tmp_path / "m.md"), "--tipo", "pattern",
        "--projeto", "p", "--arquivo", "a", "--sessao_id", "s",
        "--data", "d", "--input-raw-file", str(input_raw),
        "--body-file", str(body), "--tags", "t",
    ]

    monkeypatch.setattr(
        memory_writer, "write_entry",
        lambda **kw: (_ for _ in ()).throw(ValueError("invalido")),
    )
    assert memory_writer.main(argv) == 2
    assert json.loads(capsys.readouterr().err)["error"] == "validation"

    monkeypatch.setattr(
        memory_writer, "write_entry",
        lambda **kw: (_ for _ in ()).throw(RuntimeError("patterns ausentes")),
    )
    assert memory_writer.main(argv) == 1
    assert json.loads(capsys.readouterr().err)["error"] == "runtime"
