"""Offline source-transform checks; no compiler or scientific execution."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

import build_candidates as build


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources, cls.package_hash = build.read_frozen_sources()
        cls.files, cls.ledger = build.build_artifacts(cls.sources)

    def test_frozen_package_identity(self):
        build.validate_frozen_bytes(self.sources)
        self.assertEqual(len(self.package_hash), 64)

    def test_source_drift_rejected(self):
        altered = dict(self.sources)
        altered["pe_m3_pcg_full_solve.csl"] += b"\n"
        with self.assertRaisesRegex(ValueError, "identity differs"):
            build.build_artifacts(altered)

    def test_exact_minimal_variants(self):
        vector = self.files["pe_m3_pcg_full_solve_vector210.csl"].decode()
        allbuffers = self.files["pe_m3_pcg_full_solve_allbuffers.csl"].decode()
        self.assertEqual(vector.count(build.VECTOR_MOVE), 2)
        self.assertEqual(allbuffers.count(build.VECTOR_MOVE), 2)
        self.assertEqual(vector.count(build.COLLECTIVE_LOOP), 1)
        self.assertEqual(vector.count(build.COLLECTIVE_MOVE), 0)
        self.assertEqual(allbuffers.count(build.COLLECTIVE_LOOP), 0)
        self.assertEqual(allbuffers.count(build.COLLECTIVE_MOVE), 1)
        restored = allbuffers.replace(build.COLLECTIVE_DSD, "").replace(build.COLLECTIVE_MOVE, build.COLLECTIVE_LOOP)
        self.assertEqual(restored, vector)

    def test_exact_source_reversibility(self):
        for variant in build.VARIANTS:
            pe_ops, layout_ops = build.candidate_operations(variant)
            build.reverse_and_check(self.files[f"pe_m3_pcg_full_solve_{variant}.csl"].decode(),
                                    self.sources["pe_m3_pcg_full_solve.csl"].decode(), pe_ops)
            build.reverse_and_check(self.files[f"layout_m3_pcg_full_solve_{variant}.csl"].decode(),
                                    self.sources["layout_m3_pcg_full_solve.csl"].decode(), layout_ops)

    def test_unrelated_math_change_rejected(self):
        original = self.sources["pe_m3_pcg_full_solve.csl"].decode()
        candidate = self.files["pe_m3_pcg_full_solve_vector210.csl"].decode().replace(
            "product_s += value * vector[column];", "product_s -= value * vector[column];")
        with self.assertRaisesRegex(ValueError, "unrelated source change"):
            build.reverse_and_check(candidate, original, build.candidate_operations("vector210")[0])

    def test_duplicate_or_missing_anchors_rejected(self):
        operation = build.Replacement("unique", "old", "new", 1)
        for source in ("old old", "absent"):
            with self.assertRaisesRegex(ValueError, "source anchor count"):
                operation.apply(source)

    def test_preexisting_replacement_rejected(self):
        operation = build.Replacement("unique", "old", "new", 1)
        with self.assertRaisesRegex(ValueError, "already present"):
            operation.apply("old and new")

    def test_reversal_anchor_tampering_rejected(self):
        operation = build.Replacement("unique", "old", "new", 1)
        with self.assertRaisesRegex(ValueError, "reverse anchor count"):
            operation.undo("new new")

    def test_unchanged_interfaces_and_no_profiling(self):
        signature = build.semantic_signatures(self.sources["pe_m3_pcg_full_solve.csl"].decode())
        for variant in build.VARIANTS:
            pe = self.files[f"pe_m3_pcg_full_solve_{variant}.csl"].decode()
            layout = self.files[f"layout_m3_pcg_full_solve_{variant}.csl"].decode()
            self.assertEqual(build.semantic_signatures(pe), signature)
            self.assertNotIn("ENABLE_PROFILE", pe)
            self.assertNotIn("profile_events", pe)
            self.assertEqual(layout.count(f'"pe_m3_pcg_full_solve_{variant}.csl"'), 1)

    def test_deterministic_bytes_and_patch(self):
        files2, ledger2 = build.build_artifacts(self.sources)
        self.assertEqual(self.files, files2)
        self.assertEqual(self.ledger, ledger2)
        for variant in build.VARIANTS:
            patch = self.files[f"{variant}.patch"].decode()
            self.assertIn("--- a/pe_m3_pcg_full_solve.csl", patch)
            self.assertIn("--- a/layout_m3_pcg_full_solve.csl", patch)
            self.assertIn(build.VECTOR_MOVE, patch)

    def test_exclusive_output_and_manifest_hashes(self):
        # The disposable path is explicitly contained under this new task folder.
        with tempfile.TemporaryDirectory(prefix="offline-test-", dir=build.HERE) as name:
            temp = Path(name).resolve()
            self.assertEqual(temp.parent, build.HERE.resolve())
            output = temp / "generated"
            build.generate(output)
            manifest = json.loads((output / "manifest.json").read_text())
            before = {path.name: path.read_bytes() for path in output.iterdir()}
            for filename, identity in manifest["generated_files"].items():
                data = (output / filename).read_bytes()
                self.assertEqual(len(data), identity["bytes"])
                self.assertEqual(build.digest(data), identity["sha256"])
            with self.assertRaises(FileExistsError):
                build.generate(output)
            self.assertEqual(before, {path.name: path.read_bytes() for path in output.iterdir()})


if __name__ == "__main__":
    unittest.main(verbosity=2)
