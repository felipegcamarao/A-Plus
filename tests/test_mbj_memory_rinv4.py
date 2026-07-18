"""MB-J / passo 9.6 — HARD-STOP de memória 5/5 (RS-SEG-011) + R-INV#4 generalizada (ADR-047).

(A) `memory_reader.memory_hardstop`: quando a amostra inteira (5/5) da memória cai por
    INTEGRIDADE (quarentena + hash-mismatch) e NADA surfaça, a memória está envenenada
    → HARD-STOP. Bootstrap vazio / baixa-relevância / surfaçou-algo → NÃO para.
(B) `auto_handoff`: R-INV#4 (colar o prompt copilável no chat) deixa de ser regra só do
    01e e vira garantia do ENGINE — TODO handoff #00..#11 produz `EmitResult.copilable_section`
    com `## PROMPT COPILÁVEL PARA #NN` + o prompt verbatim. #12 é terminal (sem seção).
(C) o #12-Retrospective documenta o HARD-STOP + a API real do writer (write_entry/--tipo).
"""
from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

import auto_handoff as ah
import memory_reader as mr
from helpers import prompt_lint as pl


# ─────────────────────────────────────────────────────────────────────────────
# (A) HARD-STOP de memória — RS-SEG-011
# ─────────────────────────────────────────────────────────────────────────────
def _mem_block(entry_id: str, body: str, *, tamper: bool) -> str:
    real = hashlib.sha256(body.encode("utf-8")).hexdigest()
    h = ("0" * 64) if tamper else real
    return f"---\nid: {entry_id}\ntipo: pattern\nrelevance_score: 0.9\nhash_content: {h}\n---\n{body}\n"


def test_mbj_memory_hardstop():
    # decisão pura — 5/5 integridade falha, 0 surfaçado → HARD-STOP
    assert mr.memory_hardstop({"count": 0, "skipped_hash_mismatch": 5, "skipped_quarantine": 0}) is True
    assert mr.memory_hardstop({"count": 0, "skipped_hash_mismatch": 2, "skipped_quarantine": 3}) is True
    # controles negativos: surfaçou algo / bootstrap vazio / só baixa-relevância
    assert mr.memory_hardstop({"count": 1, "skipped_hash_mismatch": 5}) is False
    assert mr.memory_hardstop({"count": 0, "skipped_hash_mismatch": 0, "skipped_quarantine": 0}) is False
    assert mr.memory_hardstop({"count": 0, "skipped_low_relevance": 5}) is False

    # integração com o read_for_surfacing REAL (5/5 adulteradas → HARD-STOP True)
    with tempfile.TemporaryDirectory() as d:
        bad = Path(d) / "patterns.md"
        bad.write_text("".join(_mem_block(f"e{i}", f"corpo {i}", tamper=True) for i in range(5)), encoding="utf-8")
        res_bad = mr.read_for_surfacing([bad])
        assert res_bad["count"] == 0 and res_bad["skipped_hash_mismatch"] == 5
        assert mr.memory_hardstop(res_bad) is True, "5/5 adulteradas deveria disparar HARD-STOP"

        # controle NÃO-VÁCUO: 1 entrada íntegra surfaça → SEM HARD-STOP
        good = Path(d) / "ok.md"
        good.write_text(_mem_block("ok0", "corpo integro", tamper=False), encoding="utf-8")
        res_good = mr.read_for_surfacing([good])
        assert res_good["count"] == 1
        assert mr.memory_hardstop(res_good) is False


def test_mbj_memory_hardstop_documented_in_agent():
    """O #12 documenta o HARD-STOP + a API real do writer (write_entry/--tipo), não replace_string_in_file p/ memory."""
    txt = (pl.agents_dir() / "12-retrospective" / "12-Retrospective-Agent.md").read_text(encoding="utf-8")
    assert "memory_hardstop" in txt and "HARD-STOP" in txt, "#12 não documenta o HARD-STOP de memória"
    assert "write_entry" in txt and "--tipo" in txt, "#12 não cita a API real do writer (write_entry/--tipo)"


# ─────────────────────────────────────────────────────────────────────────────
# (B) R-INV#4 generalizada a TODOS os handoffs #00..#11 (engine) — ADR-047
# ─────────────────────────────────────────────────────────────────────────────
_CANON = ah._CANONICAL_AGENT_PREFIXES  # ("00-brief", ..., "12-retrospective")


def test_rinv4_all_handoffs():
    import inspect
    from uuid import uuid4
    from datetime import datetime, timezone
    from schemas.handoff_schema import HandoffSchema, DecisionEntry

    nonterminal = [a for a in _CANON if a != "12-retrospective"]
    assert len(nonterminal) == 12

    now = datetime(2026, 6, 16, tzinfo=timezone.utc)
    for i, prev in enumerate(nonterminal):
        nxt = nonterminal[i + 1] if i + 1 < len(nonterminal) else "12-retrospective"
        handoff = HandoffSchema(
            run_id=uuid4(), handoff_id=uuid4(), created_at=now,
            previous_agent=prev, next_agent=nxt,
            artifact_paths=[Path("x.md")],
            context_summary="resumo " * 10,
            decision_log=[DecisionEntry(timestamp=now, agent_name=prev, decision="d", reasoning="r")],
            expected_artifacts=[(Path("y.md"), "ContextSchema")],
        )
        section = ah.render_copilable_section(handoff, Path("/tmp/h.json"))
        nn = nxt.split("-", 1)[0]
        # R-INV#4: título canônico por agente + prompt VERBATIM em bloco cercado
        assert section.startswith(f"## PROMPT COPILÁVEL PARA #{nn}"), f"título R-INV#4 errado p/ {prev}->{nxt}"
        assert "```text" in section and "PROMPT PARA A PRÓXIMA ETAPA" in section
        # R-04: o texto do prompt é o do template SSOT (sem 2ª cópia)
        assert ah.render_copilable_template(handoff, Path("/tmp/h.json")) in section

    # título terminal #12 não é usado (sem próximo agente) — mas a função é total
    assert ah.copilable_section_title("12-retrospective") == "## PROMPT COPILÁVEL PARA #12"


def test_rinv4_emit_populates_copilable_section(tmp_path):
    """`emit()` em modo copilável popula `EmitResult.copilable_section` (R-INV#4 ativa no engine)."""
    from uuid import uuid4
    from datetime import datetime, timezone
    from schemas.handoff_schema import HandoffSchema, DecisionEntry

    now = datetime(2026, 6, 16, tzinfo=timezone.utc)
    (tmp_path / ".workspace-marker.json").write_text("{}", encoding="utf-8")
    handoff = HandoffSchema(
        run_id=uuid4(), handoff_id=uuid4(), created_at=now,
        previous_agent="03-plan", next_agent="04-executor",
        artifact_paths=[tmp_path / "00-INDEX.md"],
        context_summary="resumo do plano " * 8,
        decision_log=[DecisionEntry(timestamp=now, agent_name="03-plan", decision="d", reasoning="r")],
        expected_artifacts=[(tmp_path / "implementation-log.md", "ImplementationLogSchema")],
    )
    res = ah.emit(
        handoff, gates_passed=set(), gates_required=set(),
        project_path=tmp_path, carry_overs=[], mode_override="copilable",
    )
    assert res.mode == "copilable"
    assert res.copilable_section is not None
    assert res.copilable_section.startswith("## PROMPT COPILÁVEL PARA #04")
    assert res.prompt is not None and res.prompt in res.copilable_section  # R-04
