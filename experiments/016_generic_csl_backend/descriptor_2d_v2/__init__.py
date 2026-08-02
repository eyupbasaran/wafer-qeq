"""Descriptor-driven 2D v2 host bridge for Experiment 016."""

from .conformance import (
    CONFORMANCE_KINDS,
    ConformanceFixtureV2,
    build_conformance_fixture_v2,
)
from .lower import Descriptor2DV2LoweringError, lower_descriptor_program_v2
from .model import (
    BINDING_SCHEMA,
    BINDING_VERSION,
    DESCRIPTOR_2D_V2_NONCLAIMS,
    Descriptor2DV2Error,
    OperationBindingV2,
    ProgramBindingV2,
    SourceValueV2,
    StageBindingV2,
    StorageBindingV2,
    program_binding_sha256,
)
from .verify import (
    BarrierSnapshotV2,
    Descriptor2DV2VerificationError,
    ReplayResultV2,
    ReplayTransferV2,
    VerificationReportV2,
    replay_descriptor_program_v2,
    verify_descriptor_program_v2,
)

__all__ = [
    "BINDING_SCHEMA",
    "BINDING_VERSION",
    "CONFORMANCE_KINDS",
    "DESCRIPTOR_2D_V2_NONCLAIMS",
    "BarrierSnapshotV2",
    "ConformanceFixtureV2",
    "Descriptor2DV2Error",
    "Descriptor2DV2LoweringError",
    "Descriptor2DV2VerificationError",
    "OperationBindingV2",
    "ProgramBindingV2",
    "ReplayResultV2",
    "ReplayTransferV2",
    "SourceValueV2",
    "StageBindingV2",
    "StorageBindingV2",
    "VerificationReportV2",
    "build_conformance_fixture_v2",
    "lower_descriptor_program_v2",
    "program_binding_sha256",
    "replay_descriptor_program_v2",
    "verify_descriptor_program_v2",
]
