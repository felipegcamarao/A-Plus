"""MB-J / passo 9.4 — sanitização de subprocess (RS-SEG-013 / AT-09).

Garante, por AUDITORIA ESTÁTICA (AST) de TODO o engine, que nenhum call-site de
processo do SO (git/pytest/bandit/…) usa `shell=True`, `os.system`/`os.popen`, nem
passa um COMANDO-STRING (str literal / f-string / concatenação) como primeiro
argumento — só argv-lista literal ou variável validada. Mais o controle
comportamental: o wrapper único `_run_subprocess` rejeita string-smuggling
(não-`list[str]` → `ValueError`), de modo que metacaracteres de shell jamais são
interpretados (shell=False). Complementa o cenário T5 do harness MB-H (que prova o
comportamento em runtime) com a garantia de SUPERFÍCIE (nenhum novo call-site escapa).
"""
from __future__ import annotations

import ast

from helpers._paths import engine_dir

_SUBPROCESS_FUNCS = {"run", "call", "check_call", "check_output", "Popen", "getoutput", "getstatusoutput"}
# tipos de nó que, como 1º argumento de subprocess, denotam um COMANDO-STRING (perigoso).
_STRING_CMD_NODES = (ast.JoinedStr, ast.BinOp)


def _is_str_constant(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _iter_py_files():
    return sorted(engine_dir().rglob("*.py"))


def test_subprocess_no_shell_injection():
    violations: list[str] = []
    scanned = 0
    subprocess_calls = 0

    for path in _iter_py_files():
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=str(path))
        except SyntaxError:
            continue
        scanned += 1
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func

            # (1) os.system / os.popen — proibidos
            if isinstance(func, ast.Attribute) and func.attr in {"system", "popen"} \
                    and isinstance(func.value, ast.Name) and func.value.id == "os":
                violations.append(f"{path.name}:{node.lineno} usa os.{func.attr}() (proibido — RS-SEG-013)")
                continue

            # identifica chamadas de subprocess (subprocess.run/Popen/... ou nome importado)
            is_subproc = (
                isinstance(func, ast.Attribute)
                and func.attr in _SUBPROCESS_FUNCS
                and isinstance(func.value, ast.Name)
                and func.value.id == "subprocess"
            )
            if not is_subproc:
                continue
            subprocess_calls += 1

            # (2) shell=True em qualquer call-site de subprocess
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    violations.append(f"{path.name}:{node.lineno} usa shell=True (RS-SEG-013/AT-09)")

            # (3) 1º argumento posicional NÃO pode ser comando-string (str/f-string/concat)
            if node.args:
                first = node.args[0]
                if _is_str_constant(first) or isinstance(first, _STRING_CMD_NODES):
                    violations.append(
                        f"{path.name}:{node.lineno} passa COMANDO-STRING como argv "
                        "(esperado list[str] literal ou variável validada — RS-SEG-013)"
                    )

    assert scanned >= 20, f"auditoria varreu poucos .py ({scanned}) — engine_dir provavelmente errado"
    assert subprocess_calls >= 1, "nenhum call-site de subprocess encontrado — auditoria provavelmente quebrada"
    assert not violations, "call-sites de subprocess inseguros:\n  " + "\n  ".join(violations)


def test_run_subprocess_rejects_string_smuggling():
    """Controle comportamental: o wrapper único rejeita não-`list[str]` (string-smuggling)."""
    from _search_engines import _run_subprocess

    for bad in ("git diff && rm -rf /", ["git", 1], "ls; cat /etc/passwd", ("git", "status")):
        try:
            _run_subprocess(bad)  # type: ignore[arg-type]
        except ValueError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"esperado ValueError p/ {bad!r}, veio {type(exc).__name__}") from exc
        else:
            raise AssertionError(f"_run_subprocess aceitou input inseguro: {bad!r}")
