"""Host-only exact source/ABI/resource tests; no compiler or SDK import."""
import copy
import importlib.util
from pathlib import Path
import re
import unittest
from unittest.mock import patch

PATH = Path(__file__).with_name("port_wse3.py")
SPEC = importlib.util.spec_from_file_location("port_wse3", PATH)
port = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(port)


class PortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = port.generate_port()
        cls.sources = cls.result["sources"]
        cls.manifest = cls.result["manifest"]

    def test_exact_inventory_and_bounds_pe_preserved(self):
        self.assertEqual(len(self.sources), 11)
        self.assertEqual(port.sha(self.sources[port.PE]), port.INPUT_SHA256[port.PE])
        self.assertEqual(self.manifest["changed_from_bounds_candidate"], sorted((port.KERNEL, port.LAYOUT)))
        for name, record in self.manifest["files"].items():
            self.assertEqual(port.sha(self.sources[name]), record["sha256"])
            self.assertEqual(len(self.sources[name]), record["bytes"])
            if name not in (port.KERNEL, port.LAYOUT):
                self.assertEqual(record["sha256"], record["bounds_candidate_sha256"])

    def test_reversible_all_16_edits(self):
        self.assertEqual(self.manifest["replacement_count"], 16)
        for name, ledger in self.manifest["edit_ledger"].items():
            restored = port.reverse_edits(self.sources[name], ledger)
            self.assertEqual(port.sha(restored), port.INPUT_SHA256[name])

    def test_deterministic_without_writes(self):
        self.assertEqual(self.result, port.generate_port())

    def test_source_corruption_rejected(self):
        original = port.reverse_edits(self.sources[port.KERNEL], self.manifest["edit_ledger"][port.KERNEL])
        with self.assertRaises(ValueError):
            port.patch_source(port.KERNEL, original + b" ")
        with self.assertRaises(ValueError):
            port.patch_source(port.PE, self.sources[port.PE])

    def test_reverse_tampering_rejected(self):
        ledger = copy.deepcopy(self.manifest["edit_ledger"][port.KERNEL])
        ledger[-1]["offset"] += 1
        with self.assertRaises(ValueError):
            port.reverse_edits(self.sources[port.KERNEL], ledger)
        with self.assertRaises(ValueError):
            port.reverse_edits(self.sources[port.KERNEL] + b" ", self.manifest["edit_ledger"][port.KERNEL])

    def test_generator_pin_rejected(self):
        with patch.object(port, "BOUNDS_GENERATOR_SHA256", "0" * 64):
            with self.assertRaisesRegex(ValueError, "generator pin"):
                port.generate_port()

    def test_queue_and_microthread_disjointness(self):
        kernel = self.sources[port.KERNEL].decode()
        self.assertIn(".input_queues=[4]u16{4, 5, 6, 7}", kernel)
        self.assertIn(".output_queues=[2]u16{2,3}", kernel)
        iq, oq = self.manifest["input_queues"], self.manifest["output_queues"]
        self.assertEqual(len(set(iq)), 4)
        self.assertFalse(set(iq) & {0, 1})
        self.assertFalse(set(iq) & set(oq))
        self.assertFalse(set(oq) & {0})
        self.assertTrue(all(0 <= q < 8 for q in iq + oq))

    def test_allreduce_removed_from_compiled_imports_and_params(self):
        for name in (port.KERNEL, port.LAYOUT):
            text = self.sources[name].decode()
            self.assertNotIn('"allreduce2R1E/', text)
            self.assertNotIn("reduceParams", text)
            self.assertNotIn("time_ref_u16", text)
            self.assertNotIn("f_reference_timestamps", text)
            self.assertNotIn("f_sync", text)
        self.assertIn("allreduce2R1E/pe.csl", " ".join(self.sources))

    def test_numerical_buffers_and_callable_abi(self):
        kernel = self.sources[port.KERNEL].decode()
        layout = self.sources[port.LAYOUT].decode()
        names = ["mat_vals_buf", "x_tx_buf", "y_local_buf", "mat_rows_buf", "mat_col_idx_buf",
                 "mat_col_loc_buf", "mat_col_len_buf", "y_rows_init_buf", "local_nnz",
                 "local_nnz_cols", "local_nnz_rows", "time_buf_u16"]
        self.assertEqual(set(re.findall(r'@export_symbol\(\w+, "([^"]+)"\)', kernel)), set(names))
        exported_names = set(re.findall(r'@export_name\("([^"]+)"', layout))
        functions = {"f_enable_tsc", "f_tic", "f_toc", "f_spmv", "f_memcpy_timestamps"}
        self.assertEqual(exported_names, set(names) | functions)
        self.assertEqual(set(re.findall(r'@export_symbol\((f_\w+)\)', kernel)), functions)
        self.assertIn("spmv_mod.spmv(&x_tx_buf, &y_local_buf);", kernel)

    def test_task_and_color_ids_unchanged_outside_removed_module(self):
        layout = self.sources[port.LAYOUT].decode()
        self.assertEqual([int(v) for v in re.findall(r'@get_local_task_id\((\d+)\)', layout)],
                         list(range(10, 21)) + [24, 25, 26])
        self.assertEqual([int(v) for v in re.findall(r'@get_color\((\d+)\)', layout)], list(range(1, 7)))

    def test_identity_is_derived_and_unexecuted(self):
        self.assertIn("not unmodified official SDK", self.manifest["identity"])
        self.assertFalse(self.manifest["compiler_executed"])
        self.assertFalse(self.manifest["device_executed"])
        self.assertEqual(self.manifest["target_arch"], "wse3")


if __name__ == "__main__":
    unittest.main()
