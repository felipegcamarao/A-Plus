"""
TestReportSchema — output canônico do `#05-Test-Agent`.

ADR-004 (Pydantic v2). Cobertura: GAP-NEW-002 (drift), GAP-NEW-018
(rastreio de pass rate por agente — Block 4 evals).
"""
from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, TimestampedModel, slug_validator

TestStatus = Literal["pass", "fail", "xfail", "skip", "error"]


class CAValidationEntry(StrictModel):
    """Validação de um critério de aceite (CA-NN) por testes."""

    ca_id: str = Field(pattern=r"^CA-\d{2,3}$")
    status: TestStatus
    test_paths: list[str] = Field(default_factory=list)


class TestReportSchema(TimestampedModel):
    """Output do `#05-Test-Agent`."""

    __test__ = False  # evita coleta pelo pytest (nome começa com "Test")

    slug: str
    cobertura: float = Field(ge=0.0, le=100.0)
    testes_passing: int = Field(ge=0)
    testes_failing: int = Field(ge=0, default=0)
    testes_xfail: int = Field(ge=0, default=0)
    testes_skip: int = Field(ge=0, default=0)
    # v6.2.0 (MB-5/REL-06, CA-15): extensão ADITIVA — o piso da suíte inclui
    # "4 deselected" (marcador `-m "not perf"`) e o verify registrava o número
    # só no corpo do relatório; agora é rastreável pelo schema. Default 0
    # preserva TODOS os artefatos test-report existentes (zero breaking;
    # `extra="forbid"` do TimestampedModel segue intacto — K-01).
    deselected: int = Field(ge=0, default=0)
    fixtures_count: int = Field(ge=0)
    ca_validados: list[CAValidationEntry] = Field(default_factory=list)
    pytest_command: str = Field(default="")
    pytest_exit_code: int = Field(default=0)

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)
