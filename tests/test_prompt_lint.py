"""Testes do lint transversal prompt↔código (MB-A / ADR-048, Pipeline A+ v6.0.0).

Liga o `prompt_lint` à suíte R-01 como rede de regressão *lint-first* (RS-SEG-021/
019/014, RS-007). Estratégia (mantém R-01 verde sem mascarar drift):

* Comportamento determinístico é provado sobre **fixtures sintéticas** em tmp_path
  (não dependem do estado evolutivo dos prompts reais).
* Sobre os **13 agentes reais**, asseguramos PRESENÇA dos drifts catalogados
  (detecção positiva) e que o conjunto de erros é SUBCONJUNTO do baseline
  documentado (`fixtures/prompt_lint_baseline.json`) — gate de "nenhum drift NOVO",
  espelhando o idioma `_validate_wikilinks --scope=new` (EXIT 0) vs `--all`.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from config import PHASE_LABELS  # SSOT de layout (ADR-075) — consumo direto da config
from helpers import prompt_lint as pl

BASELINE_PATH = Path(__file__).parent / "fixtures" / "prompt_lint_baseline.json"


# ─────────────────────────────────────────────────────────────────────────────
# Helpers de fixture sintética
# ─────────────────────────────────────────────────────────────────────────────
def _write_agent(
    tmp_path: Path,
    nn: str,
    *,
    fm_version: str = "1.0.0",
    comment: str = "",
    body: str = "",
) -> Path:
    """Cria um prompt de agente sintético `NN-fake/NN-fake-Agent.md`."""
    d = tmp_path / "agents" / f"{nn}-fake"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{nn}-fake-Agent.md"
    p.write_text(
        f"---\nname: {nn}-Fake-Agent\nversion: \"{fm_version}\"\n---\n"
        f"<!--\n{comment}\n-->\n\n{body}\n",
        encoding="utf-8",
    )
    return p


# ─────────────────────────────────────────────────────────────────────────────
# 1.1 — coletor extrai os 7 tipos de token de todos os 13 agentes
# ─────────────────────────────────────────────────────────────────────────────
def test_prompt_lint_collects_tokens():
    # v5.6.0 (REL-03.2/ADR-067): nº de agentes deriva da SSOT PHASE_LABELS +
    # invariante estrutural (1 prompt top-level por fase, numeração casada) —
    # nunca contagem hardcoded (o redesign 13->7 do REL-04 não pode quebrar isto).
    files = pl.discover_agent_files()
    assert len(files) == len(PHASE_LABELS), (
        f"esperado 1 prompt top-level por fase da SSOT ({len(PHASE_LABELS)}), "
        f"achei {len(files)}"
    )
    assert sorted(p.name.split("-", 1)[0] for p in files) == sorted(
        k.split("-", 1)[0] for k in PHASE_LABELS
    ), "numeração dos prompts não casa com as fases da SSOT (fase sem prompt ou duplicada)"

    report = pl.run_prompt_lint(files)
    seen = {t.kind for t in report.tokens}
    assert seen == set(pl.TOKEN_KINDS), (
        f"coletor não cobriu os 7 kinds; faltou {set(pl.TOKEN_KINDS) - seen}"
    )
    # cada kind tem pelo menos uma ocorrência real
    for kind in pl.TOKEN_KINDS:
        assert report.tokens_by_kind(kind), f"nenhum token coletado para kind {kind!r}"


def test_extra_agent_dir_does_not_break_discovery(tmp_path):
    """Aceite REL-03.2 (ADR-067): um 14º diretório de agente FICTÍCIO na árvore
    não quebra o discovery nem testes não-relacionados — a suíte deriva da SSOT
    PHASE_LABELS e ignora diretórios fora dela (o redesign 13->7 do REL-04 só
    precisará mudar a SSOT, não os testes)."""
    for agent_id in PHASE_LABELS:
        _write_agent(tmp_path, agent_id.split("-", 1)[0])
    extra = tmp_path / "agents" / "99-fake"
    extra.mkdir(parents=True, exist_ok=True)
    (extra / "99-fake-Agent.md").write_text(
        '---\nname: 99-Fake-Agent\nversion: "1.0.0"\n---\n', encoding="utf-8"
    )
    files = pl.discover_agent_files(base=tmp_path / "agents")
    assert len(files) == len(PHASE_LABELS), (
        "diretório extra fora da SSOT vazou para o discovery"
    )
    assert not any("99-fake" in str(p) for p in files)


# ─────────────────────────────────────────────────────────────────────────────
# 1.2 — lint pega os drifts catalogados (05/08/09/00) + token não-resolvível
# ─────────────────────────────────────────────────────────────────────────────
def test_prompt_lint_catches_known_drifts(tmp_path):
    # (a) sintético: alias de artefato + enum + path inexistente + ADR órfão
    p = _write_agent(
        tmp_path, "08",
        body=(
            "Consome staff-review-report.md no handoff.\n"
            "tipo_projeto: valores canônicos `CLI | API | Ferramenta Interna | Outro`\n"
            "Ver engine/helpers/inexistente_xyz.py para detalhes.\n"
            "Decisão registrada em [[ADR-999]].\n"
        ),
    )
    findings = pl.lint_agent(p, root=tmp_path, adrs=tmp_path)
    kinds = {(f.kind, f.value) for f in findings}
    assert ("artifact_name", "staff-review-report") in kinds
    assert any(f.kind == "tipo_projeto" and f.value in {"Ferramenta Interna", "Outro"} for f in findings)
    assert any(f.kind == "path" and "inexistente_xyz" in f.value for f in findings)
    assert any(f.kind == "wikilink" and f.value == "ADR-999" for f in findings)
    # diff explícito (critério: "token não-resolvível falha com diff")
    report = pl.LintReport(findings=findings)
    diff = report.format_diff()
    assert "esperado" in diff and "encontrado" in diff

    # (b) real: o alias staff-review-report aparece em 09/12 e é detectado
    real = pl.run_prompt_lint()
    alias_hits = {f.agent_id for f in real.by_kind("artifact_name") if f.value == "staff-review-report"}
    assert {"09-docs", "12-retrospective"} & alias_hits, "alias staff-review-report não detectado nos agentes reais"
    # real: enum tipo_projeto de 00-brief foi UNIFICADO com ContextSchema em MB-J/9.1
    # (ADR-055) — o drift catalogado foi queimado. A capacidade de detecção segue
    # provada pela fixture sintética (a) acima; aqui travamos o burn-down.
    enum_hits = {f.agent_id for f in real.by_kind("tipo_projeto")}
    assert "00-brief" not in enum_hits, (
        "00-brief ainda apresenta drift de tipo_projeto após ADR-055 (MB-J/9.1)"
    )


# ─────────────────────────────────────────────────────────────────────────────
# 1.3 — divergência de position/version falha o lint
# ─────────────────────────────────────────────────────────────────────────────
def test_prompt_lint_position_version(tmp_path):
    # version no frontmatter diverge da version no comentário HTML (F9/T2)
    p = _write_agent(
        tmp_path, "07",
        fm_version="1.0.0",
        comment='version: "9.9.9"\nposition_in_pipeline: 3',  # 3 != 7
    )
    findings = pl.check_position_version(p)
    vers = [f for f in findings if f.kind == "version"]
    pos = [f for f in findings if f.kind == "phase_label"]
    assert vers and vers[0].severity == "error" and vers[0].expected == "1.0.0"
    assert pos and pos[0].expected == "7"

    # consistência interna: version igual em ambos não gera finding
    clean = _write_agent(tmp_path, "06", fm_version="2.0.0", comment='version: "2.0.0"')
    assert not [f for f in pl.check_position_version(clean) if f.kind == "version"]

    # real: 04-executor tem version-SSOT divergente (frontmatter 1.1.1 vs comentário 1.1.0)
    real = pl.run_prompt_lint()
    assert any(f.agent_id == "04-executor" and f.kind == "version" for f in real.errors)


# ─────────────────────────────────────────────────────────────────────────────
# 1.4 — next_agent fora dos prefixos canônicos falha o lint (RS-SEG-019)
# ─────────────────────────────────────────────────────────────────────────────
def test_prompt_lint_next_agent(tmp_path):
    # canônico exato → sem finding
    assert pl._resolve_next_agent(pl.LintToken("x", pl.KIND_NEXT_AGENT, "05-test", 1)) is None
    # formato divergente mas resolvível → warn + diff para a forma canônica
    warn = pl._resolve_next_agent(pl.LintToken("x", pl.KIND_NEXT_AGENT, "05-Test-Agent", 1))
    assert warn is not None and warn.severity == "warn" and warn.expected == "05-test"
    # totalmente não-resolvível → error
    err = pl._resolve_next_agent(pl.LintToken("x", pl.KIND_NEXT_AGENT, "99-bogus", 1))
    assert err is not None and err.severity == "error"

    # canonicalização robusta a sufixo "-agent" e " (#NN)"
    assert pl.canonical_agent_id("10-Sentinel-Agent (#10)") == "10-sentinel"
    assert pl.canonical_agent_id("01-brainstorm-agent") == "01-brainstorm"
    assert pl.canonical_agent_id("naotem") is None

    # real: 05-test referencia '06-security-auditor' (legado, não-resolvível)
    real = pl.run_prompt_lint()
    assert any(f.agent_id == "05-test" and f.kind == "next_agent" for f in real.errors)


# ─────────────────────────────────────────────────────────────────────────────
# 1.5 — referência a segredo nos prompts falha o lint (RS-007)
# ─────────────────────────────────────────────────────────────────────────────
def test_prompt_lint_secrets_allowlist(tmp_path):
    p = _write_agent(
        tmp_path, "06",
        body=(
            "Para obter a chave, leia .env diretamente no boot.\n"          # leitura → flag
            "NUNCA leia .env nem credentials.json (SEC-002).\n"            # negação → ok
            "Use .env.example como template de configuração.\n"            # template → ok
            "Arquivos sensíveis: `.env`, `*.pem`, `credentials.json`.\n"   # citação pura → ok
        ),
    )
    findings = pl.check_secrets(p)
    assert len(findings) == 1, [f.as_diff() for f in findings]
    assert findings[0].severity == "error" and ".env" in findings[0].value

    # agentes reais: nenhum LÊ segredo (apenas documentam o guardrail)
    real = pl.run_prompt_lint()
    secret_reads = [f for f in real.findings if f.message.startswith("referência a segredo")]
    assert secret_reads == [], [f.as_diff() for f in secret_reads]


# ─────────────────────────────────────────────────────────────────────────────
# 1.6 — confinamento de path + slug na fronteira (RS-SEG-014)
# ─────────────────────────────────────────────────────────────────────────────
def test_prompt_lint_path_confinement(tmp_path):
    # slug_validator (SSOT ADR-008) rejeita traversal/inválidos na fronteira
    from schemas._base import slug_validator
    for bad in ("..", "../etc", "a/b", "UPPER", "x"):
        with pytest.raises(ValueError):
            slug_validator(bad)
    assert slug_validator("excelencia-agentes-v600") == "excelencia-agentes-v600"

    # path que escapa da raiz do workspace → error de confinamento
    esc = pl._resolve_path(
        pl.LintToken("x", pl.KIND_PATH, "engine/../../../../etc/passwd.py", 1),
        root=tmp_path,
    )
    assert esc is not None and esc.severity == "error"

    # path repo-relativo inexistente → warn (não escapa, mas não resolve)
    (tmp_path / "engine").mkdir()
    miss = pl._resolve_path(pl.LintToken("x", pl.KIND_PATH, "engine/nao_existe.py", 1), root=tmp_path)
    assert miss is not None and miss.severity == "warn"

    # path existente → sem finding
    (tmp_path / "engine" / "ok.py").write_text("# ok", encoding="utf-8")
    assert pl._resolve_path(pl.LintToken("x", pl.KIND_PATH, "engine/ok.py", 1), root=tmp_path) is None


# ─────────────────────────────────────────────────────────────────────────────
# R-01 GATE — nenhum drift NOVO além do baseline documentado (ADR-048)
# ─────────────────────────────────────────────────────────────────────────────
def test_prompt_lint_no_new_drift_beyond_baseline():
    baseline = {tuple(t) for t in json.loads(BASELINE_PATH.read_text(encoding="utf-8"))["errors"]}
    report = pl.run_prompt_lint()
    current = {(f.agent_id, f.kind, f.value) for f in report.errors}
    new_drift = current - baseline
    assert not new_drift, (
        "drift NOVO de prompt↔código detectado (corrija ou atualize o baseline "
        f"se intencional):\n{chr(10).join(sorted(map(str, new_drift)))}"
    )


def test_prompt_lint_cli_smoke(capsys):
    rc = pl.main([])
    out = capsys.readouterr().out
    assert "prompt_lint:" in out
    assert rc in (0, 1)
