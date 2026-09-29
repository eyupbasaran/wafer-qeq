"""Offline structural tests. No compiler, simulator, AWS or SSH is invoked."""
import json
import tempfile
import unittest
from pathlib import Path

import make_kernel as mk

SOURCE = (Path(__file__).resolve().parents[3] /
          "continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/source")
# This fixture only exercises the transformer. It is never a candidate kernel
# and must never be supplied to any compiler or simulator operation.
FAKE_FRAGMENT = b"""// TEST-ONLY NONEXECUTABLE MATH-FRAGMENT FIXTURE
fn pilot_start() void {}
fn pilot_h_done() void {}
fn pilot_before_root_broadcast() bool { return false; }
fn pilot_barrier_done() bool { return false; }
fn pilot_terminal() void { sys_mod.unblock_cmd_stream(); }
"""


def function(text, name):
    start = text.index("fn " + name + "(")
    body = text.index("{", start)
    depth = 0
    for i in range(body, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise AssertionError("Unclosed function")


class TransformerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = (SOURCE / "kernel.csl").read_bytes()
        cls.old = cls.base.decode("utf-8")
        cls.result, cls.manifest = mk.transform(cls.base, FAKE_FRAGMENT)
        cls.new = cls.result.decode("utf-8")

    def test_exact_source_and_supporting_pins(self):
        self.assertEqual(mk.sha256(self.base), mk.BASELINE_SHA256)
        for name, expected in mk.UNCHANGED_MODULES.items():
            self.assertEqual(mk.sha256((SOURCE / name).read_bytes()), expected)

    def test_reject_changed_baseline(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            mk.transform(self.base + b"\n", FAKE_FRAGMENT)

    def test_reject_missing_fragment(self):
        with self.assertRaises(ValueError):
            mk.transform(self.base, b"")

    def test_reject_incomplete_hooks(self):
        with self.assertRaisesRegex(ValueError, "hook signature"):
            mk.transform(self.base, FAKE_FRAGMENT.replace(b"pilot_h_done", b"wrong_hook"))

    def test_reject_incorrect_hook_type(self):
        with self.assertRaisesRegex(ValueError, "hook signature"):
            mk.transform(self.base, FAKE_FRAGMENT.replace(b"pilot_h_done() void", b"pilot_h_done() bool"))

    def test_reject_reserved_functions(self):
        with self.assertRaisesRegex(ValueError, "redefines"):
            mk.transform(self.base, FAKE_FRAGMENT + b"fn start_operator() void {}\n")

    def test_reject_duplicate_functions(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            mk.transform(self.base, FAKE_FRAGMENT + b"fn pilot_start() void {}\n")

    def test_exactly_one_terminal_host_return(self):
        self.assertEqual(self.new.count("sys_mod.unblock_cmd_stream();"), 1)
        for fragment in [FAKE_FRAGMENT.replace(b"sys_mod.unblock_cmd_stream();", b""),
                         FAKE_FRAGMENT + b"// sys_mod.unblock_cmd_stream();\n"]:
            with self.assertRaisesRegex(ValueError, "terminal host-unblock"):
                mk.transform(self.base, fragment)

    def test_native_and_transpose_functions_preserved(self):
        names = ["native_complete", "native_q_ready", "prepare_body", "finish_body",
                 "record_wrapper_error", "record_transpose_error", "join_transpose_phase",
                 "begin_transpose_phase", "external_completion"]
        for name in names:
            self.assertEqual(function(self.old, name), function(self.new, name), name)

    def test_math_dispatch_before_inactive_guard(self):
        for name, hook in [("before_root_broadcast", "pilot_before_root_broadcast"),
                           ("barrier_done", "pilot_barrier_done")]:
            new = function(self.new, name)
            self.assertLess(new.index(hook + "()"), new.index("!active"))

    def test_exact_internal_h_entry(self):
        self.assertEqual(function(self.old, "start").replace("fn start()", "fn start_operator()", 1),
                         function(self.new, "start_operator"))
        self.assertEqual(function(self.new, "start"), "fn start() void {\n    pilot_start();\n}")
        self.assertEqual(self.new.count("@export_symbol(start);"), 1)
        self.assertNotIn("@export_symbol(start_operator)", self.new)

    def test_h_done_bookkeeping_preserved(self):
        old = function(self.old, "barrier_done")
        new = function(self.new, "barrier_done")
        old = old.replace("fn barrier_done() void {\n", "fn barrier_done() void {\n"
                          "    // Math may run while the single-H wrapper is inactive.\n"
                          "    if (pilot_barrier_done()) { return; }\n", 1)
        old = old.replace("        sys_mod.unblock_cmd_stream();\n",
                          "        // Preserve this epoch before the next start_operator reset.\n"
                          "        pilot_h_done();\n", 1)
        self.assertEqual(old, new)
        self.assertIn("active = false;\n        // Preserve this epoch", new)

    def test_epoch_ordinary_domain_only_change_to_local_validation(self):
        self.assertEqual(function(self.old, "local_wrapper_errors").replace(mk.DOMAIN_OLD, mk.DOMAIN_NEW, 1),
                         function(self.new, "local_wrapper_errors"))

    def test_collective_and_native_calls_not_added_by_transformer(self):
        for call in ["reduce_mod.allreduce(", "spmv_mod.start_h(", "mp.send_message(", "mp.recv_message("]:
            self.assertEqual(self.old.count(call), self.new.count(call), call)

    def test_manifest_truthful_and_output_pinned(self):
        self.assertEqual(self.manifest["generated_kernel_sha256"], mk.sha256(self.result))
        self.assertEqual(self.manifest["math_fragment_sha256"], mk.sha256(FAKE_FRAGMENT))
        self.assertEqual(self.manifest["launches"], 0)
        self.assertEqual(self.manifest["compiler_invocations"], 0)
        self.assertIn("NOT_COMPILED", self.manifest["status"])

    def test_fresh_output_no_clobber(self):
        with tempfile.TemporaryDirectory(prefix="resident-transformer-test-") as directory:
            root = Path(directory)
            fragment = root / "test-only-fragment.csl"
            fragment.write_bytes(FAKE_FRAGMENT)
            out = root / "fresh-output"
            mk.generate(SOURCE, fragment, out)
            self.assertEqual((out / "kernel.csl").read_bytes(), self.result)
            self.assertEqual(json.loads((out / "manifest.json").read_text()), self.manifest)
            with self.assertRaises(FileExistsError):
                mk.generate(SOURCE, fragment, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
