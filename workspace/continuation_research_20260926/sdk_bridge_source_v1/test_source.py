"""Host-only source/inventory and abstract protocol tests; no CSL interpreter."""
from pathlib import Path
import importlib.util
import json
import re
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bridge_derive", HERE / "derive.py")
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def fn(text, name):
    a, b = d.function_span(text, name)
    return text[a:b]


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent, cls.files = d.load_parent()
        cls.candidate = HERE / "candidate-v2"
        cls.manifest = json.loads((cls.candidate / "manifest.json").read_text())
        cls.kernel = (cls.candidate / "source/kernel.csl").read_text()
        cls.layout = (cls.candidate / "source/layout.csl").read_text()

    def test_exact_source_derivation_and_reversibility(self):
        expected_kernel, expected_layout, log = d.transform(self.files["kernel.csl"].decode(), self.files["layout.csl"].decode())
        self.assertEqual(self.kernel, expected_kernel)
        self.assertEqual(self.layout, expected_layout)
        for target, current, original in (("kernel", self.kernel, self.files["kernel.csl"].decode()), ("layout", self.layout, self.files["layout.csl"].decode())):
            for patch in reversed(log):
                if patch["label"].startswith(target + ":"):
                    self.assertEqual(current.count(patch["new"]), patch["count"], patch["label"])
                    current = current.replace(patch["new"], patch["old"])
            self.assertEqual(current, original)

    def test_closed_inventory_and_only_wrapper_exports_change(self):
        files = {p.relative_to(self.candidate / "source").as_posix(): p.read_bytes()
                 for p in (self.candidate / "source").rglob("*") if p.is_file()}
        self.assertEqual(set(files), set(self.files))
        self.assertEqual({name: d.identity(raw) for name, raw in files.items()}, self.manifest["sources"])
        changed = {name for name in files if files[name] != self.files[name]}
        self.assertEqual(changed, {"kernel.csl", "layout.csl"})
        self.assertEqual(self.manifest["initializers"], self.parent["tiles"])
        self.assertEqual(len([name for name in files if name.startswith("matrix/")]), 1000)
        self.assertEqual(d.identity(files["hypersparse_spmv/pe.csl"])["sha256"], d.NATIVE_SHA)
        self.assertEqual(self.manifest["params"], {"pcols": 40, "prows": 25})
        self.assertEqual(self.manifest["compiler_params"], d.PARAMS)
        self.assertEqual(self.manifest["arm"], "sdk")
        self.assertFalse(self.manifest["native_qualified"])

    def test_native_and_transpose_algorithms_preserved(self):
        original = self.files["kernel.csl"].decode().replace("run_config", "epoch_config")
        for name in ("record_transpose_error", "begin_transpose_phase", "external_completion"):
            self.assertEqual(fn(self.kernel, name), fn(original, name), name)
        actual = fn(self.kernel, "join_transpose_phase").replace("bridge_status[18] += 1; ", "")
        self.assertEqual(actual, fn(original, "join_transpose_phase"))
        actual = fn(self.kernel, "prepare_body").replace(" bridge_status[22] += 1;", "")
        self.assertEqual(actual, fn(original, "prepare_body"))
        self.assertIn("spmv_mod.start_h(&x_tx_buf, &y_local_buf, epoch_config[0], 0);", self.kernel)
        self.assertEqual(self.kernel.count("spmv_mod.start_h("), 1)
        self.assertNotIn("wrapper_phase = Q_READY", self.kernel)

    def test_input_contract_and_output_before_done(self):
        start = fn(self.kernel, "start")
        self.assertIn("active or bridge_lifecycle[0] != 0", start)
        self.assertIn("run_config[0] != 1 or run_config[1] != 0", start)
        self.assertIn("epoch_config[0] = 1; epoch_config[1] = 0;", start)
        begin = fn(self.kernel, "bridge_begin_epoch")
        self.assertIn("input_bits[3 * e + j]", begin)
        self.assertIn("(raw & 0x7fffffff) == 0", begin)
        complete = fn(self.kernel, "native_complete")
        self.assertLess(complete.index("output_history_bits[3 * e + j] = output_bits[j]"), complete.index("finish_body();"))
        self.assertIn("output_bits[j] != @bitcast(u32, y_local_buf[j])", complete)
        self.assertIn("q_column_bits[j] != BRIDGE_POISON", complete)
        self.assertNotIn("input_bits[", fn(self.kernel, "prepare_body"))

    def test_common_clock_and_phase_safety_source(self):
        hook = fn(self.kernel, "before_root_broadcast")
        self.assertIn("wrapper_phase == BRIDGE_BOOT", hook)
        self.assertIn("epoch_config[0] == 2", hook)
        self.assertIn("root_time[3 + j] = t1[j]", hook)
        barrier = fn(self.kernel, "barrier_done")
        self.assertIn("epoch_config[0] == 1 and !global_failed", barrier)
        self.assertIn("epoch_config[0] = 2; bridge_begin_epoch(); return;", barrier)
        self.assertNotIn("sys_mod.unblock_cmd_stream()", barrier)
        self.assertIn("sys_mod.unblock_cmd_stream()", fn(self.kernel, "bridge_end_session"))
        self.assertNotIn("mat_vals_buf[", fn(self.kernel, "bridge_validate_static"))
        self.assertNotIn("while", fn(self.kernel, "local_wrapper_errors"))

    def test_all_new_exports_both_kernel_and_layout(self):
        for name, (kind, extent) in d.EXTRA.items():
            self.assertIn(f"var {name} = @zeros([{extent}]{kind});", self.kernel)
            self.assertEqual(self.kernel.count(f'@export_symbol(bridge_ptr_{name}, "{name}");'), 1)
            self.assertEqual(self.layout.count(f'@export_name("{name}", [*]{kind}, true);'), 1)
        self.assertIn('@export_name("epoch_config", [*]u32, true);', self.layout)

    def test_abstract_success_and_common_error_paths(self):
        # Independent protocol model, not simulation of compiler/task execution.
        for failure in (None, "setup", "first_ready", "first_done", "late_first_done", "second_ready", "second_done"):
            phases = ["BOOT", "SETUP"]
            native_calls, outputs, history = 0, [], []
            if failure != "setup":
                for epoch in (1, 2):
                    phases.append(f"READY{epoch}")
                    fail_ready = failure == ("first_ready" if epoch == 1 else "second_ready") or (epoch == 2 and failure == "late_first_done")
                    if not fail_ready:
                        phases.extend([f"TRANSPOSE_INIT{epoch}"] + [f"TRANSPOSE{epoch}.{p}" for p in range(3)])
                        native_calls += 1
                        outputs.extend((epoch, row) for row in range(3))
                    phases.append(f"DONE{epoch}")
                    history.append(epoch)
                    if fail_ready or failure == ("first_done" if epoch == 1 else "second_done"):
                        break
            if failure is None:
                self.assertEqual((len(phases), native_calls, len(outputs), history), (14, 2, 6, [1, 2]))
            if failure == "late_first_done":
                self.assertEqual(native_calls, 1)
                self.assertIn("READY2", phases)
                self.assertNotIn("TRANSPOSE_INIT2", phases)
            self.assertLessEqual(native_calls, 2)
            self.assertEqual(len(outputs), 3 * native_calls)
            self.assertEqual(len(set(outputs)), len(outputs))


if __name__ == "__main__":
    unittest.main(verbosity=2)
