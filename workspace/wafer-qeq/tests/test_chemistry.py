from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from waferqeq.chemistry import (
    CANONICAL_UNITS,
    load_chemistry_trajectory,
    sha256_file,
    validate_chemistry_trajectory,
)
from waferqeq.direct import solve_kkt
from waferqeq.problem import QEqProblem


def make_dataset(root: Path, *, corrupt_source: bool = False) -> None:
    atom_ids = np.array([1, 2], dtype=np.int64)
    atomic_numbers = np.array([1, 6], dtype=np.int64)
    atom_types = np.array([1, 2], dtype=np.int64)
    frame_index = np.arange(2, dtype=np.int64)
    source_timestep = np.array([100, 101], dtype=np.int64)
    positions = np.array(
        [
            [[0.0, 0.0, 0.0], [1.2, 0.0, 0.0]],
            [[0.0, 0.0, 0.0], [1.21, 0.0, 0.0]],
        ],
        dtype=np.float64,
    )
    hessian = np.array(
        [
            [[10.0, 2.0], [2.0, 12.0]],
            [[10.0, 1.99], [1.99, 12.0]],
        ],
        dtype=np.float64,
    )
    electronegativity = np.tile(np.array([4.0, 8.0]), (2, 1))
    total_charge = np.zeros(2, dtype=np.float64)
    source_charges = []
    for index in range(2):
        problem = QEqProblem(
            hessian=hessian[index],
            electronegativity=electronegativity[index],
            total_charge=total_charge[index],
            positions=positions[index],
        )
        source_charges.append(solve_kkt(problem).charges)
    source_charges_array = np.array(source_charges, dtype=np.float64)
    if corrupt_source:
        source_charges_array[1, 0] += 1e-3

    payload = root / "arrays.npz"
    np.savez(
        payload,
        atom_ids=atom_ids,
        atomic_numbers=atomic_numbers,
        atom_types=atom_types,
        frame_index=frame_index,
        source_timestep=source_timestep,
        positions=positions,
        electronegativity=electronegativity,
        hessian=hessian,
        total_charge=total_charge,
        source_charges=source_charges_array,
        source_converged=np.ones(2, dtype=np.bool_),
    )
    manifest = {
        "schema": "waferqeq.chemistry-trajectory",
        "schema_version": 1,
        "dataset_id": "test-two-frame",
        "payload": "arrays.npz",
        "payload_sha256": sha256_file(payload),
        "units": CANONICAL_UNITS,
        "objective": "chi^T q + 0.5 q^T H q",
        "operator": "dense",
        "atom_count": 2,
        "frame_count": 2,
        "frames_consecutive": True,
        "source": {
            "engine": {"name": "test", "version": "1", "commit": "abc"},
            "exporter": {"name": "test", "version": "1"},
            "force_field": {"name": "test", "sha256": "0" * 64},
            "qeq": {"style": "test", "tolerance": 1e-12},
        },
        "license": {"redistribution_status": "test-only"},
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )


def test_load_and_validate_chemistry_trajectory(tmp_path) -> None:
    make_dataset(tmp_path)
    trajectory = load_chemistry_trajectory(tmp_path)
    report = validate_chemistry_trajectory(trajectory)
    assert trajectory.dataset_id == "test-two-frame"
    assert trajectory.n_atoms == 2
    assert len(trajectory.frames) == 2
    assert report.max_charge_error_vs_kkt < 1e-15


def test_loader_rejects_payload_checksum_mismatch(tmp_path) -> None:
    make_dataset(tmp_path)
    manifest_path = tmp_path / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["payload_sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        load_chemistry_trajectory(tmp_path)


def test_loader_rejects_duplicate_atom_ids(tmp_path) -> None:
    make_dataset(tmp_path)
    payload = tmp_path / "arrays.npz"
    with np.load(payload, allow_pickle=False) as original:
        arrays = {name: original[name] for name in original.files}
    arrays["atom_ids"] = np.array([1, 1], dtype=np.int64)
    np.savez(payload, **arrays)
    manifest_path = tmp_path / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["payload_sha256"] = sha256_file(payload)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="positive and unique"):
        load_chemistry_trajectory(tmp_path)


def test_validation_keeps_source_charges_distinct_from_oracle(tmp_path) -> None:
    make_dataset(tmp_path, corrupt_source=True)
    trajectory = load_chemistry_trajectory(tmp_path)
    with pytest.raises(ValueError, match="constraint|disagree"):
        validate_chemistry_trajectory(trajectory)


def test_loader_rejects_unsafe_object_array(tmp_path) -> None:
    make_dataset(tmp_path)
    payload = tmp_path / "arrays.npz"
    with np.load(payload, allow_pickle=False) as original:
        arrays = {name: original[name] for name in original.files}
    arrays["positions"] = np.array([[object()]], dtype=object)
    np.savez(payload, **arrays)
    manifest_path = tmp_path / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["payload_sha256"] = sha256_file(payload)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="unsafe|unsupported"):
        load_chemistry_trajectory(tmp_path)
