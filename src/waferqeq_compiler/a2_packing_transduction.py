"""Pure pre-outcome gates for the Experiment017 packing-capacity study.

This module does not read simulator results or activate an experiment.  It
implements only the sign, interaction, endpoint-selection, and capacity-control
rules whose semantics must be fixed before any outcome becomes visible.
"""

from __future__ import annotations

from typing import Literal


EpochCycleClassification = Literal[
    "non-informative",
    "concordant",
    "discordant",
]

ALLOWED_MECHANISM_ENDPOINT_IDS = (
    "routed-batch-events",
    "packets",
    "flits",
    "directed-link-activity",
)
EXPECTED_CAPACITY_P_STATE = "IA"


class A2PackingTransductionError(ValueError):
    """Raised when a pre-outcome packing-transduction gate is malformed."""


def _integer(name: str, value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise A2PackingTransductionError(f"{name} must be an exact integer")
    return value


def _sign(value: int) -> int:
    return (value > 0) - (value < 0)


def classify_epoch_cycle(
    delta_epochs: int,
    delta_cycles: int,
) -> EpochCycleClassification:
    """Classify epoch/cycle direction without treating epoch ties as evidence."""

    epochs = _integer("delta_epochs", delta_epochs)
    cycles = _integer("delta_cycles", delta_cycles)
    if epochs == 0:
        return "non-informative"
    if _sign(epochs) == _sign(cycles):
        return "concordant"
    return "discordant"


def capacity_interaction(
    delta_at_2p: int,
    delta_at_p: int,
) -> int:
    """Return ``(A2-A1)[2p] - (A2-A1)[p]`` in endpoint-native units."""

    at_2p = _integer("delta_at_2p", delta_at_2p)
    at_p = _integer("delta_at_p", delta_at_p)
    return at_2p - at_p


def capacity_interaction_is_favorable(
    delta_at_2p: int,
    delta_at_p: int,
) -> bool:
    """Return whether the preregistered capacity interaction is negative."""

    return capacity_interaction(delta_at_2p, delta_at_p) < 0


def validate_mechanism_endpoint_selection(
    selected_endpoint_id: str | None,
    *,
    outcomes_visible: bool,
) -> str:
    """Validate a homologous activity endpoint chosen before outcome access."""

    if outcomes_visible is not False:
        raise A2PackingTransductionError(
            "mechanism endpoint selection must precede outcome visibility"
        )
    if selected_endpoint_id is None:
        raise A2PackingTransductionError(
            "one homologous mechanism endpoint must be selected"
        )
    if selected_endpoint_id == "cycles":
        raise A2PackingTransductionError(
            "cycles cannot substitute for a homologous activity endpoint"
        )
    if selected_endpoint_id not in ALLOWED_MECHANISM_ENDPOINT_IDS:
        raise A2PackingTransductionError(
            "mechanism endpoint is outside the frozen allowlist"
        )
    return selected_endpoint_id


def validate_capacity_p_control(
    *,
    a1_state: str,
    a2_state: str,
    a1_path_bytes: bytes,
    a2_path_bytes: bytes,
) -> None:
    """Require identical canonical IA paths for both widths at capacity ``p``."""

    if a1_state != EXPECTED_CAPACITY_P_STATE:
        raise A2PackingTransductionError("capacity-p A1 state is not canonical IA")
    if a2_state != EXPECTED_CAPACITY_P_STATE:
        raise A2PackingTransductionError("capacity-p A2 state is not canonical IA")
    if not isinstance(a1_path_bytes, bytes) or not a1_path_bytes:
        raise A2PackingTransductionError(
            "capacity-p A1 path bytes must be nonempty bytes"
        )
    if not isinstance(a2_path_bytes, bytes) or not a2_path_bytes:
        raise A2PackingTransductionError(
            "capacity-p A2 path bytes must be nonempty bytes"
        )
    if a1_path_bytes != a2_path_bytes:
        raise A2PackingTransductionError("capacity-p A1/A2 canonical path bytes differ")
