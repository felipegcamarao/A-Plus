"""Recovery estendido (REL-05.2 / MB-2 — estende o harness REL-03.5, CA-08).

`tests/agents/test_recovery.py` (v5.6.0) prova que falha no meio do ciclo nunca
avança silenciosamente. Este arquivo estende a garantia para RETOMADA: um ciclo
interrompido no meio da execução é retomável numa SESSÃO NOVA (zero contexto
anterior) lendo APENAS a tríade de memória de sessão:

    progress-[slug].md  +  features-[slug].json  +  git log

— sem `implementation-log` (que é narrativa auditável, não fonte de progresso)
e sem `pipeline-state.json` da sessão anterior. Cenários:

  (a) interrupção pós-bloco parcial → a retomada reconstrói fase corrente,
      CAs pendentes e o próximo passo único;
  (b) progress truncado/inválido → o recovery ACUSA o formato (fail-closed) e
      cai no fallback git — nunca retoma errado a partir de lixo.

Projeto sintético em tmp_path com repo git temporário (RS-TE-007).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from helpers import _progress_file as pf
from helpers import feature_state as fs

_SLUG = "recovery-sintetico"

pytestmark = pytest.mark.skipif(
    shutil.which("git") is None, reason="git indisponível no PATH"
)


# ─────────────────────────────────────────────────────────────────────────────
# Fixture: projeto sintético interrompido no meio (git + features + progress)
# ─────────────────────────────────────────────────────────────────────────────
def _git(proj: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "trilho", "GIT_AUTHOR_EMAIL": "trilho@teste",
        "GIT_COMMITTER_NAME": "trilho", "GIT_COMMITTER_EMAIL": "trilho@teste",
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
    }
    out = subprocess.run(
        ["git", "-C", str(proj), *args],
        capture_output=True, text=True, check=True, env=env,
    )
    return out.stdout


@pytest.fixture
def projeto_interrompido(tmp_path: Path) -> dict:
    """Ciclo MEDIUM interrompido no meio da fase 4: MB-1 commitado e verificado
    (CA-01/CA-02 passes=true), MB-2 em andamento (CA-03 pendente), progress
    escrito pelo trilho a cada avaliação de gate — e NENHUM implementation-log
    (a retomada não pode depender dele)."""
    proj = tmp_path / _SLUG
    proj.mkdir()
    _git(proj, "init", "-q")

    # pipeline-state.json existe (realismo) mas a retomada pela tríade NÃO o lê.
    (proj / "pipeline-state.json").write_text(
        json.dumps({"slug": _SLUG, "fase_atual": 4, "status": "running"}),
        encoding="utf-8",
    )

    feats = proj / f"features-{_SLUG}.json"
    feats.write_text(json.dumps({
        "slug": _SLUG,
        "schema_version": "6.1.0",
        "features": [
            {"id": "CA-01", "descricao": "Estado por projeto com guard",
             "criterio_verificavel": "testes do guard toggle-only verdes",
             "passes": False, "verificado_por": None, "commit_ref": None},
            {"id": "CA-02", "descricao": "Escrita atomica do estado",
             "criterio_verificavel": "teste de interrupcao atomica verde",
             "passes": False, "verificado_por": None, "commit_ref": None},
            {"id": "CA-03", "descricao": "Progress file do orquestrador",
             "criterio_verificavel": "teste de integracao do trilho verde",
             "passes": False, "verificado_por": None, "commit_ref": None},
        ],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _git(proj, "add", "-A")
    _git(proj, "commit", "-q", "-m",
         "chore(cycle): fases 1-3 aprovadas + features.json (3 CAs)")

    progress = proj / f"progress-{_SLUG}.md"
    pf.update_progress(  # trilho: gate da fase 3 passou, execução autorizada
        progress, _SLUG, "4 (execute) — status running",
        feito=["fases 1-3 (spec/threat/plan): gate passed"],
        falta=["MB-1 e MB-2 do plano de execucao", "fases 5-7"],
        bloqueios=[],
        proximo_passo_unico="spawnar o subagent executor para o MB-1",
        label="gate da fase plan: passed",
    )

    # MB-1 concluído: commit descritivo do bloco + toggles verificados.
    fs.toggle_passes(feats, "CA-01", True, verificado_por="execute",
                     commit_ref="mb1")
    fs.toggle_passes(feats, "CA-02", True, verificado_por="execute",
                     commit_ref="mb1")
    _git(proj, "add", "-A")
    _git(proj, "commit", "-q", "-m",
         "feat(sintetico): MB-1 estado por projeto (REL-05.1)")
    pf.update_progress(  # trilho re-avaliou o gate após o MB-1 (enriquecido)
        progress, _SLUG, "4 (execute) — status running",
        feito=["MB-1 commitado (CA-01/CA-02 verificados)"],
        falta=["MB-2 (progress + recovery)", "fases 5-7"],
        bloqueios=[],
        proximo_passo_unico="retomar o MB-2 no passo 2.1 do plano de execucao",
        label="gate da fase execute: re-avaliado pos-MB-1",
    )
    # >>> INTERRUPÇÃO AQUI (sessão morre no meio do MB-2) <<<
    return {"proj": proj, "features": feats, "progress": progress}


# ─────────────────────────────────────────────────────────────────────────────
# Retomada por sessão nova: lê SÓ a tríade (nenhum outro arquivo do projeto)
# ─────────────────────────────────────────────────────────────────────────────
def _retomar_pela_triade(proj: Path, slug: str) -> dict:
    """O que uma sessão NOVA executa para retomar: progress (fase corrente +
    próximo passo único) + features (CAs pendentes) + git log (blocos já
    commitados). Fail-closed: progress inválido levanta ProgressFormatError —
    o chamador cai no fallback git em vez de retomar errado."""
    doc = pf.load_progress(proj / f"progress-{slug}.md")
    estado = fs.load(proj / f"features-{slug}.json")
    commits = _git(proj, "log", "--format=%s").splitlines()
    return {
        "fase_corrente": doc.latest.fase,
        "proximo_passo_unico": doc.latest.proximo_passo_unico,
        "bloqueios": doc.latest.bloqueios,
        "cas_pendentes": estado.pending_ids(),
        "commits": commits,
    }


def test_recovery_so_com_triade(projeto_interrompido):
    """CA-08 (cenário a): sessão nova reconstrói fase corrente, CAs pendentes e
    próximo passo único lendo APENAS progress + features + git log."""
    proj = projeto_interrompido["proj"]

    # A prova de independência: NÃO existe implementation-log no projeto —
    # qualquer caminho de retomada que dependesse dele falharia aqui.
    assert not list(proj.rglob("implementation-log*"))

    retomada = _retomar_pela_triade(proj, _SLUG)

    assert retomada["fase_corrente"] == "4 (execute) — status running"
    assert retomada["cas_pendentes"] == ["CA-03"]
    assert retomada["proximo_passo_unico"] == (
        "retomar o MB-2 no passo 2.1 do plano de execucao"
    )
    assert retomada["bloqueios"] == [pf.EMPTY_ITEM]  # nada bloqueando
    # git log: o bloco já commitado é identificável (convenção MB-N — seção 13
    # do CONTRIBUTING) e o histórico do trilho está íntegro no progress.
    assert retomada["commits"][0].startswith("feat(sintetico): MB-1")
    doc = pf.load_progress(projeto_interrompido["progress"])
    assert len(doc.updates) == 2  # histórico append-only preservado


def test_recovery_progress_invalido_fail_closed(projeto_interrompido):
    """CA-08 (cenário b): progress truncado (interrupção não-atômica simulada
    por fora do helper) → o recovery ACUSA o formato e cai no fallback git —
    nunca produz um 'próximo passo' a partir de arquivo corrompido."""
    proj = projeto_interrompido["proj"]
    progress = projeto_interrompido["progress"]

    texto = progress.read_text(encoding="utf-8")
    progress.write_text(texto[: texto.rindex("### Falta") + 12],
                        encoding="utf-8")  # truncado no meio do último bloco

    with pytest.raises(pf.ProgressFormatError):
        _retomar_pela_triade(proj, _SLUG)

    # Fallback git (degradação explícita, nunca retomada errada): os commits e
    # o estado de features continuam reconstruíveis sem o progress.
    commits = _git(proj, "log", "--format=%s").splitlines()
    assert commits[0].startswith("feat(sintetico): MB-1")
    assert fs.load(projeto_interrompido["features"]).pending_ids() == ["CA-03"]
