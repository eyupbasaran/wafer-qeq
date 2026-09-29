from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import m1_reference as M1  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402
import run_m1 as DRIVER  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def prepared():
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


def test_frame_zero_starts_are_exact_zero_and_not_m0_vectors(prepared) -> None:
    initial, rhs = M1.frame0_initial_and_rhs(prepared)
    np.testing.assert_array_equal(initial, np.zeros((105, 2), dtype=np.float32))
    assert np.any(prepared.p_local.reshape(105, 2) != initial)
    np.testing.assert_array_equal(rhs[:, 1], np.ones(105, dtype=np.float32))


def test_one_update_matches_ordered_scalar_and_vector_anchors(prepared) -> None:
    result = M1.one_update_ordered_f32(prepared)
    expected = np.asarray(
        [
            255.94638061523438,
            6.9310622215271,
            1397.2861328125,
            42.4516716003418,
            0.18317392468452454,
            0.16326947510242462,
            786.7572021484375,
            10.601678848266602,
            47.23807144165039,
            0.6367943286895752,
            0.18456237018108368,
            0.09187543392181396,
        ],
        dtype=np.float64,
    )
    np.testing.assert_allclose(result.diagnostics, expected, rtol=1.0e-6, atol=2.0e-4)
    vector_maxima = np.concatenate(
        (
            np.max(np.abs(result.x), axis=0),
            np.max(np.abs(result.residual), axis=0),
            np.max(np.abs(result.p_next), axis=0),
        )
    )
    np.testing.assert_allclose(
        vector_maxima,
        np.asarray(
            [
                0.08650936186313629,
                0.011662106029689312,
                6.056941032409668,
                0.7436189651489258,
                0.4237029552459717,
                0.04642202705144882,
            ]
        ),
        rtol=1.0e-6,
        atol=2.0e-7,
    )


def test_publication_and_strict_profiles_pass_all_scientific_gates(prepared) -> None:
    publication = M1.solve_ordered_f32(
        prepared, rtol=1.0e-5, atol=1.0e-7, max_iterations=128, replace_interval=8
    )
    strict = M1.solve_ordered_f32(
        prepared, rtol=1.0e-6, atol=1.0e-7, max_iterations=512, replace_interval=8
    )
    assert publication.iterations == (41, 43)
    assert publication.synchronized_iterations == 43
    assert publication.replacement_counts == (6, 7)
    assert strict.iterations == (54, 54)
    assert strict.replacement_counts == (7, 7)
    for result in (publication, strict):
        assert np.all(np.asarray(result.fresh_residual2) <= result.threshold2)
        report = M1.validate_candidate(
            prepared, result.charges, result.lagrange_multiplier
        )
        assert report.scaled_kkt_backward_error <= 5.0e-6
        assert report.neutrality_error <= 2.0e-5


def test_threshold_and_gamma_n_denominator_guard_are_explicit_f32(prepared) -> None:
    result = M1.solve_ordered_f32(
        prepared, rtol=1.0e-5, atol=1.0e-7, max_iterations=128, replace_interval=8
    )
    for column in range(2):
        rhs_norm = np.float32(np.sqrt(np.float32(result.rhs_norm2[column])))
        threshold = np.float32(
            np.float32(1.0e-7) + np.float32(np.float32(1.0e-5) * rhs_norm)
        )
        assert result.metrics[7 + column] == np.float32(threshold * threshold)
    unit_roundoff = np.float32(2.0**-24)
    gamma_n = np.float32(
        np.float32(np.float32(105) * unit_roundoff)
        / np.float32(1.0 - np.float32(np.float32(105) * unit_roundoff))
    )
    expected_guard = np.float32(
        np.float32(8.0) * np.float32(gamma_n * result.metrics[11])
    )
    assert result.metrics[13] == expected_guard


def test_reference_fails_closed_on_bad_input_and_iteration_exhaustion(prepared) -> None:
    bad_diag = prepared.diag.copy()
    bad_diag[0, 0, 0] = np.float32(0.0)
    with pytest.raises(M1.M1ReferenceError, match="diagonal"):
        M1.solve_ordered_f32(replace(prepared, diag=bad_diag))
    with pytest.raises(M1.M1ReferenceError, match="maximum iterations"):
        M1.solve_ordered_f32(
            prepared,
            rtol=1.0e-5,
            atol=1.0e-7,
            max_iterations=1,
            replace_interval=8,
        )


def test_driver_and_documented_abi_require_diagnostic_before_full(prepared) -> None:
    abi = (EXPERIMENT / "M1_ABI.md").read_text(encoding="utf-8")
    driver = (EXPERIMENT / "run_m1.py").read_text(encoding="utf-8")
    for symbol in (
        "r_local",
        "p_local",
        "ap_local",
        "diagnostics",
        "metrics",
        "stats",
        "status",
    ):
        assert f"`{symbol}`" in abi
        assert f'"{symbol}"' in driver
    assert "one_update()" in abi
    assert 'default="one-update"' in driver

    status = np.zeros((7, 15, 4), dtype=np.uint32)
    status[:, :, 0] = 1
    status[:, :, 1] = np.arange(105, dtype=np.uint32).reshape(7, 15)
    status[:, :, 2] = prepared.row_length[:, :, 0]
    status[:, :, 3] = 9
    stats = np.broadcast_to(
        np.asarray([1, 1, 1, 7, 7, 5, 0, 0], dtype=np.uint32), (7, 15, 8)
    ).copy()
    DRIVER._validate_device_statuses(  # pylint: disable=protected-access
        prepared, status, stats, expected_completion=1
    )
    status[:, :, 0] = 2
    with pytest.raises(AssertionError):
        DRIVER._validate_device_statuses(  # pylint: disable=protected-access
            prepared, status, stats, expected_completion=1
        )
