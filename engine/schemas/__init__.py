"""
Schemas Pydantic v2 canônicos do workspace claude-pipeline-workspace.

Origem: criados em 2026-04-26 (Block 2 da evolução Pipeline A+ v3.1.0,
ADR-004). Cada artefato `.md` trocado entre agentes da Pipeline tem
schema executável aqui.
"""

__version__ = "4.0.0"

from ._base import (
    SLUG_REGEX,
    StrictModel,
    TimestampedModel,
    absolute_path_validator,
    path_exists_validator,
    slug_validator,
)
from ._md_loader import (
    load_md_with_frontmatter,
    save_md_with_frontmatter,
    validate_md_against_schema,
)
from .context_schema import (
    ContextSchema,
    PipelinePosition,
    RSEntry,
    StackEntry,
)
from .brainstorm_state_schema import (
    AlternativaEntry,
    BrainstormStateSchema,
    CapturaInicial,
    DeepDiveQA,
    FaseBrainstorm,
    LenteCriativa,
    PesquisaWeb,
    RefinamentoEntry,
)
from .escopo_schema import EscopoSchema, FuncionalidadeEntry
from .feature_state_schema import FeatureEntry, FeatureStateSchema
from .implementation_log_schema import ImplementationLogSchema, StepLogEntry
from .memory_entry_schema import MemoryEntrySchema
from .plano_index_schema import (
    ADREntry,
    MilestoneBlockRef,
    PlanoIndexSchema,
    RSMappingEntry,
)
from .retrospective_schema import RetrospectiveSchema
from .review_report_schema import ReviewReportSchema
from .safelog_schema import (
    AGENT_NAMES,
    ERROR_CODES,
    PHASE_REGEX,
    SafeLogEntry,
)
from .security_report_schema import SecurityReportSchema, VulnerabilityEntry
from .sentinel_report_schema import GapEntry, SentinelReportSchema
from .staff_review_schema import RecommendationEntry, StaffReviewSchema
from .sub_plano_schema import PassoEntry, SubPlanoSchema
from .test_report_schema import CAValidationEntry, TestReportSchema
from .threat_model_schema import RSDetailEntry, ThreatEntry, ThreatModelSchema
from .handoff_schema import (
    DecisionEntry,
    EmitResult,
    HandoffSchema,
)

__all__ = [
    "__version__",
    # base
    "StrictModel",
    "TimestampedModel",
    "SLUG_REGEX",
    "slug_validator",
    "path_exists_validator",
    "absolute_path_validator",
    # md loader
    "load_md_with_frontmatter",
    "save_md_with_frontmatter",
    "validate_md_against_schema",
    # context
    "ContextSchema",
    "PipelinePosition",
    "RSEntry",
    "StackEntry",
    # escopo
    "EscopoSchema",
    "FuncionalidadeEntry",
    # brainstorm state (ADR-009 — Block 4 / Passo 4.4; ADR-046 — divergência)
    "BrainstormStateSchema",
    "CapturaInicial",
    "DeepDiveQA",
    "FaseBrainstorm",
    "AlternativaEntry",
    "LenteCriativa",
    "PesquisaWeb",
    "RefinamentoEntry",
    # threat model
    "ThreatEntry",
    "RSDetailEntry",
    "ThreatModelSchema",
    # plano index
    "ADREntry",
    "MilestoneBlockRef",
    "RSMappingEntry",
    "PlanoIndexSchema",
    # sub plano
    "PassoEntry",
    "SubPlanoSchema",
    # feature state (REL-05.1 — estado por projeto, ciclo memoria-v610)
    "FeatureEntry",
    "FeatureStateSchema",
    # implementation log
    "StepLogEntry",
    "ImplementationLogSchema",
    # memory
    "MemoryEntrySchema",
    # downstream
    "CAValidationEntry",
    "TestReportSchema",
    "VulnerabilityEntry",
    "SecurityReportSchema",
    "RecommendationEntry",
    "StaffReviewSchema",
    "GapEntry",
    "SentinelReportSchema",
    "RetrospectiveSchema",
    "ReviewReportSchema",
    # safelog (ADR-006)
    "SafeLogEntry",
    "AGENT_NAMES",
    "ERROR_CODES",
    "PHASE_REGEX",
    # handoff (ADR-011 + ADR-014 + ADR-015 — Block 05 / Passo 5.2)
    "HandoffSchema",
    "DecisionEntry",
    "EmitResult",
]
