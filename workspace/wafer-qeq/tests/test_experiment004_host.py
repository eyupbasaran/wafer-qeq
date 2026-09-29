from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from waferqeq.chemistry import (
    ChemistryFrame,
    ChemistryFrameValidation,
    ChemistryTrajectory,
    ChemistryValidationReport,
)
from waferqeq.direct import solve_kkt
from waferqeq.problem import QEqProblem

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "experiments" / "004_trajectory_coherence" / "run.py"


def load_runner():
    name = "experiment004_run"
    spec = importlib.util.spec_from_file_location(name, RUNNER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def chemistry_fixture() -> tuple[ChemistryTrajectory, ChemistryValidationReport]:
    problem = QEqProblem(
        hessian=np.array([[10.0, 2.0], [2.0, 12.0]]),
        electronegativity=np.array([4.0, 8.0]),
        total_charge=0.0,
        positions=np.array([[0.0, 0.0, 0.0], [1.2, 0.0, 0.0]]),
        label="chemistry-frame",
    )
    charges = solve_kkt(problem).charges
    atom_ids = np.array([1, 2], dtype=np.int64)
    atomic_numbers = np.array([1, 6], dtype=np.int64)
    atom_types = np.array([1, 2], dtype=np.int64)
    frames = tuple(
        ChemistryFrame(
            frame_index=index,
            source_timestep=100 + index,
            atom_ids=atom_ids,
            atomic_numbers=atomic_numbers,
            atom_types=atom_types,
            problem=problem,
            source_charges=charges,
            source_converged=True,
        )
        for index in range(2)
    )
    validations = tuple(
        ChemistryFrameValidation(
            frame_index=index,
            source_timestep=100 + index,
            charge_residual=0.0,
            stationarity_inf=0.0,
            scaled_kkt_backward_error=1e-16,
            charge_max_error_vs_kkt=2e-16,
            charge_rmse_vs_kkt=1e-16,
            condition_number=2.0,
        )
        for index in range(2)
    )
    trajectory = ChemistryTrajectory(
        dataset_id="test-chemistry",
        payload_sha256="a" * 64,
        metadata={"source": {"engine": {"name": "test"}}},
        frames=frames,
    )
    report = ChemistryValidationReport(
        dataset_id="test-chemistry",
        frames=validations,
        max_charge_residual=0.0,
        max_scaled_kkt_backward_error=1e-16,
        max_charge_error_vs_kkt=2e-16,
    )
    return trajectory, report


def test_generated_input_preserves_sixteen_frame_default() -> None:
    runner = load_runner()
    args = SimpleNamespace(
        trajectory=None,
        frames=None,
        amplitude=0.03,
        total_charge=0.0,
    )
    sequence = runner.build_input_sequence(args, n=8)
    assert sequence.kind == "generated"
    assert len(sequence.frames) == 16
    assert sequence.frames[0].problem.n_atoms == 8


def test_chemistry_input_carries_provenance_and_frame_metrics(monkeypatch) -> None:
    runner = load_runner()
    trajectory, report = chemistry_fixture()
    monkeypatch.setattr(runner, "load_chemistry_trajectory", lambda _: trajectory)
    monkeypatch.setattr(runner, "validate_chemistry_trajectory", lambda _: report)
    args = SimpleNamespace(
        trajectory=Path("unused"),
        frames=None,
        amplitude=999.0,
        total_charge=999.0,
    )
    sequence = runner.build_input_sequence(args, n=2)
    assert sequence.kind == "chemistry_trajectory"
    assert sequence.dataset_id == "test-chemistry"
    assert sequence.payload_sha256 == "a" * 64
    assert [frame.source_timestep for frame in sequence.frames] == [100, 101]
    assert sequence.frames[0].source_charge_max_error_vs_oracle == 2e-16


def test_chemistry_input_rejects_compiled_size_mismatch(monkeypatch) -> None:
    runner = load_runner()
    trajectory, _ = chemistry_fixture()
    monkeypatch.setattr(runner, "load_chemistry_trajectory", lambda _: trajectory)
    args = SimpleNamespace(
        trajectory=Path("unused"),
        frames=None,
        amplitude=0.03,
        total_charge=0.0,
    )
    with pytest.raises(ValueError, match="compiled N=3"):
        runner.build_input_sequence(args, n=3)
