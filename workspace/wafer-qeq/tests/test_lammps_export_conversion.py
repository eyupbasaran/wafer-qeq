from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import numpy as np
import pytest

from waferqeq.chemistry import REQUIRED_ARRAYS, load_chemistry_trajectory
from waferqeq.chemistry import deterministic_savez, sha256_file
from waferqeq.lammps_export import (
    EVIDENCE_ARRAYS,
    PINNED_LAMMPS_COMMIT,
    convert_qeq_exports,
    load_source_evidence,
    parse_type_mapping,
    validate_source_evidence_against_trajectory,
)


def _write_frame(path: Path, timestep: int, *, matvecs: int = 3) -> None:
    edges = (
        (1, 1, 20.0, 0.0, 0.0, 0.25),
        (1, 2, -19.0, 0.0, 0.0, 0.5),
        (1, 2, 1.0, 0.0, 0.0, 1.0),
    )
    hessian = np.array([[10.5, 1.5], [1.5, 12.0]], dtype=np.float64)
    chi = np.array([4.0, 8.0], dtype=np.float64)
    s = np.linalg.solve(hessian, -chi)
    t_raw = np.linalg.solve(hessian, -np.ones(2, dtype=np.float64))
    u = float(np.sum(s) / np.sum(t_raw))
    charge = s - u * t_raw
    if timestep == 0:
        s_start = np.zeros(2, dtype=np.float64)
        t_start = np.zeros(2, dtype=np.float64)
    else:
        # The test trajectory has the same final vectors at frame zero, so the
        # pinned first predictor update is exactly 4*s and 3*t.
        s_start = 4.0 * s
        t_start = 3.0 * t_raw

    lines = [
        "WAFERQEQ_QEQ_SYSTEM 1",
        f"lammps_commit {PINNED_LAMMPS_COMMIT}",
        f"timestep {timestep}",
        "fix_id qeq",
        "qeq_length_unit angstrom",
        "qeq_energy_unit electron_volt",
        "qeq_charge_unit elementary_charge",
        "cell_representation lammps_restricted_triclinic",
        "box_origin 0 0 0",
        "cell_a 20 0 0",
        "cell_b 0 20 0",
        "cell_c 0 0 20",
        "periodic 1 1 1",
        "triclinic 0",
        "triclinic_general 0",
        "cutoff_lower 0",
        "cutoff_upper 10",
        "solver_tolerance 1e-12",
        "external_field 0",
        "dual_enabled 0",
        "matrix_free 0",
        "max_iterations 200",
        "history_depth 4",
        f"matvecs_s {matvecs}",
        f"matvecs_t {matvecs}",
        "n_atoms 2",
        f"n_offdiag_entries {len(edges)}",
        "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge",
    ]
    atom_data = (
        (1, 1, chi[0], 10.0, 1.0, 0.0, 0.0, 0.0),
        (2, 2, chi[1], 12.0, 1.2, 1.0 + timestep * 0.01, 0.0, 0.0),
    )
    for index, values in enumerate(atom_data):
        tag, atom_type, atom_chi, eta, gamma, x, y, z = values
        numeric = (
            atom_chi,
            eta,
            gamma,
            x,
            y,
            z,
            -atom_chi,
            -1.0,
            s_start[index],
            t_start[index],
            s[index],
            t_raw[index],
            charge[index],
        )
        lines.append(
            f"{tag} {atom_type} " + " ".join(f"{float(value):.17g}" for value in numeric)
        )
    lines.append("offdiag tag_i tag_j dx dy dz value")
    lines.extend(
        f"{tag_i} {tag_j} {dx:.17g} {dy:.17g} {dz:.17g} {value:.17g}"
        for tag_i, tag_j, dx, dy, dz, value in edges
    )
    lines.append("end")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _make_source(root: Path, *, matvecs: int = 3) -> tuple[Path, Path]:
    exports = root / "exports"
    exports.mkdir(parents=True)
    _write_frame(exports / "frame_1.wqeq", 1, matvecs=matvecs)
    _write_frame(exports / "frame_0.wqeq", 0, matvecs=matvecs)
    force_field = root / "ffield.reax.test"
    force_field.write_bytes(b"test force field identity\n")
    return exports, force_field


def _rewrite_evidence(
    dataset: Path, mutation: Callable[[dict[str, np.ndarray]], None]
) -> None:
    payload = dataset / "source-evidence.npz"
    with np.load(payload, allow_pickle=False) as archive:
        arrays = {name: np.array(archive[name], copy=True) for name in archive.files}
    mutation(arrays)
    deterministic_savez(payload, arrays)
    manifest_path = dataset / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["source_evidence"]["payload_sha256"] = sha256_file(payload)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def test_exact_conversion_keeps_standard_payload_and_separate_evidence(tmp_path: Path) -> None:
    exports, force_field = _make_source(tmp_path / "source")
    output = tmp_path / "dataset"
    summary = convert_qeq_exports(
        [exports],
        output,
        dataset_id="two-atom-exact-test",
        type_mapping={1: 1, 2: 6},
        force_field=force_field,
    )

    trajectory = load_chemistry_trajectory(output)
    evidence = load_source_evidence(output)
    assert summary["frame_count"] == 2
    assert np.array_equal(trajectory.frames[0].atom_ids, np.array([1, 2]))
    assert np.array_equal(trajectory.frames[0].atomic_numbers, np.array([1, 6]))
    expected_h = np.array([[10.5, 1.5], [1.5, 12.0]])
    assert np.array_equal(trajectory.frames[0].problem.hessian, expected_h)

    with np.load(output / "arrays.npz", allow_pickle=False) as standard:
        assert set(standard.files) == REQUIRED_ARRAYS | {"cell", "pbc"}
        assert "matvecs_s" not in standard.files
        assert "source_t_start_raw" not in standard.files
        assert np.array_equal(standard["electronegativity"], [[4.0, 8.0]] * 2)
    assert set(evidence.arrays) == EVIDENCE_ARRAYS
    assert np.array_equal(
        evidence.arrays["wafer_t_start"], -evidence.arrays["source_t_start_raw"]
    )
    assert np.array_equal(
        evidence.arrays["wafer_t_final"], -evidence.arrays["source_t_final_raw"]
    )
    assert np.array_equal(
        evidence.arrays["wafer_lambda"], -evidence.arrays["source_u"]
    )
    assert np.array_equal(evidence.arrays["cg_updates_s"], [2, 2])
    assert np.array_equal(evidence.arrays["edge_offsets"], [0, 3, 6])

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["source_evidence"]["schema_version"] == 1
    assert manifest["source_timestep_stride"] == 1
    assert manifest["source"]["input"]["fresh_predictor_history"] is True
    assert manifest["source_evidence"]["validation_summary"]["frame_count"] == 2
    assert manifest["source_evidence"]["t_sign_convention"][
        "wafer_kkt_multiplier"
    ] == "lambda = -u"

    audit = validate_source_evidence_against_trajectory(trajectory, evidence)
    assert audit.max_charge_reconstruction_error < 1e-14
    assert all(not array.flags.writeable for array in evidence.arrays.values())


def test_conversion_is_byte_deterministic(tmp_path: Path) -> None:
    source_a, force_a = _make_source(tmp_path / "a")
    source_b, force_b = _make_source(tmp_path / "b")
    output_a = tmp_path / "dataset-a"
    output_b = tmp_path / "dataset-b"
    kwargs = {
        "dataset_id": "deterministic-test",
        "type_mapping": {1: 1, 2: 6},
    }
    convert_qeq_exports([source_a], output_a, force_field=force_a, **kwargs)
    convert_qeq_exports([source_b], output_b, force_field=force_b, **kwargs)
    for name in ("manifest.json", "arrays.npz", "source-evidence.npz"):
        assert (output_a / name).read_bytes() == (output_b / name).read_bytes()


def test_type_mapping_is_explicit_exact_and_supports_official_cho() -> None:
    assert parse_type_mapping(["1:H", "2:C", "3:O"]) == {1: 1, 2: 6, 3: 8}
    with pytest.raises(ValueError, match="explicit"):
        parse_type_mapping([])
    with pytest.raises(ValueError, match="duplicate"):
        parse_type_mapping(["1:H", "1:C"])


def test_conversion_rejects_missing_type_and_source_nonconvergence(tmp_path: Path) -> None:
    exports, force_field = _make_source(tmp_path / "mapped")
    with pytest.raises(ValueError, match="cover exactly"):
        convert_qeq_exports(
            [exports],
            tmp_path / "missing-map",
            dataset_id="bad-map",
            type_mapping={1: 1},
            force_field=force_field,
        )

    failed_exports, failed_force = _make_source(
        tmp_path / "unconverged", matvecs=200
    )
    with pytest.raises(ValueError, match="non-convergence"):
        convert_qeq_exports(
            [failed_exports],
            tmp_path / "failed-cg",
            dataset_id="failed-cg",
            type_mapping={1: 1, 2: 6},
            force_field=failed_force,
        )


def test_conversion_rejects_broken_predictor_and_parameter_sequence(
    tmp_path: Path,
) -> None:
    exports, force_field = _make_source(tmp_path / "predictor")
    frame = exports / "frame_1.wqeq"
    lines = frame.read_text(encoding="utf-8").splitlines()
    header = lines.index(
        "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
    )
    fields = lines[header + 1].split()
    fields[10] = repr(float(fields[10]) + 1e-6)
    lines[header + 1] = " ".join(fields)
    frame.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="s predictor recurrence"):
        convert_qeq_exports(
            [exports],
            tmp_path / "bad-predictor",
            dataset_id="bad-predictor",
            type_mapping={1: 1, 2: 6},
            force_field=force_field,
        )

    exports, force_field = _make_source(tmp_path / "parameters")
    frame = exports / "frame_1.wqeq"
    lines = frame.read_text(encoding="utf-8").splitlines()
    header = lines.index(
        "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
    )
    fields = lines[header + 1].split()
    fields[2] = repr(float(fields[2]) + 0.25)
    fields[8] = repr(-float(fields[2]))
    lines[header + 1] = " ".join(fields)
    frame.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="parameters change across frames"):
        convert_qeq_exports(
            [exports],
            tmp_path / "bad-parameters",
            dataset_id="bad-parameters",
            type_mapping={1: 1, 2: 6},
            force_field=force_field,
        )


def test_explicit_source_timestep_stride_preserves_cadence_semantics(
    tmp_path: Path,
) -> None:
    root = tmp_path / "stride"
    exports = root / "exports"
    exports.mkdir(parents=True)
    _write_frame(exports / "frame_0.wqeq", 0)
    _write_frame(exports / "frame_10.wqeq", 10)
    force_field = root / "ffield"
    force_field.write_text("fixture\n", encoding="utf-8")
    output = tmp_path / "stride-dataset"
    convert_qeq_exports(
        [exports],
        output,
        dataset_id="stride-test",
        type_mapping={1: 1, 2: 6},
        force_field=force_field,
    )
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["frames_consecutive"] is True
    assert manifest["source_timestep_stride"] == 10
    assert manifest["source"]["input"]["source_timestep_stride"] == 10


def test_evidence_crosslink_rejects_semantic_payload_mismatch(tmp_path: Path) -> None:
    exports, force_field = _make_source(tmp_path / "source")
    output = tmp_path / "dataset"
    convert_qeq_exports(
        [exports],
        output,
        dataset_id="crosslink-test",
        type_mapping={1: 1, 2: 6},
        force_field=force_field,
    )

    def corrupt_chi(arrays: dict[str, np.ndarray]) -> None:
        arrays["source_chi"][0, 0] += 0.25
        arrays["source_b_s"][0, 0] = -arrays["source_chi"][0, 0]

    _rewrite_evidence(output, corrupt_chi)
    trajectory = load_chemistry_trajectory(output)
    evidence = load_source_evidence(output)
    with pytest.raises(ValueError, match="electronegativity differs"):
        validate_source_evidence_against_trajectory(trajectory, evidence)


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (
            lambda arrays: arrays["solver_tolerance"].__setitem__(0, -1.0),
            "solver tolerance",
        ),
        (
            lambda arrays: (
                arrays["source_u"].__setitem__(0, arrays["source_u"][0] + 1.0),
                arrays["wafer_lambda"].__setitem__(
                    0, -arrays["source_u"][0]
                ),
            ),
            "source_u=sum",
        ),
        (
            lambda arrays: arrays["edge_tag_i"].__setitem__(0, 999),
            "unknown atom tag",
        ),
    ],
)
def test_evidence_loader_rejects_corrupt_ranges_and_relations(
    tmp_path: Path,
    mutation: Callable[[dict[str, np.ndarray]], None],
    message: str,
) -> None:
    exports, force_field = _make_source(tmp_path / "source")
    output = tmp_path / "dataset"
    convert_qeq_exports(
        [exports],
        output,
        dataset_id="evidence-corruption-test",
        type_mapping={1: 1, 2: 6},
        force_field=force_field,
    )
    _rewrite_evidence(output, mutation)
    with pytest.raises(ValueError, match=message):
        load_source_evidence(output)


def test_evidence_payload_rejects_parent_escape_and_symlink_escape(
    tmp_path: Path,
) -> None:
    exports, force_field = _make_source(tmp_path / "source")
    output = tmp_path / "dataset"
    convert_qeq_exports(
        [exports],
        output,
        dataset_id="path-safety-test",
        type_mapping={1: 1, 2: 6},
        force_field=force_field,
    )
    outside = tmp_path / "outside.npz"
    outside.write_bytes((output / "source-evidence.npz").read_bytes())
    manifest_path = output / "manifest.json"
    original = json.loads(manifest_path.read_text(encoding="utf-8"))
    escaped = json.loads(json.dumps(original))
    escaped["source_evidence"]["payload"] = "../outside.npz"
    manifest_path.write_text(json.dumps(escaped), encoding="utf-8")
    with pytest.raises(ValueError, match="escapes"):
        load_source_evidence(output)

    link = output / "linked-evidence.npz"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("symlink creation is unavailable on this Windows configuration")
    linked = json.loads(json.dumps(original))
    linked["source_evidence"]["payload"] = link.name
    manifest_path.write_text(json.dumps(linked), encoding="utf-8")
    with pytest.raises(ValueError, match="escapes"):
        load_source_evidence(output)
