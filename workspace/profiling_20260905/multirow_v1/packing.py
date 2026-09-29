"""Host-only identity ownership and lossless tensor packing; NumPy only.

No SDK calls, routing, solver arithmetic, file I/O, or device execution occur
here. Logical ownership and SDK COL_MAJOR serialization are separate steps.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np


def _positive_int(name: str, value: int) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be a positive integer")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


@dataclass(frozen=True)
class Layout:
    nrows: int = 105
    rows_per_pe: int = 3
    width: int = 7
    height: int = 5

    def __post_init__(self) -> None:
        for name in ("nrows", "rows_per_pe", "width", "height"):
            object.__setattr__(self, name, _positive_int(name, getattr(self, name)))
        if self.nrows % self.rows_per_pe:
            raise ValueError("nrows must be divisible by rows_per_pe")
        if self.width * self.height * self.rows_per_pe != self.nrows:
            raise ValueError("width * height * rows_per_pe must equal nrows")

    @property
    def npe(self) -> int:
        return self.width * self.height

    @property
    def ownership_shape(self) -> tuple[int, int, int]:
        return self.height, self.width, self.rows_per_pe

    def row_ids(self) -> np.ndarray:
        """row_ids[y,x,l] = R*(y*W+x)+l, in original atom index order."""
        return np.arange(self.nrows, dtype=np.int64).reshape(self.ownership_shape)


ONE_ROW = Layout(rows_per_pe=1, width=15, height=7)
THREE_ROWS = Layout()


def _array(value: np.ndarray, name: str) -> np.ndarray:
    result = np.asarray(value)
    if result.dtype.kind not in "buifc":
        raise ValueError(f"{name} must have a numeric dtype, not {result.dtype}")
    return result


def validate_identity_ownership(row_ids: np.ndarray, layout: Layout) -> None:
    ids = np.asarray(row_ids)
    if ids.shape != layout.ownership_shape or ids.dtype.kind not in "iu":
        raise ValueError("row_ids must be an integer [H,W,R] tensor")
    if np.any(ids < 0) or np.any(ids >= layout.nrows):
        raise ValueError("row_ids contain an out-of-range row")
    if np.unique(ids).size != layout.nrows:
        raise ValueError("ownership must contain every row exactly once")
    if not np.array_equal(ids, layout.row_ids()):
        raise ValueError("this version supports identity ownership only")


def pack_rows(values: np.ndarray, layout: Layout, *, row_ids=None) -> np.ndarray:
    """Copy canonical [N,...] into logical [H,W,R,...], preserving all bits."""
    if row_ids is not None:
        validate_identity_ownership(row_ids, layout)
    values = _array(values, "row values")
    if values.ndim < 1 or values.shape[0] != layout.nrows:
        raise ValueError("row values must have leading dimension N")
    if any(size == 0 for size in values.shape):
        raise ValueError("row tensor dimensions must be nonempty")
    return values.reshape(layout.ownership_shape + values.shape[1:]).copy(order="C")


def unpack_rows(values: np.ndarray, layout: Layout, *, row_ids=None) -> np.ndarray:
    """Copy logical [H,W,R,...] back to original canonical [N,...]."""
    if row_ids is not None:
        validate_identity_ownership(row_ids, layout)
    values = _array(values, "packed rows")
    if values.ndim < 3 or values.shape[:3] != layout.ownership_shape:
        raise ValueError("packed rows must have leading dimensions [H,W,R]")
    if any(size == 0 for size in values.shape):
        raise ValueError("row tensor dimensions must be nonempty")
    return values.reshape((layout.nrows,) + values.shape[3:]).copy(order="C")


ELL_DTYPES = {
    "diag": np.dtype("float32"),
    "row_length": np.dtype("uint32"),
    "columns": np.dtype("uint32"),
    "values": np.dtype("float32"),
    "rhs": np.dtype("float32"),
    "initial_x": np.dtype("float32"),
}


def validate_ell_inputs(inputs: Mapping[str, np.ndarray], layout: Layout) -> None:
    """Validate packing/ELL dimensions without changing matrix entries or precision."""
    if set(inputs) != set(ELL_DTYPES):
        raise ValueError(f"ELL inputs must contain exactly {sorted(ELL_DTYPES)}")
    arrays = {key: _array(inputs[key], key) for key in ELL_DTYPES}
    for key, dtype in ELL_DTYPES.items():
        if arrays[key].dtype != dtype:
            raise ValueError(f"{key} must have dtype {dtype}; implicit casts are forbidden")
    n = layout.nrows
    for name in ("diag", "row_length"):
        if arrays[name].shape != (n,):
            raise ValueError(f"{name} must have shape [N]")
    for name in ("rhs", "initial_x"):
        if arrays[name].shape != (n, 2):
            raise ValueError(f"{name} must have shape [N,2]")
    columns = arrays["columns"]
    if columns.ndim != 2 or columns.shape[0] != n or columns.shape[1] <= 0:
        raise ValueError("columns must have shape [N,MAX_DEGREE]")
    if arrays["values"].shape != columns.shape:
        raise ValueError("values and columns must have identical shapes")
    if np.any(arrays["row_length"] > columns.shape[1]):
        raise ValueError("row_length exceeds MAX_DEGREE")
    active = np.arange(columns.shape[1])[None, :] < arrays["row_length"][:, None]
    if np.any(columns[active] >= n):
        raise ValueError("an active ELL column is outside [0,N)")


def pack_ell_inputs(inputs: Mapping[str, np.ndarray], layout: Layout) -> dict:
    validate_ell_inputs(inputs, layout)
    return {key: pack_rows(inputs[key], layout) for key in ELL_DTYPES}


def unpack_ell_inputs(inputs: Mapping[str, np.ndarray], layout: Layout) -> dict:
    if set(inputs) != set(ELL_DTYPES):
        raise ValueError("packed ELL field set is invalid")
    result = {key: unpack_rows(inputs[key], layout) for key in ELL_DTYPES}
    validate_ell_inputs(result, layout)
    return result


def pack_trace(trace: np.ndarray, layout: Layout, records: int = 128) -> np.ndarray:
    """[N,K,2] -> [H,W,K,R,2]; PE offset is (k*R+l)*2+rhs."""
    records = _positive_int("records", records)
    trace = _array(trace, "trace")
    if trace.shape != (layout.nrows, records, 2):
        raise ValueError("canonical trace must have shape [N,K,2]")
    grouped = pack_rows(trace, layout)  # [H,W,R,K,2]
    return grouped.transpose(0, 1, 3, 2, 4).copy(order="C")


def unpack_trace(trace: np.ndarray, layout: Layout, records: int = 128) -> np.ndarray:
    records = _positive_int("records", records)
    trace = _array(trace, "packed trace")
    if trace.shape != (layout.height, layout.width, records, layout.rows_per_pe, 2):
        raise ValueError("packed trace must have shape [H,W,K,R,2]")
    return unpack_rows(trace.transpose(0, 1, 3, 2, 4), layout)


def pack_pe_times(times: np.ndarray, layout: Layout, records: int = 128) -> np.ndarray:
    """[PE,K,6] u16 -> [H,W,K,6], with no row axis or duplicated PE records."""
    records = _positive_int("records", records)
    times = _array(times, "PE timestamps")
    if times.dtype != np.dtype("uint16") or times.shape != (layout.npe, records, 6):
        raise ValueError("PE timestamps must be uint16 [PE,K,6]")
    return times.reshape(layout.height, layout.width, records, 6).copy(order="C")


def unpack_pe_times(times: np.ndarray, layout: Layout, records: int = 128) -> np.ndarray:
    records = _positive_int("records", records)
    times = _array(times, "packed PE timestamps")
    if times.dtype != np.dtype("uint16") or times.shape != (layout.height, layout.width, records, 6):
        raise ValueError("packed PE timestamps must be uint16 [H,W,K,6]")
    return times.reshape(layout.npe, records, 6).copy(order="C")


def local_buffer(logical: np.ndarray, layout: Layout) -> np.ndarray:
    """Collapse local axes in C order: [H,W,...] -> [H,W,L]. No wire ordering."""
    logical = _array(logical, "logical PE tensor")
    if logical.ndim < 3 or logical.shape[:2] != (layout.height, layout.width):
        raise ValueError("logical tensor must have shape [H,W,...]")
    if any(size == 0 for size in logical.shape):
        raise ValueError("logical tensor dimensions must be nonempty")
    return logical.reshape(layout.height, layout.width, -1).copy(order="C")


def flatten_sdk_col_major(buffer: np.ndarray, layout: Layout) -> np.ndarray:
    """Serialize [H,W,L] like frozen preprocess.flatten_colmajor (order='F').

    This is source-equivalent host conversion, not runtime-verified H2D.
    """
    buffer = _array(buffer, "local buffer")
    if buffer.ndim != 3 or buffer.shape[:2] != (layout.height, layout.width) or buffer.shape[2] <= 0:
        raise ValueError("local buffer must have nonempty shape [H,W,L]")
    return np.ascontiguousarray(buffer.reshape(-1, order="F")).copy()


def unflatten_sdk_col_major(wire: np.ndarray, layout: Layout, local_length: int) -> np.ndarray:
    """Inverse COL_MAJOR serialization; retain dtype rather than silently casting."""
    local_length = _positive_int("local_length", local_length)
    wire = _array(wire, "wire buffer")
    if wire.ndim != 1 or wire.size != layout.npe * local_length:
        raise ValueError("wire must be rank one with PE*local_length elements")
    return wire.reshape(layout.height, layout.width, local_length, order="F").copy(order="C")
