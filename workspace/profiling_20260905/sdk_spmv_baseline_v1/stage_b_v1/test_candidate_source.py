"""Reversible exact-source candidate tests. No files are generated on disk."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch
import candidate_source as source


class CandidateTests(unittest.TestCase):
    def test_exactly_one_file_changed_in_full_source_set(self):
        result = source.generate_candidate()
        self.assertEqual(len(result["sources"]), 11)
        self.assertEqual(result["manifest"]["changed_files"], [source.PE_PATH])
        self.assertEqual(result["manifest"]["replacement_count"], 2)
        self.assertIn("not unmodified official SDK", result["manifest"]["identity"])
        for name, data in result["sources"].items():
            old = (source.STAGE_A / "vendor-v1" / name).read_bytes()
            if name == source.PE_PATH:
                self.assertNotEqual(data, old)
            else:
                self.assertEqual(data, old)

    def test_reversible_change_and_numerical_body_preserved(self):
        original = (source.STAGE_A / "vendor-v1" / source.PE_PATH).read_bytes()
        generated = source.patch_pe(original).decode("utf-8")
        restored = generated.replace(source.NEW_LOOP, source.OLD_LOOP).replace(source.NEW_INIT, source.OLD_INIT)
        self.assertEqual(restored.encode("utf-8"), original)
        old = original.decode("utf-8")
        start = "        var local_col_idx = (mat_col_idx_buf.*)[i]; // local col idx"
        end = "} // compute_north_fn()"
        self.assertEqual(old[old.index(start):old.index(end)], generated[generated.index(start):generated.index(end)])

    def test_deterministic_generation(self):
        self.assertEqual(source.generate_candidate(), source.generate_candidate())

    def test_bad_source_pin_rejected(self):
        with self.assertRaisesRegex(ValueError, "source pin"):
            source.patch_pe(b"bad")

    def test_replacement_missing_or_duplicate_rejected(self):
        original = (source.STAGE_A / "vendor-v1" / source.PE_PATH).read_bytes()
        for data in (original.replace(source.OLD_INIT.encode(), b"missing"),
                     original + source.OLD_LOOP.encode()):
            with self.subTest(bytes=len(data)), patch.object(source, "SOURCE_SHA256", hashlib.sha256(data).hexdigest()):
                with self.assertRaisesRegex(ValueError, "occurrence"):
                    source.patch_pe(data)

    def test_candidate_not_accepted_as_original(self):
        original = (source.STAGE_A / "vendor-v1" / source.PE_PATH).read_bytes()
        with self.assertRaisesRegex(ValueError, "source pin"):
            source.patch_pe(source.patch_pe(original))

    def test_loader_change_rejected(self):
        original_read = Path.read_bytes
        def changed(path):
            value = original_read(path)
            return value + b" " if path == source.STAGE_A / "upstream.py" else value
        with patch.object(Path, "read_bytes", changed), self.assertRaisesRegex(ValueError, "loader pin"):
            source.generate_candidate()


if __name__ == "__main__":
    unittest.main()
