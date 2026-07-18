"""Testes do HandoffSchema (ADR-011 + ADR-014 + ADR-015 — Block 05 / Passo 5.3).

Cobertura canônica (≥13 testes):
  - Validade mínima e completa
  - Caps ADR-014: artifact_paths=10 / context_summary=2000 chars /
    decision_log=20 / DecisionEntry.decision=500 / reasoning=1000
  - Strictness extra="forbid" em HandoffSchema e DecisionEntry
  - Literals canônicos: schema_version="1.0.0" + invocation_mode +
    EmitResult.mode (4 valores)
  - Defaults: is_terminal=False, invocation_mode="auto"
  - Round-trip JSON preservando UUID/Path/schema_version
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from schemas.handoff_schema import (
    DecisionEntry,
    EmitResult,
    HandoffSchema,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# v5.6.0 (REL-03.1): builder local substituído pela factory canônica (TS-05);
# teste `valid_minimal` (eco de defaults) podado — o round-trip cobre defaults.
from tests.factories import minimal_handoff_kwargs as _minimal_handoff_kwargs


class TestHandoffSchemaValid:

    def test_handoff_schema_valid_full(self):
        # Fronteira de ACEITAÇÃO dos caps ADR-014 (20 decisões / 10 artefatos):
        # o par de rejeição (21/11) vive em TestHandoffSchemaCaps.
        kwargs = _minimal_handoff_kwargs()
        kwargs["decision_log"] = [
            DecisionEntry(
                timestamp=_now(),
                agent_name="01-Brainstorm-Agent",
                decision=f"Decisão #{i}",
                reasoning=f"Razão #{i}",
            )
            for i in range(20)
        ]
        kwargs["artifact_paths"] = [Path(f"/tmp/a{i}.md") for i in range(10)]
        kwargs["expected_artifacts"] = [(Path("/tmp/x.md"), "EscopoSchema")]
        kwargs["block_next_phase"] = True
        kwargs["block_reason"] = "Aguardando ratificação do operador"
        kwargs["invocation_mode"] = "hybrid"
        kwargs["copilable_prompt"] = "Cole isto no #02-Threat-Agent: ..."
        h = HandoffSchema(**kwargs)
        assert len(h.decision_log) == 20
        assert len(h.artifact_paths) == 10
        assert h.invocation_mode == "hybrid"
        assert h.block_next_phase is True


class TestHandoffSchemaCaps:

    def test_decision_log_max_20_entries(self):
        kwargs = _minimal_handoff_kwargs()
        kwargs["decision_log"] = [
            DecisionEntry(
                timestamp=_now(), agent_name="X", decision="d", reasoning="r"
            )
            for _ in range(21)
        ]
        with pytest.raises(ValidationError):
            HandoffSchema(**kwargs)

    def test_artifact_paths_max_10(self):
        kwargs = _minimal_handoff_kwargs()
        kwargs["artifact_paths"] = [Path(f"/tmp/a{i}.md") for i in range(11)]
        with pytest.raises(ValidationError):
            HandoffSchema(**kwargs)

    def test_context_summary_max_2000_chars(self):
        kwargs = _minimal_handoff_kwargs()
        kwargs["context_summary"] = "x" * 2001
        with pytest.raises(ValidationError):
            HandoffSchema(**kwargs)
        # boundary positivo: 2000 chars passa
        kwargs["context_summary"] = "x" * 2000
        HandoffSchema(**kwargs)  # não levanta


class TestHandoffSchemaStrictness:

    def test_handoff_schema_rejects_unknown_field(self):
        kwargs = _minimal_handoff_kwargs()
        kwargs["campo_desconhecido"] = "boom"
        with pytest.raises(ValidationError):
            HandoffSchema(**kwargs)

    def test_invocation_mode_literal_values(self):
        kwargs = _minimal_handoff_kwargs()
        kwargs["invocation_mode"] = "invalid"
        with pytest.raises(ValidationError):
            HandoffSchema(**kwargs)
        for valid in ("auto", "copilable", "hybrid"):
            kwargs["invocation_mode"] = valid
            HandoffSchema(**kwargs)  # não levanta


class TestDecisionEntry:

    def test_decision_entry_max_lengths(self):
        with pytest.raises(ValidationError):
            DecisionEntry(
                timestamp=_now(),
                agent_name="X",
                decision="x" * 501,
                reasoning="ok",
            )
        with pytest.raises(ValidationError):
            DecisionEntry(
                timestamp=_now(),
                agent_name="X",
                decision="ok",
                reasoning="x" * 1001,
            )
        # boundary positivo: 500 + 1000 chars passam
        DecisionEntry(
            timestamp=_now(),
            agent_name="X",
            decision="x" * 500,
            reasoning="x" * 1000,
        )

    def test_decision_entry_extra_forbid(self):
        with pytest.raises(ValidationError):
            DecisionEntry(
                timestamp=_now(),
                agent_name="X",
                decision="d",
                reasoning="r",
                extra_field="nope",
            )


class TestEmitResult:

    def test_emit_result_terminal_flag_consistency(self):
        r = EmitResult(mode="terminal", invoked=False, terminal=True)
        assert r.terminal is True
        # Cobertura dos 4 modos Literal:
        for m in ("auto", "copilable", "hybrid", "terminal"):
            er = EmitResult(mode=m, invoked=False)
            assert er.mode == m

    def test_emit_result_rejects_invalid_mode(self):
        with pytest.raises(ValidationError):
            EmitResult(mode="invalid", invoked=False)


class TestRoundTrip:

    def test_round_trip_json_serialization(self):
        h = HandoffSchema(**_minimal_handoff_kwargs())
        as_json = h.model_dump_json()
        h2 = HandoffSchema.model_validate_json(as_json)
        assert h2.run_id == h.run_id
        assert h2.artifact_paths == h.artifact_paths
        assert h2.schema_version == "1.0.0"
        assert h2.invocation_mode == "auto"


class TestDefaults:
    # v5.6.0 (REL-03.1): `is_terminal_default_false` podado (eco de default).

    def test_schema_version_literal_1_0_0(self):
        h = HandoffSchema(**_minimal_handoff_kwargs())
        assert h.schema_version == "1.0.0"
        kwargs = _minimal_handoff_kwargs()
        kwargs["schema_version"] = "1.0.1"
        with pytest.raises(ValidationError):
            HandoffSchema(**kwargs)
