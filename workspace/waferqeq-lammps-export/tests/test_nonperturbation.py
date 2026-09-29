# SPDX-License-Identifier: GPL-2.0-only

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "run_nonperturbation_regression.py"
SPEC = importlib.util.spec_from_file_location("run_nonperturbation_regression", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def dump_text(second_charge: str = "-0.25", ids: tuple[int, int] = (1, 2)) -> str:
    charges = {1: "0.25", 2: second_charge}
    rows = "\n".join(f"{atom_id} {charges[atom_id]}" for atom_id in ids)
    return f"""ITEM: TIMESTEP
0
ITEM: NUMBER OF ATOMS
2
ITEM: BOX BOUNDS pp pp pp
0 10
0 10
0 10
ITEM: ATOMS id q
{rows}
ITEM: TIMESTEP
1
ITEM: NUMBER OF ATOMS
2
ITEM: BOX BOUNDS pp pp pp
0 10
0 10
0 10
ITEM: ATOMS id q
{rows}
"""


class NonPerturbationTests(unittest.TestCase):
    def test_exact_dump_comparison(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / "base.dump"
            export = Path(directory) / "export.dump"
            base.write_text(dump_text(), encoding="ascii")
            export.write_text(dump_text(), encoding="ascii")
            result = MODULE.compare_charge_dumps(base, export)
        self.assertTrue(result["byte_identical"])
        self.assertTrue(result["numeric_exact"])
        self.assertEqual(result["frames"], 2)
        self.assertEqual(result["charge_values_compared"], 4)
        self.assertEqual(result["max_abs_charge_difference"], 0.0)

    def test_difference_is_quantified(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / "base.dump"
            export = Path(directory) / "export.dump"
            base.write_text(dump_text(), encoding="ascii")
            export.write_text(dump_text("-0.249999999999999"), encoding="ascii")
            result = MODULE.compare_charge_dumps(base, export)
        self.assertFalse(result["byte_identical"])
        self.assertFalse(result["numeric_exact"])
        self.assertGreater(result["max_abs_charge_difference"], 0.0)
        self.assertEqual(result["textual_charge_mismatches"], 2)
        self.assertEqual(result["first_textual_mismatch"]["atom_id"], 2)

    def test_unsorted_atom_ids_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unsorted.dump"
            path.write_text(dump_text(ids=(2, 1)), encoding="ascii")
            with self.assertRaisesRegex(ValueError, "strictly sorted"):
                MODULE.parse_charge_dump(path)

    def test_lammps_variable_paths_reject_whitespace(self) -> None:
        with self.assertRaisesRegex(ValueError, "must not contain whitespace"):
            MODULE.require_lammps_safe_paths((Path("safe"), Path("not safe")))

    def test_input_is_shared_max_digits10_contract(self) -> None:
        input_text = (
            ROOT / "experiments" / "002_nonperturbation" / "in.compare"
        ).read_text(encoding="utf-8")
        self.assertIn("${qeq_style}", input_text)
        # This pinned LAMMPS parser does not expand ${...} inside a quoted
        # read_data token. The harness therefore requires paths without
        # whitespace and leaves the variable expression unquoted.
        self.assertIn("read_data       ${cho_dir}/data.CHO", input_text)
        self.assertIn('format line "%d %.17g"', input_text)
        self.assertIn("sort id", input_text)
        self.assertIn("20260719", input_text)

    def test_command_changes_style_without_changing_input(self) -> None:
        common = {
            "input_path": Path("shared.in"),
            "cho_dir": Path("CHO"),
            "charge_dump": Path("charges.dump"),
            "log_path": Path("log.lammps"),
        }
        base = MODULE.build_command(Path("base"), qeq_style="qeq/reaxff", **common)
        export = MODULE.build_command(
            Path("export"), qeq_style="qeq/reaxff/export", **common
        )
        self.assertEqual(base[-1], export[-1])
        self.assertEqual(base[base.index("qeq_style") + 1], "qeq/reaxff")
        self.assertEqual(export[export.index("qeq_style") + 1], "qeq/reaxff/export")

    def test_overlay_separation_is_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "base"
            export = root / "export"
            (base / "src" / "REAXFF").mkdir(parents=True)
            (export / "src" / "REAXFF").mkdir(parents=True)
            overlay = export / "src" / "REAXFF" / "fix_qeq_reaxff_export.cpp"
            overlay.write_text("// derived exporter\n", encoding="ascii")
            MODULE.validate_overlay_separation(base, export)
            (base / "src" / "REAXFF" / overlay.name).write_text(
                "// unexpected\n", encoding="ascii"
            )
            with self.assertRaisesRegex(ValueError, "not uninstrumented"):
                MODULE.validate_overlay_separation(base, export)


if __name__ == "__main__":
    unittest.main()
