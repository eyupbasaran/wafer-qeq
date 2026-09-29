"""Offline tests. Public sources are read-only; no SDK/compiler/network calls."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

import fetch_upstream
import upstream

ROOT = Path(__file__).resolve().parent / "vendor-v1"


class UpstreamTests(unittest.TestCase):
    def test_authenticated_exact_inventory(self):
        sources = upstream.authenticate(ROOT)
        self.assertEqual(set(sources), set(fetch_upstream.SOURCE_FILES))
        self.assertEqual(fetch_upstream.COMMIT, upstream.COMMIT)

    def test_six_functions_and_no_sdk_namespace(self):
        api = upstream.load_upstream(ROOT)
        self.assertEqual(set(api), {"preprocess", "memory_per_pe", "dist_x_to_hwl",
                                   "unpad_3d_to_1d", "hwl_to_oned_colmajor",
                                   "oned_to_hwl_colmajor"})
        for function in api.values():
            self.assertNotIn("SdkRuntime", function.__globals__)
            self.assertNotIn("main", function.__globals__)
            self.assertNotIn("csl_compile_core", function.__globals__)
            self.assertNotIn("__name__", function.__globals__)

    def test_manifest_tamper_rejected_before_ast(self):
        original = Path.read_bytes
        def changed(path):
            data = original(path)
            return data + b" " if path.name == "SOURCE_MANIFEST.json" else data
        with patch.object(Path, "read_bytes", changed), patch.object(upstream.ast, "parse") as parse:
            with self.assertRaisesRegex(ValueError, "manifest digest"):
                upstream.load_upstream(ROOT)
            parse.assert_not_called()

    def test_every_source_tamper_rejected(self):
        original = Path.read_bytes
        for name in upstream.SOURCE_FILES:
            with self.subTest(source=name):
                target = ROOT / name
                def changed(path):
                    data = original(path)
                    return data + b" " if path == target else data
                with patch.object(Path, "read_bytes", changed):
                    with self.assertRaisesRegex(ValueError, "source digest"):
                        upstream.load_upstream(ROOT)

    def test_extra_source_inventory_rejected(self):
        original = list(ROOT.rglob("*"))
        with tempfile.TemporaryDirectory() as directory:
            extra = Path(directory) / "foreign.py"
            with extra.open("xb") as handle:
                handle.write(b"raise RuntimeError('must never execute')")
            # Supply the extra path inside the inventory relative-name operation.
            with patch.object(Path, "rglob", return_value=original + [extra]):
                with self.assertRaises(ValueError):
                    upstream.load_upstream(ROOT)

    def test_float_bits_and_wire_order(self):
        api = upstream.load_upstream(ROOT)
        values = np.arange(105, dtype=np.float32)
        values[0], values[1] = np.float32(0), np.float32(-0.0)
        tensor = api["dist_x_to_hwl"](105, values, 1, 15, 7)
        expected = values.reshape(15, 7).T[:, :, None]
        np.testing.assert_array_equal(tensor.view(np.uint32), expected.view(np.uint32))
        wire = api["hwl_to_oned_colmajor"](7, 15, 1, tensor, np.float32)
        np.testing.assert_array_equal(wire.view(np.uint32), values.view(np.uint32))
        restored = api["oned_to_hwl_colmajor"](7, 15, 1, wire, np.float32)
        np.testing.assert_array_equal(restored.view(np.uint32), tensor.view(np.uint32))
        output = values.reshape(7, 15, 1)
        recovered = api["unpad_3d_to_1d"](105, output)
        np.testing.assert_array_equal(recovered.view(np.uint32), values.view(np.uint32))

    def test_uint16_staging_roundtrip(self):
        api = upstream.load_upstream(ROOT)
        tensor = np.array([0, 1, 32768, 65535, 123, 456], dtype=np.uint16).reshape(2, 3, 1)
        wire = api["hwl_to_oned_colmajor"](2, 3, 1, tensor, np.uint32)
        self.assertEqual(wire.dtype, np.uint32)
        np.testing.assert_array_equal(wire, tensor.flatten(order="F").astype(np.uint32))
        output = api["oned_to_hwl_colmajor"](2, 3, 1, wire, np.uint16)
        np.testing.assert_array_equal(output, tensor)

    def test_memory_formula(self):
        function = upstream.load_upstream(ROOT)["memory_per_pe"]
        self.assertEqual(int(function(80, 7, 15, 1, 1)), 6*80 + 6*7 + 20 + 26*15 + 4)

    def test_preprocess_preserves_structural_signed_zero(self):
        function = upstream.load_upstream(ROOT)["preprocess"]
        # Sorted diagonal CSC and CSR, with explicitly stored +0 and -0.
        values = np.array([0.0, -0.0, 2.0, 3.0], dtype=np.float32)
        ptr = np.arange(5, dtype=np.int32)
        indices = np.arange(4, dtype=np.int32)
        info = function(4, 4, 4, 1, 4, ptr, indices, ptr, indices, values)
        self.assertEqual(int(info["local_nnz"].sum()), 4)
        np.testing.assert_array_equal(info["mat_vals_buf"].reshape(4).view(np.uint32),
                                      values.view(np.uint32))

    def test_download_refuses_existing_directory_before_network(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(fetch_upstream.urllib.request, "urlopen") as network:
            with self.assertRaises(FileExistsError):
                fetch_upstream.fetch(Path(directory))
            network.assert_not_called()


if __name__ == "__main__":
    unittest.main()
