"""Read the accepted Stage-A artifacts without SDK or solver imports."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path, PurePosixPath

import numpy as np

HERE = Path(__file__).resolve().parent
STAGE_A = HERE.parent
QUALIFICATION_SHA256 = 'ba7e046000b83a5794f32d99542d599fde8cb7b78db45a5cd478fa0e07ea20b0'
MATRIX_NAMES = ('mat_vals_buf', 'mat_rows_buf', 'mat_col_loc_buf', 'mat_col_len_buf',
                'mat_col_idx_buf', 'y_rows_init_buf', 'local_nnz', 'local_nnz_cols',
                'local_nnz_rows')
WIDTH, HEIGHT, N = 15, 7, 105
CASES = ('event_001', 'event_023', 'event_046')
MASKS = (3, 3, 2)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_authenticated(path, expected):
    require(path.is_file() and not path.is_symlink(), 'Missing or symlinked input: ' + str(path))
    data = path.read_bytes()
    require(sha(data) == expected['sha256'] and len(data) == expected['bytes'],
            'Artifact identity mismatch: ' + str(path))
    return data


def load_inputs(root=None):
    root = Path(root or STAGE_A / 'qualification-v1')
    require(root.is_dir() and not root.is_symlink(), 'Invalid Stage-A directory')
    path = root / 'qualification.json'
    require(path.is_file() and not path.is_symlink(), 'Invalid qualification report')
    report_bytes = path.read_bytes()
    require(sha(report_bytes) == QUALIFICATION_SHA256, 'Stage-A report hash differs')
    report = json.loads(report_bytes)
    require(report['status'] == 'host-inputs-qualified-device-gates-open', 'Wrong Stage-A scope')
    require(report['performance_result'] is None and not report['new_solver_or_device_execution'],
            'Unexpected Stage-A execution claim')
    for name, expected in report['local_sources'].items():
        relative = PurePosixPath(expected['snapshot'])
        require(not relative.is_absolute() and '..' not in relative.parts
                and relative.parts == ('sources', name), 'Unsafe source snapshot path')
        read_authenticated(root.joinpath(*relative.parts), expected)
    require(set(report['artifacts']) == {'fixture.npz', 'sdk_input_payload.npz'}, 'Wrong artifact inventory')
    archives = {}
    for name, expected in report['artifacts'].items():
        data = read_authenticated(root / name, expected)
        with np.load(io.BytesIO(data), allow_pickle=False) as z:
            archives[name] = {key: z[key].copy() for key in z.files}
    arrays, packed = archives['fixture.npz'], archives['sdk_input_payload.npz']
    require(arrays['dense_h'].shape == (N, N) and arrays['dense_h'].dtype == np.float32, 'Wrong H schema')
    require(np.isfinite(arrays['dense_h']).all(), 'Nonfinite H')
    matrix = {}
    for name in MATRIX_NAMES:
        hwl, wire = packed[name], packed['wire_' + name]
        dtype = np.float32 if name == 'mat_vals_buf' else np.uint16
        require(hwl.ndim == 3 and hwl.shape[:2] == (HEIGHT, WIDTH) and hwl.dtype == dtype,
                'Wrong packed matrix schema')
        expected_wire = hwl.ravel(order='F').astype(np.float32 if dtype == np.float32 else np.uint32)
        require(wire.dtype == expected_wire.dtype and wire.shape == expected_wire.shape
                and wire.tobytes() == expected_wire.tobytes(), 'Wrong matrix wire layout')
        matrix[name] = wire
    cases = {}
    for label, mask in zip(CASES, MASKS):
        p = arrays[label + '_p']
        require(p.shape == (N, 2) and p.dtype == np.float32 and np.isfinite(p).all(), 'Wrong search vector')
        wires = []
        for rhs in range(2):
            wire = packed[f'{label}_x_rhs{rhs}_wire']
            # Native x(px,py)=p[7*px+py]; COL_MAJOR is py fastest.
            require(wire.shape == (N,) and wire.dtype == np.float32
                    and wire.tobytes() == p[:, rhs].copy().tobytes(), 'Wrong native x wire')
            wires.append(wire)
        cases[label] = {'p': p, 'mask': mask, 'x_wire': tuple(wires)}
    return {'stage_a_report_sha256': QUALIFICATION_SHA256, 'report': report,
            'matrix': matrix, 'h': arrays['dense_h'], 'cases': cases,
            'historical_arrays': arrays}


def decode_output(wire):
    require(isinstance(wire, np.ndarray) and wire.shape == (N,) and wire.dtype == np.float32,
            'Wrong output wire shape/dtype')
    # SDK y is row-owned, so convert column-major transport to row-major rows.
    return wire.reshape((HEIGHT, WIDTH), order='F').reshape(N).copy()


def encode_output(canonical):
    require(isinstance(canonical, np.ndarray) and canonical.shape == (N,)
            and canonical.dtype == np.float32, 'Wrong output vector shape/dtype')
    return canonical.reshape(HEIGHT, WIDTH).ravel(order='F').copy()
