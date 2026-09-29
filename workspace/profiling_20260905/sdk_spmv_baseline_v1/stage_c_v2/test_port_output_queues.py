"""Host-only source/resource checks; no network, compiler or SDK imports."""
import copy
import importlib.util
import itertools
from pathlib import Path
import re
import shutil
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("port_output_queues", Path(__file__).with_name("port_output_queues.py"))
port = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(port)


class OutputQueuePortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, cls.parent = port.authenticate_parent()
        cls.result = port.generate_port()
        cls.source, cls.manifest = cls.result["sources"], cls.result["manifest"]
        cls.pe = cls.source[port.PE].decode()

    def test_deterministic_full_inventory(self):
        self.assertEqual(port.generate_port(), self.result)
        self.assertEqual(len(self.source), 11)
        self.assertEqual(set(self.source), set(self.original))
        self.assertEqual(self.manifest["changed_from_v1"], sorted((port.KERNEL, port.PE)))
        for name, data in self.source.items():
            self.assertEqual(port.sha(data), self.manifest["files"][name]["sha256"])
            if name not in (port.KERNEL, port.PE):
                self.assertEqual(data, self.original[name])

    def test_all_37_replacements_reverse_bitwise(self):
        self.assertEqual(self.manifest["replacement_count"], 37)
        for name, ledger in self.manifest["edit_ledger"].items():
            self.assertEqual(port.reverse_edits(self.source[name], ledger), self.original[name])

    def test_source_and_reverse_corruption_rejected(self):
        with self.assertRaises(ValueError):
            port.patch_source(port.PE, self.original[port.PE] + b" ")
        with self.assertRaises(ValueError):
            port.patch_source(port.LAYOUT, self.original[port.LAYOUT])
        edits = copy.deepcopy(self.manifest["edit_ledger"][port.PE])
        edits[-1]["offset"] += 1
        with self.assertRaises(ValueError):
            port.reverse_edits(self.source[port.PE], edits)

    def test_four_directional_output_queues_and_input_unchanged(self):
        kernel = self.source[port.KERNEL].decode()
        self.assertIn(".output_queues=[4]u16{2,3,4,5}", kernel)
        self.assertIn(".input_queues=[4]u16{4, 5, 6, 7}", kernel)
        self.assertIn("param output_queues:[4]u16;", self.pe)
        self.assertEqual(re.findall(r'const TX_(NORTH|SOUTH|WEST|EAST)_Q: u16 = output_queues\[(\d)\];', self.pe),
                         [("NORTH", "0"), ("SOUTH", "1"), ("WEST", "2"), ("EAST", "3")])
        self.assertEqual(self.source[port.LAYOUT], self.original[port.LAYOUT])

    def test_output_color_initialization_and_no_dsd_colors(self):
        self.assertNotIn(".fabric_color", self.pe)
        matches = re.findall(r'@initialize_queue\(@get_output_queue\((\w+)\), \.\{\.color = (\w+)\}\);', self.pe)
        self.assertEqual(matches, [("TX_NORTH_Q", "north_train"), ("TX_SOUTH_Q", "south_train"),
                                   ("TX_WEST_Q", "tx_west_train"), ("TX_EAST_Q", "tx_east_train")])
        self.assertEqual(len(re.findall(r'@get_dsd\(fabout_dsd', self.pe)), 8)
        old = self.original[port.PE].decode()
        self.assertEqual(re.findall(r'@initialize_queue\(@get_input_queue[^\n]+', self.pe),
                         re.findall(r'@initialize_queue\(@get_input_queue[^\n]+', old))

    def test_all_eighteen_horizontal_fabric_loads_use_explicit_ut(self):
        self.assertEqual(self.pe.count(port.WEST_LOAD_NEW), 9)
        self.assertEqual(self.pe.count(port.EAST_LOAD_NEW), 9)
        self.assertNotIn(port.WEST_LOAD, self.pe)
        self.assertNotIn(port.EAST_LOAD, self.pe)
        loads = re.findall(r'@load_to_dsr\(tx_(west|east)_dsr,[^\n]+', self.pe)
        self.assertEqual(len(loads), 18)
        self.assertEqual(self.pe.count(".ut_id"), 18)
        self.assertFalse({2, 3} & set(self.manifest["input_queues"]))
        self.assertEqual(self.manifest["output_microthreads_north_south_west_east"], [2, 3, 2, 3])

    def test_arithmetic_and_existing_control_preserved_except_declared_guard(self):
        # Reverse the declared completion guard and UT settings; all remaining
        # function/task bodies (including FP32 arithmetic) match the predecessor.
        normalized = self.pe.replace(port.WEST_LOAD_NEW, port.WEST_LOAD).replace(port.EAST_LOAD_NEW, port.EAST_LOAD)
        for old, new, count in reversed(port.GUARD_EDITS):
            self.assertEqual(normalized.count(new), count)
            normalized = normalized.replace(new, old, count)
        original = self.original[port.PE].decode()
        bodies = r'^(?:fn|task) \w+[\s\S]*?^}'
        old_bodies = re.findall(bodies, original, re.MULTILINE)
        self.assertEqual(len(old_bodies), len(re.findall(r'^(?:fn|task) \w+', original, re.MULTILINE)))
        self.assertEqual(re.findall(bodies, normalized, re.MULTILINE), old_bodies)
        self.assertIn("if (!is_north_train_running and !is_south_train_running and is_local_compute_done)", normalized)
        self.assertIn("while (i > 0)", normalized)
        self.assertNotIn("while (i >= 0", normalized)

    def test_routing_task_dsr_exports_and_numeric_allocations_unchanged(self):
        original = self.original[port.PE].decode()
        for pattern in (r'@set_local_color_config[^\n]+', r'@bind_local_task[^\n]+',
                        r'const \w+ = @get_dsr[^\n]+', r'@export_symbol[^\n]+'):
            self.assertEqual(re.findall(pattern, self.pe), re.findall(pattern, original))
        self.assertEqual(re.findall(r'var [^\n]+', self.pe.replace(port.GUARD_VARS, "")),
                         re.findall(r'var [^\n]+', original))
        old_kernel, new_kernel = self.original[port.KERNEL].decode(), self.source[port.KERNEL].decode()
        self.assertEqual(re.findall(r'@export_symbol[^\n]+', old_kernel), re.findall(r'@export_symbol[^\n]+', new_kernel))
        self.assertNotIn("@queue_flush", self.pe)
        self.assertNotIn("encode_output_queue", self.pe)

    def test_parent_manifest_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "parent"
            shutil.copytree(port.PARENT_PACKAGE, root)
            manifest = root / "package_manifest.json"
            manifest.write_bytes(manifest.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "manifest pin"):
                port.generate_port(root)

    def test_parent_source_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "parent"
            shutil.copytree(port.PARENT_PACKAGE, root)
            path = root / "source" / port.PE
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "file pin"):
                port.generate_port(root)

    def test_parent_extra_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "parent"
            shutil.copytree(port.PARENT_PACKAGE, root)
            (root / "source" / "extra.csl").write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError, "complete file inventory"):
                port.generate_port(root)

    def test_parent_missing_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "parent"
            shutil.copytree(port.PARENT_PACKAGE, root)
            (root / "source" / "LICENSE").unlink()
            with self.assertRaisesRegex(ValueError, "complete file inventory"):
                port.generate_port(root)

    def test_derived_identity_and_no_execution_claim(self):
        self.assertIn("not unmodified official SDK", self.manifest["identity"])
        self.assertEqual(self.manifest["parent_package_manifest_sha256"], port.PARENT_MANIFEST_SHA256)
        self.assertFalse(self.manifest["compiler_executed"])
        self.assertFalse(self.manifest["device_executed"])

    def test_phase_guard_bindings_and_one_shot_census(self):
        self.assertIn(port.COMPUTE_DONE_NEW, self.pe)
        self.assertIn(port.GUARD_RESET, self.pe)
        for direction in ("north", "south"):
            self.assertEqual(self.pe.count(f"is_tx_{direction}_reset_complete = true;"), 1)
            self.assertEqual(self.pe.count(f"is_tx_{direction}_reset_complete = false;"), 1)
        self.assertEqual(self.pe.count("reduction_started = true;"), 1)
        self.assertEqual(self.pe.count("reduction_started = false;"), 1)
        self.assertEqual(self.pe.count("start_reduce();"), 1)

    def test_original_early_transition_witness_is_blocked(self):
        events = ("n_request", "s_request", "n_compute", "s_compute", "local", "n_reset", "s_reset")
        old, new = PhaseModel(False), PhaseModel(True)
        for event in events[:5]:
            old.step(event); new.step(event)
        self.assertEqual(old.starts, 1)
        self.assertEqual(new.starts, 0)
        for event in events[5:]:
            new.step(event)
        self.assertEqual(new.starts, 1)

    def test_all_valid_completion_interleavings_and_repeat_init(self):
        events = ("n_request", "n_reset", "n_compute", "s_request", "s_reset", "s_compute", "local")
        checked = 0
        for order in itertools.permutations(events):
            if order.index("n_request") > order.index("n_reset") or order.index("s_request") > order.index("s_reset"):
                continue
            # The second event per direction represents either the async reset
            # completion callback or the boundary row's second local activation.
            for boundary in (False, True):
                model = PhaseModel(True, boundary)
                for _ in range(2):
                    model.init()
                    for event in order:
                        model.step(event)
                    self.assertEqual(model.starts, 1)
                    for event in ("n_reset", "s_reset", "n_compute", "s_compute", "local"):
                        model.step(event)
                    self.assertEqual(model.starts, 1)
            checked += 1
        self.assertEqual(checked, 1260)


class PhaseModel:
    """Completion-only source-path model, not a scheduler/fabric simulator.

    RX has completed before each modeled TX request/compute completion, as in
    the source's entry contract. Request precedes the corresponding callback.
    Boundary callbacks and completed reset sends have the same guarded effect.
    """
    def __init__(self, guarded, boundary=False):
        self.guarded, self.boundary = guarded, boundary
        self.init()

    def init(self):
        self.request = {d: False for d in "ns"}
        self.reset = {d: False for d in "ns"}
        self.compute = {d: False for d in "ns"}
        self.running = {d: True for d in "ns"}
        self.local = self.started = False
        self.starts = 0

    def check(self):
        condition = not any(self.running.values()) and self.local
        if self.guarded:
            condition = condition and all(self.reset.values()) and not self.started
        if condition:
            if self.guarded:
                if not all(self.compute.values()) or not all(self.reset.values()):
                    raise AssertionError("Horizontal phase started before completion")
                self.started = True
            self.starts += 1

    def step(self, event):
        if event == "local":
            self.local = True
            self.check()
            return
        direction, kind = event.split("_")
        if kind == "request":
            self.request[direction] = True
        elif kind == "reset":
            if not self.request[direction]:
                raise AssertionError("Reset completion precedes request")
            self.reset[direction] = True
            if self.compute[direction]:
                self.running[direction] = False
                self.check()
        elif kind == "compute":
            self.compute[direction] = True
            if self.request[direction]:
                self.running[direction] = False
                self.check()
        else:
            raise AssertionError("Unknown model event")


if __name__ == "__main__":
    unittest.main()
