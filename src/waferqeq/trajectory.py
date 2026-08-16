"""Reference semantics for trajectory-coherent auxiliary initial guesses."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

import numpy as np
from numpy.typing import NDArray

Predictor = Literal["cold", "previous", "extrapolated"]
PREDICTORS: tuple[Predictor, ...] = ("cold", "previous", "extrapolated")
PREDICTOR_CODES: dict[Predictor, int] = {
    "cold": 0,
    "previous": 1,
    "extrapolated": 2,
}


def predict_auxiliary(
    predictor: Predictor,
    history: Sequence[NDArray[np.float32]],
    *,
    shape: tuple[int, int],
) -> NDArray[np.float32]:
    """Return the f32 initial guess defined by a trajectory predictor.

    ``history`` contains completed auxiliary solutions in chronological order.
    Linear extrapolation falls back to the preceding solution until two frames
    are available. The explicit f32 operations match the CSL implementation.
    """

    if predictor not in PREDICTORS:
        raise ValueError(f"unknown predictor: {predictor!r}")
    if len(shape) != 2 or shape[0] < 1 or shape[1] < 1:
        raise ValueError("shape must contain two positive dimensions")
    for auxiliary in history:
        if auxiliary.shape != shape:
            raise ValueError("every history item must have the requested shape")
        if auxiliary.dtype != np.float32 or not np.all(np.isfinite(auxiliary)):
            raise ValueError("history items must be finite f32 arrays")

    if predictor == "cold" or not history:
        return np.zeros(shape, dtype=np.float32)
    if predictor == "previous" or len(history) == 1:
        return np.array(history[-1], dtype=np.float32, copy=True)

    return np.asarray(
        np.float32(2.0) * history[-1] - history[-2], dtype=np.float32
    )
