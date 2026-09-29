# SPDX-License-Identifier: GPL-2.0-only

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "validate_export.py"
SPEC = importlib.util.spec_from_file_location("validate_export", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class ExportTests(unittest.TestCase):
    def test_fixture_is_spd_charge_neutral_and_kkt_consistent(self) -> None:
        export = MODULE.parse_export(ROOT / "tests" / "fixtures" / "two_atom.wqeq")
        metrics = MODULE.validate(export, charge_tolerance=1.0e-14, kkt_tolerance=1.0e-14)
        self.assertEqual(metrics["charge_error"], 0.0)
        self.assertLess(metrics["kkt_stationarity_error"], 1.0e-14)

    def test_unknown_edge_tag_is_rejected(self) -> None:
        export = MODULE.parse_export(ROOT / "tests" / "fixtures" / "two_atom.wqeq")
        broken = MODULE.Export(export.metadata, export.atoms, ((1, 999, 1.0, 0.0, 0.0, 1.0),))
        with self.assertRaisesRegex(ValueError, "unknown atom tag"):
            MODULE.dense_matrix(broken)

    def test_cpp_contract_is_pinned_and_fail_closed(self) -> None:
        source = (ROOT / "src" / "REAXFF" / "fix_qeq_reaxff_export.cpp").read_text(
            encoding="utf-8"
        )
        self.assertIn(MODULE.PINNED_COMMIT, source)
        self.assertIn("comm->nprocs != 1", source)
        self.assertIn("group->count(igroup) != atom->natoms", source)
        self.assertIn("if (matrix_free)", source)
        self.assertIn("if (dual_enabled)", source)
        self.assertIn("if (efield)", source)
        self.assertIn("std::locale::classic()", source)
        self.assertIn("refuses to overwrite", source)
        self.assertLess(
            source.index("FixQEqReaxFF::calculate_Q();"),
            source.index("write_waferqeq_frame();"),
        )


if __name__ == "__main__":
    unittest.main()
