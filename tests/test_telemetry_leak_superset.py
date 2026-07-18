"""test_telemetry_leak_superset.py — MB-1 engine-v620 (REL-06.2 / RS-SAN-005).

Fixture adversarial de leak do caminho de telemetria com cobertura POR PADRÃO
da SSOT de redação (`helpers._sanitize.SECRET_REGEXES`) + guards estruturais
da convergência (AT-03: interseção silenciosa = leak cross-projeto).

Oráculo (inventário do passo 1.1, implementation-log-engine-v620.md):
  - Lista nominal de padrões EXCLUSIVOS do hook: VAZIA (0 itens).
  - União final = os 5 padrões de `_sanitize` (P1 tvly / P2 AKIA / P3 ghp /
    P4 sk-16+ / P5 api_key|password|secret kv).

Defesas executáveis (o teste passa ANTES do refactor 1.3 e tem que continuar
verde DEPOIS — convergência preservou a postura):
  (1) identidade SSOT: o hook consome LITERALMENTE a função de `_sanitize`;
  (2) hook sem redação própria (zero re.compile / zero definição de regex);
  (3) exatamente 1 definição de SECRET_REGEXES em engine/ (aceite REL-06.2);
  (4) lockstep fixture↔SSOT: cada regex da SSOT é coberta por >=1 caso
      adversarial — adicionar um padrão novo SEM caso novo fica VERMELHO;
  (5) leak pelo caminho de output do hook: por padrão, segredo sintético
      injetado no sumário cru sai [REDACTED];
  (6) leak black-box e2e: por padrão, segredo sintético em campo livre do
      SafeLog (`step`) nunca aparece no sumário final.

Segredos SINTÉTICOS construídos por concatenação: o ARQUIVO não contém
literal que case SECRET_REGEXES (hook de segurança ADR-070 PreToolUse limpo),
mas os valores em RUNTIME casam cada padrão. Nunca credencial real.

Este arquivo é NOVO (K-02: testes de leak existentes e T1-T5 intocados).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from uuid import UUID

import pytest

# engine/ em sys.path para imports absolutos (mesmo idioma de
# tests/agents/test_runtime_telemetry.py; redundante com conftest raiz).
_ENGINE = Path(__file__).resolve().parents[1] / "engine"
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

import helpers._runtime_telemetry_hook as hook_mod  # noqa: E402
import helpers._sanitize as sanitize_mod  # noqa: E402
from helpers._runtime_telemetry_hook import summarize_recent_run  # noqa: E402
from helpers.safelog import log_execution  # noqa: E402

_TEST_RUN_ID = UUID("00000000-0000-0000-0000-00000000e620")

# ─────────────────────────────────────────────────────────────────────
# Casos adversariais — 1 por padrão da SSOT (RS-SAN-005).
# Cada tupla: (id_do_padrao, texto_portador_do_segredo, substring_proibida).
# Concatenação intencional: o literal completo nunca existe neste arquivo.
# ─────────────────────────────────────────────────────────────────────
_CASES: list[tuple[str, str, str]] = [
    (
        "P1-tvly",
        "engine key " + "tv" + "ly-SUPERSETfake0001AA" + " fim",
        "tv" + "ly-SUPERSETfake0001AA",
    ),
    (
        "P2-akia",
        "upload " + "AK" + "IASUPERSETFAKE0002" + " fim",
        "AK" + "IASUPERSETFAKE0002",
    ),
    (
        "P3-ghp",
        "push " + "gh" + "p_SUPERSETfake0003" + " fim",
        "gh" + "p_SUPERSETfake0003",
    ),
    (
        "P4-sk",
        "call " + "sk" + "-SUPERSETfake0004XYZa" + " fim",
        "sk" + "-SUPERSETfake0004XYZa",
    ),
    (
        "P5-kv",
        "cfg " + "api_" + "key=SUPERSET.fake.0005" + " fim",
        "SUPERSET.fake.0005",
    ),
]

_CASE_IDS = [c[0] for c in _CASES]


def _make_entry(project_path: Path, *, step: str = "test", phase: str = "F01") -> None:
    """Entrada canônica via log_execution (SafeLogEntry válido por construção)."""
    log_execution(
        run_id=_TEST_RUN_ID,
        agent_name="04-executor",
        phase=phase,
        step=step,
        status="success",
        tokens_in=10,
        tokens_out=5,
        latency_ms=7,
        project_path=project_path,
    )


# ─────────────────────────────────────────────────────────────────────
# (1) Identidade SSOT — o hook consome a MESMA função-objeto de _sanitize
# ─────────────────────────────────────────────────────────────────────


def test_hook_consome_sanitize_como_ssot_identidade() -> None:
    """RS-SAN-005: a redação do hook É a de _sanitize (mesmo objeto, não cópia)."""
    assert hook_mod.sanitize_for_output is sanitize_mod.sanitize_for_output, (
        "hook deve importar sanitize_for_output de helpers._sanitize (SSOT) — "
        "cópia/reimplementação local é interseção em potencial (AT-03)"
    )


# ─────────────────────────────────────────────────────────────────────
# (2) Hook sem redação própria — guard estrutural do source
# ─────────────────────────────────────────────────────────────────────


def test_hook_nao_define_redacao_propria() -> None:
    """O source do hook não define regex de redação nem lista de padrões própria."""
    source = Path(hook_mod.__file__).read_text(encoding="utf-8")
    assert "re.compile" not in source, (
        "hook não pode compilar regex própria — redação vive só em _sanitize"
    )
    assert not re.search(r"^\s*SECRET_REGEXES\s*=", source, re.MULTILINE), (
        "hook não pode redefinir SECRET_REGEXES (SSOT em helpers/_sanitize.py)"
    )
    assert "from helpers._sanitize import sanitize_for_output" in source, (
        "hook deve consumir a sanitização importando de helpers._sanitize"
    )


# ─────────────────────────────────────────────────────────────────────
# (3) Aceite REL-06.2 executável — 1 única definição em engine/
# ─────────────────────────────────────────────────────────────────────


def test_secret_regexes_definida_exatamente_uma_vez_em_engine() -> None:
    """grep executável: SECRET_REGEXES tem exatamente 1 definição (em _sanitize)."""
    definition_re = re.compile(r"^\s*SECRET_REGEXES\s*=", re.MULTILINE)
    definidores: list[str] = []
    scanned = 0
    for py in _ENGINE.rglob("*.py"):
        if "__pycache__" in py.parts:
            continue
        scanned += 1
        if definition_re.search(py.read_text(encoding="utf-8", errors="ignore")):
            definidores.append(py.relative_to(_ENGINE).as_posix())
    assert scanned >= 20, f"sanidade anti-vácuo: só {scanned} arquivos varridos"
    assert definidores == ["helpers/_sanitize.py"], (
        f"esperada exatamente 1 definição de SECRET_REGEXES em "
        f"helpers/_sanitize.py; encontradas: {definidores}"
    )


# ─────────────────────────────────────────────────────────────────────
# (4) Lockstep fixture ↔ SSOT — cada padrão coberto por >=1 caso
# ─────────────────────────────────────────────────────────────────────


def test_cada_padrao_da_ssot_tem_caso_adversarial() -> None:
    """União só cresce (RS-SAN-005): padrão novo na SSOT sem caso novo = vermelho."""
    descobertos = []
    for regex in sanitize_mod.SECRET_REGEXES:
        cobertos = [cid for cid, texto, _f in _CASES if regex.search(texto)]
        descobertos.append((regex.pattern, cobertos))
        assert cobertos, (
            f"padrão da SSOT sem caso adversarial nesta fixture: {regex.pattern!r} "
            "— adicione 1 caso sintético por padrão (fixture POR padrão, MB-1)"
        )
    # Sanidade: a fixture cobre ao menos os 5 padrões do inventário do 1.1.
    assert len(descobertos) >= 5


# ─────────────────────────────────────────────────────────────────────
# (5) Leak pelo caminho de OUTPUT do hook — por padrão
# ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("cid", "texto", "proibido"), _CASES, ids=_CASE_IDS)
def test_output_path_redige_cada_padrao(
    cid: str,
    texto: str,
    proibido: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Se um segredo alcançar o sumário cru, a camada _sanitize DEVE redigir.

    Injeta o segredo sintético no ponto de composição (_format_summary) e
    verifica que o retorno de summarize_recent_run sai [REDACTED] — prova,
    padrão a padrão, que o hook aplica a SSOT sobre TODO o output (a perda de
    um padrão na convergência deixaria este teste vermelho — AT-03).
    """
    _make_entry(tmp_path)

    def _summary_com_segredo(agg, last_error, n_unique_agents, lat_avg_ms) -> str:
        return f"agent={n_unique_agents} | {texto}"

    monkeypatch.setattr(hook_mod, "_format_summary", _summary_com_segredo)
    out = summarize_recent_run(tmp_path)
    assert proibido not in out, f"LEAK {cid}: {out!r}"
    assert "[REDACTED]" in out, f"{cid}: esperada marca de redação em {out!r}"


# ─────────────────────────────────────────────────────────────────────
# (6) Leak black-box e2e — segredo em campo livre do SafeLog, por padrão
# ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("cid", "texto", "proibido"), _CASES, ids=_CASE_IDS)
def test_e2e_segredo_em_step_nunca_vaza_no_sumario(
    cid: str, texto: str, proibido: str, tmp_path: Path
) -> None:
    """Campo livre `step` carregando segredo sintético não aparece no sumário.

    Postura idêntica antes/depois da convergência: defesa em profundidade
    (whitelist extra=forbid + sanitize + truncate) — nenhuma das 3 camadas
    pode deixar o valor proibido alcançar o output final.
    """
    _make_entry(tmp_path, step=texto[:99])
    _make_entry(tmp_path, step="passo normal", phase="F02")
    out = summarize_recent_run(tmp_path)
    assert proibido not in out, f"LEAK {cid} via step: {out!r}"
    assert len(out) <= 200
