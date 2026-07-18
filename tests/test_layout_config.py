"""Config única de layout (v6.2.0 / REL-06.3 — ADR-075, fecha EN-05).

Prova as duas metades do aceite do bloco MB-2:

1. **SSOT sem duplicação (CA-03 / INV-075-01):** `engine/config.py` é a ÚNICA
   definição executável de `PHASE_LABELS`/`PHASE_LABELS_V6`, do prefixo
   `History-` e do layout do arquivamento de `agents/` — o grep do aceite vira
   guard PERMANENTE (mesmo idioma do guard de `SECRET_REGEXES` do MB-1), e os
   aliases de `_paths`/`_zero_poluicao` são o MESMO objeto da config (identidade,
   nunca cópia).

2. **Renomeação propaga sem edição dupla (CA-04 / RS-CFG-006):** mudar 1 label
   (tabela v5, tabela v6, prefixo de histórico, layout de agents/) na config
   propaga aos resolvers e ao gate de zero-poluição SEM tocar `_paths.py` nem
   `_zero_poluicao.py`.

ANTI-TAUTOLOGIA (RS-CFG-006 / AT-09): os testes de renomeação usam layout
HOSTIL em tmp_path (espaços/acentos/exóticos — mesmas classes do REL-03.8) e o
ESPERADO é literal hardcoded NESTE arquivo — nunca derivado da config em
produção. O oráculo independente do layout de produção segue sendo
`tests/helpers/test_portability.py` (REL-03.8) + os literais pinados de
`tests/helpers/test_paths.py`/`tests/test_paths_v6.py`, que NÃO leem a config
(guard executável abaixo).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import config
import helpers._paths as _paths_mod
import helpers._zero_poluicao as _zp
from helpers._zero_poluicao import find_phase_artifact_orphans

_SLUG = "fixture-renome"

# Layout hostil (mesmas classes de falha do REL-03.8: espaços/acentos/exóticos).
_HOSTILE_DIR = "wórk spáce (v6.2) #cfg+lab"


def _montar_workspace(base: Path) -> Path:
    """Workspace mínimo real em tmp_path: marker na raiz (idioma REL-03.8)."""
    deep = base / "A+ AGENTS" / "engine" / "helpers"
    deep.mkdir(parents=True, exist_ok=True)
    (base / ".workspace-marker.json").write_text("{}", encoding="utf-8")
    return base


@pytest.fixture
def hostile_root(tmp_path, monkeypatch) -> Path:
    root = _montar_workspace(tmp_path / _HOSTILE_DIR)
    monkeypatch.setattr(_paths_mod, "find_workspace_root", lambda *a, **k: root)
    return root


# ─────────────────────────────────────────────────────────────────────────────
# 1. Identidade SSOT — aliases de compat são o MESMO objeto da config
# ─────────────────────────────────────────────────────────────────────────────


def test_paths_aliases_are_the_config_objects():
    """`_paths.PHASE_LABELS`/`PHASE_LABELS_V6` e `_zero_poluicao.HISTORY_PREFIX`
    são o MESMO objeto da config (alias, nunca cópia local) — uma cópia
    divergente ficaria vermelha aqui (INV-075-01)."""
    assert _paths_mod.PHASE_LABELS is config.PHASE_LABELS
    assert _paths_mod.PHASE_LABELS_V6 is config.PHASE_LABELS_V6
    assert _zp.HISTORY_PREFIX is config.HISTORY_PREFIX


def test_v6_short_name_map_is_derived_not_second_table():
    """O mapa nome-curto→id v6 é DERIVAÇÃO de PHASE_LABELS_V6 (nunca segunda
    tabela): toda chave derivada aponta para um id existente e cobre 100% da
    tabela — item novo na tabela aparece no mapa por construção."""
    derived = config.v6_short_name_to_id()
    assert set(derived.values()) == set(config.PHASE_LABELS_V6)
    for short, phase_id in derived.items():
        assert phase_id.split("-", 1)[1] == short
    # alias de compat em _paths espelha a derivação da config em produção
    assert _paths_mod._V6_PHASE_TO_LABEL == derived


# ─────────────────────────────────────────────────────────────────────────────
# 2. Guard PERMANENTE do grep (aceite CA-03 executável — INV-075-01)
# ─────────────────────────────────────────────────────────────────────────────

# Padrões de DEFINIÇÃO de layout que só podem existir em engine/config.py.
_FORBIDDEN_DEF_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("definição de tabela PHASE_LABELS(_V6)",
     re.compile(r"^\s*PHASE_LABELS(?:_V6)?\s*(?::[^=]+)?=\s*\{", re.MULTILINE)),
    ("literal de string do prefixo History-",
     re.compile(r"[\"']History-")),
    ("literal de string do arquivamento agents-v5.3.0",
     re.compile(r"[\"']agents-v5\.3\.0[\"']")),
)


def _engine_py_files() -> list[Path]:
    engine = Path(_paths_mod.__file__).resolve().parent.parent  # engine/
    return sorted(
        p for p in engine.rglob("*.py")
        if "__pycache__" not in p.parts and ".venv" not in p.parts
    )


def test_layout_literals_defined_only_in_config():
    """Grep do aceite REL-06.3 como teste PERMANENTE: nenhuma definição/literal
    de layout duplicado em engine/**/*.py fora de config.py (linhas de
    comentário ignoradas; docstrings usam crase, não aspas — prosa não conta)."""
    files = _engine_py_files()
    assert len(files) >= 20, "varredura suspeita de vazia — sanidade anti-vácuo"
    offenders: list[str] = []
    for p in files:
        if p.name == "config.py" and p.parent.name == "engine":
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        code_lines = "\n".join(
            ln for ln in text.splitlines() if not ln.lstrip().startswith("#")
        )
        for rotulo, pat in _FORBIDDEN_DEF_PATTERNS:
            if pat.search(code_lines):
                offenders.append(f"{p.name}: {rotulo}")
    assert offenders == [], (
        "literal de layout duplicado fora de engine/config.py (edite a config, "
        f"não o consumidor — ADR-075/EN-05): {offenders}"
    )


def test_config_itself_defines_all_layout_vocabulary():
    """Anti-vácuo do guard: config.py CONTÉM cada padrão vigiado (se o
    vocabulário migrar de arquivo, o guard precisa migrar junto)."""
    src = Path(config.__file__).read_text(encoding="utf-8")
    for rotulo, pat in _FORBIDDEN_DEF_PATTERNS:
        assert pat.search(src), f"config.py não define mais: {rotulo}"


def test_config_is_stdlib_only_and_validates_on_import():
    """K-03/INV-075-03: config importável sem dependência externa (só stdlib) e
    com validação por import (_validate executada no módulo)."""
    src = Path(config.__file__).read_text(encoding="utf-8")
    imports = re.findall(r"^(?:import|from)\s+([A-Za-z_][\w.]*)", src, re.MULTILINE)
    assert set(imports) <= {"__future__", "re"}, (
        f"config.py ganhou dependência não-stdlib-mínima: {sorted(set(imports))}"
    )
    assert re.search(r"^_validate\(\)", src, re.MULTILINE), (
        "config.py deixou de validar no import (_validate())"
    )


# ─────────────────────────────────────────────────────────────────────────────
# 3. RENOMEAÇÃO propaga sem edição dupla (CA-04 — oráculo independente)
# ─────────────────────────────────────────────────────────────────────────────


def test_rename_v5_phase_propagates_to_resolvers_and_scaffold(
    hostile_root, monkeypatch
):
    """Renomear 1 fase v5 NA CONFIG propaga a phase_dir + ensure_project_scaffold
    sem tocar _paths.py. Esperado = literal DESTE teste (não derivado da config)."""
    renamed = dict(config.PHASE_LABELS)
    del renamed["08-staff"]
    renamed["08-estado-maior"] = "08-Estado-Maior"
    monkeypatch.setattr(config, "PHASE_LABELS", renamed)

    d = _paths_mod.phase_dir(_SLUG, "08-estado-maior")
    assert d.name == "08-Estado-Maior-fixture-renome"  # literal-oráculo
    with pytest.raises(ValueError):
        _paths_mod.phase_dir(_SLUG, "08-staff")  # o nome velho morre junto

    created = _paths_mod.ensure_project_scaffold(_SLUG)
    hist = _paths_mod.project_history_dir(_SLUG)
    assert (hist / "08-Estado-Maior-fixture-renome").is_dir()
    assert not (hist / "08-Staff-fixture-renome").exists()
    assert created["08-estado-maior"].is_dir()


def test_rename_v6_phase_propagates_including_derived_short_name(
    hostile_root, monkeypatch
):
    """Renomear 1 fase v6 NA CONFIG propaga a phase_dir_v6 INCLUSIVE pelo nome
    curto (mapa derivado — nenhuma segunda tabela a editar)."""
    renamed = dict(config.PHASE_LABELS_V6)
    del renamed["04-execute"]
    renamed["04-forja"] = "04-Forja"
    monkeypatch.setattr(config, "PHASE_LABELS_V6", renamed)

    d = _paths_mod.phase_dir_v6("piloto", "forja")  # nome curto DERIVADO
    assert d.name == "04-Forja-piloto"  # literal-oráculo
    assert _paths_mod.phase_dir_v6("piloto", "04-forja") == d
    assert _paths_mod.phase_dir_v6("piloto", "04-Forja") == d
    with pytest.raises(ValueError):
        _paths_mod.phase_dir_v6("piloto", "execute")


def test_rename_history_prefix_propagates_to_paths_and_zero_poluicao_gate(
    hostile_root, monkeypatch
):
    """Renomear o prefixo de histórico NA CONFIG propaga a project_history_dir
    E ao gate de zero-poluição (que classifica roteado × órfão pelo prefixo) —
    zero edição em _paths.py/_zero_poluicao.py."""
    monkeypatch.setattr(config, "HISTORY_PREFIX", "Historico-")

    hist = _paths_mod.project_history_dir(_SLUG)
    assert hist.name == "Historico-fixture-renome"  # literal-oráculo
    _paths_mod.ensure_project_scaffold(_SLUG)

    proj = _paths_mod.project_dir(_SLUG)
    dentro = _paths_mod.phase_dir(_SLUG, "00-brief") / f"context-{_SLUG}.md"
    dentro.write_text("# roteado sob o prefixo novo", encoding="utf-8")
    assert find_phase_artifact_orphans(proj) == []  # roteado ⇒ não-órfão

    # Controle negativo: fora do prefixo novo o gate AINDA morde.
    leak = proj / f"escopo-{_SLUG}.md"
    leak.write_text("# vazou", encoding="utf-8")
    assert leak in find_phase_artifact_orphans(proj)


def test_rename_agents_archive_layout_propagates(hostile_root, monkeypatch):
    """Mudar o layout do arquivamento de agents/ NA CONFIG repointa agents_dir()
    sem edição em _paths.py."""
    monkeypatch.setattr(
        config, "AGENTS_ARCHIVE_SEGMENTS", ("Arquivo", "agentes-legado")
    )
    d = _paths_mod.agents_dir()
    assert d == hostile_root / "Arquivo" / "agentes-legado"  # literal-oráculo
    assert _paths_mod.pipeline_dir() == d  # delegação preservada


# ─────────────────────────────────────────────────────────────────────────────
# 4. Anti-tautologia (RS-CFG-006): o oráculo independente NÃO lê a config
# ─────────────────────────────────────────────────────────────────────────────


def test_independent_oracles_do_not_import_config():
    """INV-075-02: o teste de portabilidade REL-03.8 e os testes-oráculo de
    paths (literais pinados) NÃO importam a config — mudar a config nunca muda
    o esperado deles automaticamente."""
    tests_dir = Path(__file__).resolve().parent
    oracles = (
        tests_dir / "helpers" / "test_portability.py",
        tests_dir / "helpers" / "test_paths.py",
        tests_dir / "test_paths_v6.py",
    )
    import_config = re.compile(r"^\s*(?:import\s+config\b|from\s+config\s+import)", re.MULTILINE)
    for p in oracles:
        assert p.is_file(), f"oráculo independente sumiu: {p}"
        assert not import_config.search(p.read_text(encoding="utf-8")), (
            f"{p.name} passou a ler a config — tautologia (RS-CFG-006/AT-09)"
        )
