# SPDX-License-Identifier: GPL-2.0-only

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
MODULE_PATH = TOOLS / "validate_trajectory.py"
SPEC = importlib.util.spec_from_file_location("validate_trajectory", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def _render_trajectory(directory: Path, count: int = 16) -> None:
    """Create valid stateful frames from the two-site algebraic fixture."""

    template = (ROOT / "tests" / "fixtures" / "two_atom.wqeq").read_text(
        encoding="utf-8"
    ).splitlines()
    atoms_header = template.index(
        "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
    )
    n_atoms = 2
    base_atom_fields = [
        template[atoms_header + 1 + index].split() for index in range(n_atoms)
    ]
    history_s = [[0.0, 0.0, 0.0, 0.0] for _ in range(n_atoms)]
    history_t = [[0.0, 0.0, 0.0, 0.0] for _ in range(n_atoms)]

    for timestep in range(count):
        lines = list(template)
        lines[lines.index(next(line for line in lines if line.startswith("timestep ")))] = (
            f"timestep {timestep}"
        )
        lines[lines.index(next(line for line in lines if line.startswith("matvecs_s ")))] = (
            f"matvecs_s {timestep + 2}"
        )
        lines[lines.index(next(line for line in lines if line.startswith("matvecs_t ")))] = (
            "matvecs_t 3"
        )
        for atom_index, original in enumerate(base_atom_fields):
            fields = list(original)
            hs = history_s[atom_index]
            ht = history_t[atom_index]
            fields[10] = repr(4.0 * (hs[0] + hs[2]) - (6.0 * hs[1] + hs[3]))
            fields[11] = repr(ht[2] + 3.0 * (ht[0] - ht[1]))
            lines[atoms_header + 1 + atom_index] = " ".join(fields)
            final_s = float(fields[12])
            final_t = float(fields[13])
            history_s[atom_index] = [final_s, *hs[:3]]
            history_t[atom_index] = [final_t, *ht[:3]]

        # Deliberately use non-zero-padded names: load_frames() must sort by
        # numeric metadata, not by lexicographic filename order.
        (directory / f"frame_{timestep}.wqeq").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )


def _replace_line(path: Path, prefix: str, replacement: str) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    index = next(index for index, line in enumerate(lines) if line.startswith(prefix))
    lines[index] = replacement
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class TrajectoryTests(unittest.TestCase):
    def test_default_0_through_15_trajectory_and_counts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _render_trajectory(directory)
            result = MODULE.validate_trajectory(
                directory,
                charge_tolerance=1.0e-14,
                kkt_tolerance=1.0e-14,
                predictor_absolute_tolerance=0.0,
                predictor_relative_tolerance=0.0,
            )

        self.assertEqual([frame.timestep for frame in result.frames], list(range(16)))
        self.assertEqual(result.aggregate["n_frames"], 16)
        self.assertEqual(result.aggregate["matvecs_s_total"], 152)
        self.assertEqual(result.aggregate["updates_s_total"], 136)
        self.assertEqual(result.aggregate["matvecs_t_total"], 48)
        self.assertEqual(result.aggregate["updates_t_total"], 32)
        self.assertEqual(result.aggregate["max_native_s_predictor_abs_error"], 0.0)
        self.assertEqual(result.aggregate["max_native_t_predictor_abs_error"], 0.0)
        self.assertAlmostEqual(result.aggregate["minimum_eigenvalue_estimate"], 9.0)
        self.assertGreater(result.aggregate["minimum_cholesky_pivot"], 0.0)

    def test_inferred_range_still_requires_contiguous_steps(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _render_trajectory(directory, count=5)
            result = MODULE.validate_trajectory(
                directory, expected_start=None, expected_count=None
            )
            self.assertEqual(result.aggregate["timestep_end"], 4)
            (directory / "frame_2.wqeq").unlink()
            with self.assertRaisesRegex(ValueError, "not contiguous"):
                MODULE.validate_trajectory(
                    directory, expected_start=None, expected_count=None
                )

    def test_predictor_mismatch_and_nonzero_first_start_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _render_trajectory(directory, count=5)
            frame = directory / "frame_3.wqeq"
            lines = frame.read_text(encoding="utf-8").splitlines()
            header = lines.index(
                "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
            )
            fields = lines[header + 1].split()
            fields[10] = repr(float(fields[10]) + 1.0e-4)
            lines[header + 1] = " ".join(fields)
            frame.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "native s predictor mismatch"):
                MODULE.validate_trajectory(
                    directory, expected_start=None, expected_count=None
                )

        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _render_trajectory(directory, count=2)
            frame = directory / "frame_0.wqeq"
            lines = frame.read_text(encoding="utf-8").splitlines()
            header = lines.index(
                "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
            )
            fields = lines[header + 1].split()
            fields[11] = "1e-30"
            lines[header + 1] = " ".join(fields)
            frame.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must be exactly zero"):
                MODULE.validate_trajectory(
                    directory, expected_start=None, expected_count=None
                )

    def test_cell_tags_and_cg_cap_are_checked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _render_trajectory(directory, count=3)
            _replace_line(directory / "frame_1.wqeq", "cell_a ", "cell_a 21 0 0")
            with self.assertRaisesRegex(ValueError, "cell or PBC changed"):
                MODULE.validate_trajectory(
                    directory, expected_start=None, expected_count=None
                )

        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _render_trajectory(directory, count=3)
            frame = directory / "frame_1.wqeq"
            lines = frame.read_text(encoding="utf-8").splitlines()
            header = lines.index(
                "atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge"
            )
            fields = lines[header + 1].split()
            fields[1] = "2"
            lines[header + 1] = " ".join(fields)
            frame.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "atom tags/types changed"):
                MODULE.validate_trajectory(
                    directory, expected_start=None, expected_count=None
                )

        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _render_trajectory(directory, count=1)
            _replace_line(
                directory / "frame_0.wqeq", "matvecs_s ", "matvecs_s 200"
            )
            with self.assertRaisesRegex(ValueError, "did not converge"):
                MODULE.validate_trajectory(
                    directory, expected_start=None, expected_count=None
                )


if __name__ == "__main__":
    unittest.main()
