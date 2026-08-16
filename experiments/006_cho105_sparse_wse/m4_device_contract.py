"""Host-side ABI and exact per-PE path oracle for M4 Gate F0.

Both device arms execute one common state machine.  The host selects the arm
only by uploading either a full packed-exact schedule or the frozen
graph-selective schedule, plus a fail-closed schedule tag.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
import hashlib

import numpy as np

import m1_reference as M1
import m4_sparse_schedule as M4
import run_m3_allgather as M3
from preprocess import HEIGHT, MAX_DEGREE, N_ATOMS, WIDTH, PreparedFrame


ARM_PACKED_EXACT = "packed_exact"
ARM_PACKED_SPARSE = "packed_sparse"
ARMS = (ARM_PACKED_EXACT, ARM_PACKED_SPARSE)
ARM_CODES = {ARM_PACKED_EXACT: 0, ARM_PACKED_SPARSE: 1}
SCHEDULE_TAGS = {
    ARM_PACKED_EXACT: np.uint32(0x50455831),  # "PEX1"
    ARM_PACKED_SPARSE: np.uint32(0x50535031),  # "PSP1"
}
PHASE_PRECHECK_DONE = 1
PHASE_DONE = 5
HORIZONTAL_STAGES = WIDTH - 1
VERTICAL_STAGES = HEIGHT - 1
PATH_AUDIT_WORDS = 16
STATUS_WORDS = 8
VECTOR_SLOTS = 2 * N_ATOMS


@dataclass(frozen=True, slots=True)
class DeviceInputs:
    diag: np.ndarray
    row_length: np.ndarray
    columns: np.ndarray
    values: np.ndarray
    local_pair: np.ndarray
    schedule_tag: np.ndarray
    sparse_x_min_row: np.ndarray
    sparse_x_max_row: np.ndarray
    sparse_send_south_masks: np.ndarray
    sparse_recv_from_north_masks: np.ndarray
    sparse_send_north_masks: np.ndarray
    sparse_recv_from_south_masks: np.ndarray


def _full_vertical_masks() -> tuple[np.ndarray, ...]:
    full = np.uint32((1 << WIDTH) - 1)
    shape = (HEIGHT, WIDTH, VERTICAL_STAGES)
    send_south = np.zeros(shape, dtype=np.uint32)
    recv_from_north = np.zeros(shape, dtype=np.uint32)
    send_north = np.zeros(shape, dtype=np.uint32)
    recv_from_south = np.zeros(shape, dtype=np.uint32)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            for stage in range(VERTICAL_STAGES):
                if y < HEIGHT - 1 and stage <= y:
                    send_south[y, x, stage] = full
                if y > stage:
                    recv_from_north[y, x, stage] = full
                if y > 0 and y + stage < HEIGHT:
                    send_north[y, x, stage] = full
                if y + stage + 1 < HEIGHT:
                    recv_from_south[y, x, stage] = full
    return send_south, recv_from_north, send_north, recv_from_south


def build_device_inputs(
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
    arm: str,
) -> DeviceInputs:
    """Build exactly the tensors uploaded to one fresh P or S process."""

    if arm not in ARMS:
        raise ValueError(f"unknown M4 arm {arm!r}")
    M4.validate_sparse_schedule(schedule, prepared)
    pairs = M3.frame_zero_direction(prepared).reshape(HEIGHT, WIDTH, 2)
    if arm == ARM_PACKED_EXACT:
        x_min = np.zeros((HEIGHT, WIDTH, WIDTH), dtype=np.uint32)
        x_max = np.full((HEIGHT, WIDTH, WIDTH), WIDTH - 1, dtype=np.uint32)
        masks = _full_vertical_masks()
    else:
        bounds_min = np.asarray(schedule.x_min, dtype=np.uint32).reshape(
            HEIGHT, WIDTH
        )
        bounds_max = np.asarray(schedule.x_max, dtype=np.uint32).reshape(
            HEIGHT, WIDTH
        )
        x_min = np.broadcast_to(
            bounds_min[:, np.newaxis, :], (HEIGHT, WIDTH, WIDTH)
        ).copy()
        x_max = np.broadcast_to(
            bounds_max[:, np.newaxis, :], (HEIGHT, WIDTH, WIDTH)
        ).copy()
        masks = (
            np.asarray(schedule.send_south_masks, dtype=np.uint32).copy(),
            np.asarray(
                schedule.receive_from_north_masks, dtype=np.uint32
            ).copy(),
            np.asarray(schedule.send_north_masks, dtype=np.uint32).copy(),
            np.asarray(
                schedule.receive_from_south_masks, dtype=np.uint32
            ).copy(),
        )
    tag = np.full(
        (HEIGHT, WIDTH, 1), SCHEDULE_TAGS[arm], dtype=np.uint32
    )
    result = DeviceInputs(
        diag=np.asarray(prepared.diag, dtype=np.float32).copy(),
        row_length=np.asarray(prepared.row_length, dtype=np.uint32).copy(),
        columns=np.asarray(prepared.columns, dtype=np.uint32).copy(),
        values=np.asarray(prepared.values, dtype=np.float32).copy(),
        local_pair=np.asarray(pairs, dtype=np.float32).copy(),
        schedule_tag=tag,
        sparse_x_min_row=x_min,
        sparse_x_max_row=x_max,
        sparse_send_south_masks=masks[0],
        sparse_recv_from_north_masks=masks[1],
        sparse_send_north_masks=masks[2],
        sparse_recv_from_south_masks=masks[3],
    )
    validate_device_inputs(result, prepared, arm)
    return result


def validate_device_inputs(
    inputs: DeviceInputs,
    prepared: PreparedFrame,
    arm: str,
) -> None:
    if arm not in ARMS:
        raise ValueError(f"unknown M4 arm {arm!r}")
    expected_shapes = {
        "diag": (HEIGHT, WIDTH, 1),
        "row_length": (HEIGHT, WIDTH, 1),
        "columns": (HEIGHT, WIDTH, MAX_DEGREE),
        "values": (HEIGHT, WIDTH, MAX_DEGREE),
        "local_pair": (HEIGHT, WIDTH, 2),
        "schedule_tag": (HEIGHT, WIDTH, 1),
        "sparse_x_min_row": (HEIGHT, WIDTH, WIDTH),
        "sparse_x_max_row": (HEIGHT, WIDTH, WIDTH),
        "sparse_send_south_masks": (HEIGHT, WIDTH, VERTICAL_STAGES),
        "sparse_recv_from_north_masks": (HEIGHT, WIDTH, VERTICAL_STAGES),
        "sparse_send_north_masks": (HEIGHT, WIDTH, VERTICAL_STAGES),
        "sparse_recv_from_south_masks": (HEIGHT, WIDTH, VERTICAL_STAGES),
    }
    expected_dtypes = {
        "diag": np.dtype(np.float32),
        "row_length": np.dtype(np.uint32),
        "columns": np.dtype(np.uint32),
        "values": np.dtype(np.float32),
        "local_pair": np.dtype(np.float32),
        "schedule_tag": np.dtype(np.uint32),
        "sparse_x_min_row": np.dtype(np.uint32),
        "sparse_x_max_row": np.dtype(np.uint32),
        "sparse_send_south_masks": np.dtype(np.uint32),
        "sparse_recv_from_north_masks": np.dtype(np.uint32),
        "sparse_send_north_masks": np.dtype(np.uint32),
        "sparse_recv_from_south_masks": np.dtype(np.uint32),
    }
    for item in fields(inputs):
        array = np.asarray(getattr(inputs, item.name))
        if array.shape != expected_shapes[item.name]:
            raise ValueError(
                f"{item.name} shape {array.shape} != {expected_shapes[item.name]}"
            )
        if array.dtype != expected_dtypes[item.name]:
            raise ValueError(
                f"{item.name} dtype {array.dtype} != {expected_dtypes[item.name]}"
            )
    if np.any(inputs.schedule_tag != SCHEDULE_TAGS[arm]):
        raise ValueError("schedule tag does not match the selected arm")
    if np.any(~np.isfinite(inputs.diag)) or np.any(inputs.diag <= 0):
        raise ValueError("diagonal must be finite and positive")
    if np.any(~np.isfinite(inputs.local_pair)):
        raise ValueError("local pairs must be finite")
    if np.any(inputs.row_length > MAX_DEGREE):
        raise ValueError("row length exceeds MAX_DEGREE")

    owner_columns = np.arange(WIDTH, dtype=np.uint32)[None, None, :]
    if np.any(inputs.sparse_x_min_row > owner_columns):
        raise ValueError("an x_min bound excludes its owner")
    if np.any(inputs.sparse_x_max_row < owner_columns):
        raise ValueError("an x_max bound excludes its owner")
    if np.any(inputs.sparse_x_max_row >= WIDTH):
        raise ValueError("an x_max bound is outside the mesh")
    if np.any(inputs.sparse_x_min_row[:, 1:, :] != inputs.sparse_x_min_row[:, :1, :]):
        raise ValueError("x_min bounds differ within a physical row")
    if np.any(inputs.sparse_x_max_row[:, 1:, :] != inputs.sparse_x_max_row[:, :1, :]):
        raise ValueError("x_max bounds differ within a physical row")

    low_mask = (1 << WIDTH) - 1
    directional = (
        inputs.sparse_send_south_masks,
        inputs.sparse_recv_from_north_masks,
        inputs.sparse_send_north_masks,
        inputs.sparse_recv_from_south_masks,
    )
    if any(
        int(value) & ~low_mask
        for array in directional
        for value in array.reshape(-1)
    ):
        raise ValueError("a vertical mask uses a bit outside the owner row")
    for y in range(HEIGHT - 1):
        np.testing.assert_array_equal(
            inputs.sparse_send_south_masks[y],
            inputs.sparse_recv_from_north_masks[y + 1],
        )
        np.testing.assert_array_equal(
            inputs.sparse_send_north_masks[y + 1],
            inputs.sparse_recv_from_south_masks[y],
        )

    np.testing.assert_array_equal(inputs.diag, prepared.diag)
    np.testing.assert_array_equal(inputs.row_length, prepared.row_length)
    np.testing.assert_array_equal(inputs.columns, prepared.columns)
    np.testing.assert_array_equal(inputs.values, prepared.values)


def expected_precheck_status(
    prepared: PreparedFrame,
    arm: str,
) -> np.ndarray:
    result = np.zeros((HEIGHT, WIDTH, STATUS_WORDS), dtype=np.uint32)
    result[:, :, 0] = 1
    result[:, :, 1] = np.arange(N_ATOMS, dtype=np.uint32).reshape(
        HEIGHT, WIDTH
    )
    result[:, :, 2] = ARM_CODES[arm]
    result[:, :, 3] = PHASE_PRECHECK_DONE
    result[:, :, 4] = prepared.row_length[:, :, 0]
    result[:, :, 5] = HORIZONTAL_STAGES
    result[:, :, 6] = VERTICAL_STAGES
    result[:, :, 7] = 0
    return result


def expected_status(prepared: PreparedFrame, arm: str) -> np.ndarray:
    result = expected_precheck_status(prepared, arm)
    result[:, :, 3] = PHASE_DONE
    return result


def expected_path_audit(inputs: DeviceInputs, arm: str) -> np.ndarray:
    """Replay the device predicates and return every exact local counter."""

    if arm not in ARMS:
        raise ValueError(f"unknown M4 arm {arm!r}")
    audit = np.zeros((HEIGHT, WIDTH, PATH_AUDIT_WORDS), dtype=np.uint32)
    audit[:, :, 0] = ARM_CODES[arm]
    audit[:, :, 1] = HORIZONTAL_STAGES
    audit[:, :, 2] = VERTICAL_STAGES
    audit[:, :, 15] = 1

    for stage in range(HORIZONTAL_STAGES):
        for y in range(HEIGHT):
            for x in range(WIDTH):
                if x < WIDTH - 1 and stage <= x:
                    owner_column = x - stage
                    if x < int(inputs.sparse_x_max_row[y, x, owner_column]):
                        audit[y, x, 3] += 1
                        audit[y, x + 1, 4] += 1
                        audit[y, x, 9] += 2
                        audit[y, x + 1, 10] += 2
                if x > 0 and x + stage < WIDTH:
                    owner_column = x + stage
                    if x > int(inputs.sparse_x_min_row[y, x, owner_column]):
                        audit[y, x, 3] += 1
                        audit[y, x - 1, 4] += 1
                        audit[y, x, 9] += 2
                        audit[y, x - 1, 10] += 2

    vertical = (
        (inputs.sparse_send_south_masks, 1),
        (inputs.sparse_send_north_masks, -1),
    )
    for masks, delta_y in vertical:
        for y in range(HEIGHT):
            destination_y = y + delta_y
            if destination_y < 0 or destination_y >= HEIGHT:
                if np.any(masks[y]):
                    raise ValueError("vertical send mask points outside the mesh")
                continue
            for x in range(WIDTH):
                for stage in range(VERTICAL_STAGES):
                    mask = int(masks[y, x, stage])
                    if not mask:
                        continue
                    count = mask.bit_count()
                    audit[y, x, 5] += 1
                    audit[destination_y, x, 6] += 1
                    audit[y, x, 7] += count
                    audit[destination_y, x, 8] += count
                    audit[y, x, 9] += 2 * count
                    audit[destination_y, x, 10] += 2 * count
    return audit


def expected_exchange_vector(
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
    arm: str,
) -> np.ndarray:
    pairs = M3.frame_zero_direction(prepared)
    if arm == ARM_PACKED_SPARSE:
        return M4.expected_sparse_vector(schedule, pairs)
    if arm != ARM_PACKED_EXACT:
        raise ValueError(f"unknown M4 arm {arm!r}")
    packed = M3.expected_global_vector(pairs)
    return np.broadcast_to(
        packed, (HEIGHT, WIDTH, VECTOR_SLOTS)
    ).copy()


def expected_ap(prepared: PreparedFrame) -> np.ndarray:
    return M1.one_update_ordered_f32(prepared).ap.reshape(HEIGHT, WIDTH, 2)


def _sha256_array(array: np.ndarray) -> str:
    contiguous = np.ascontiguousarray(array)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def device_contract_record(
    prepared: PreparedFrame,
    schedule: M4.SparseSchedule,
) -> dict[str, object]:
    arms: dict[str, object] = {}
    for arm in ARMS:
        inputs = build_device_inputs(prepared, schedule, arm)
        audit = expected_path_audit(inputs, arm)
        vector = expected_exchange_vector(prepared, schedule, arm)
        arms[arm] = {
            "arm_code": ARM_CODES[arm],
            "schedule_tag_u32": int(SCHEDULE_TAGS[arm]),
            "device_input_sha256": {
                item.name: _sha256_array(getattr(inputs, item.name))
                for item in fields(inputs)
            },
            "expected_precheck_status_sha256": _sha256_array(
                expected_precheck_status(prepared, arm)
            ),
            "expected_status_sha256": _sha256_array(
                expected_status(prepared, arm)
            ),
            "expected_path_audit_sha256": _sha256_array(audit),
            "expected_exchange_vector_sha256": _sha256_array(vector),
            "global_audit_sums": {
                "horizontal_owner_edges": int(np.sum(audit[:, :, 3])),
                "vertical_nonempty_batches": int(np.sum(audit[:, :, 5])),
                "vertical_owner_edges": int(np.sum(audit[:, :, 7])),
                "payload_words": int(np.sum(audit[:, :, 9])),
                "physical_send_operations": int(
                    np.sum(audit[:, :, 3] + audit[:, :, 5])
                ),
            },
        }
    return {
        "schema_version": 1,
        "experiment": "006_cho105_sparse_wse_m4_device_contract",
        "schedule_fingerprint_sha256": M4.schedule_fingerprint(schedule),
        "expected_ap_sha256": _sha256_array(expected_ap(prepared)),
        "arms": arms,
        "claim_boundary": (
            "Host-derived device ABI, exact path counters, and scientific "
            "oracles. No CSL compilation, Fabric Simulator cycles, or "
            "physical WSE-3 measurement is represented."
        ),
    }
