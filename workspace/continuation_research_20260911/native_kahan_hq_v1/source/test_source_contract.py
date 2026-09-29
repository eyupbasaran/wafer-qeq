"""Local source/interface/lifetime and structural-input checks: zero H replays.

These tests do not compile CSL, import the SDK, run a simulator, or prove native
instruction scheduling. The actual pinned input scan performs integer metadata
and bit-pattern checks only, mirroring the device PRECHECK contract.
"""
import ast
import hashlib
import json
from pathlib import Path
import re
import unittest

import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE / "benchmarks/spmv-hypersparse/src"
DEPENDENCIES = {
    "third_party/cerebras_allreduce/pe.csl": "9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3",
    "third_party/cerebras_allreduce/layout.csl": "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3",
    "hypersparse_spmv/layout.csl": "b3f53a98479e28ef8a256e9fc6e6b793b174aa7e3905501726ca5353a06599df",
    "allreduce2R1E/pe.csl": "6c1f1b6b7480753824e3329ec04609677ae70b1c4b3338cd342bf68de30e3da2",
    "allreduce2R1E/layout.csl": "8d358774422abb60d991e9e462035e757e3cf7c8fd5960a3b256c429e940a669",
}
INPUT_SHA = "437c7a61f8e975e0d5d4b37f73ac4b47177e73fb2c9ca5751f0460e482e6a4ff"


def code_only(text):
    return re.sub(r"//[^\n]*", "", text)


def functions(text):
    text = code_only(text)
    result = {}
    for match in re.finditer(r"\b(?:fn|task)\s+(\w+)\s*\(", text):
        brace = text.index("{", match.end())
        depth, end = 1, brace + 1
        while depth:
            if text[end] == "{":
                depth += 1
            elif text[end] == "}":
                depth -= 1
            end += 1
        result[match.group(1)] = text[brace + 1:end - 1]
    return result


def calls(body, names):
    return set(re.findall(r"\b(\w+)\s*\(", body)) & set(names)


def require_returning_guard(body):
    """Reject a log-and-fallthrough first guard on resource-sensitive entries."""
    first = body.index("if (")
    begin = body.index("{", first)
    end = body.index("}", begin)
    guard = body[begin + 1:end]
    if not re.fullmatch(r"\s*hq_error\(\);\s*return;\s*", guard):
        raise AssertionError("Resource-state guard must record and return")


def literal_assignment(path, name):
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("Missing driver literal " + name)


def regular(bits):
    bits = int(bits)
    magnitude = bits & 0x7fffffff
    return bits & 0x7f800000 != 0x7f800000 and (magnitude == 0 or magnitude >= 0x00800000)


def mirrored_precheck(a, y, x, qbits, epoch=1, previous_epoch=0):
    """Independent integer mirror of kernel.local_wrapper_errors; no products."""
    bad = int(epoch == 0 or epoch > 6 or epoch != previous_epoch + 1)
    nz, nc, nr = (int(a["input_" + n][y, x, 0]) for n in ("local_nnz", "local_nnz_cols", "local_nnz_rows"))
    if nz > 200 or nc > 24 or nr > 24:
        return bad + 1
    bad += sum(not regular(v) for v in qbits)
    rows = a["input_y_rows_init_buf"][y, x]
    cols = a["input_mat_col_idx_buf"][y, x]
    locs = a["input_mat_col_loc_buf"][y, x]
    lengths = a["input_mat_col_len_buf"][y, x]
    slots = a["input_mat_rows_buf"][y, x]
    coefficients = a["input_mat_vals_buf"][y, x].view("u4")
    for r in range(nr):
        bad += int(rows[r] >= 24)
        if r:
            bad += int(rows[r] <= rows[r - 1])
    end = 0
    for k in range(nc):
        bad += int(cols[k] >= 24)
        if k:
            bad += int(cols[k] <= cols[k - 1])
        begin, length = int(locs[k]), int(lengths[k])
        if begin > nz:
            return bad + 1
        if begin != end or length == 0 or length > nz - begin:
            return bad + 1
        for j in range(length):
            position = begin + j
            bad += int(slots[position] >= nr)
            if j:
                bad += int(slots[position] <= slots[position - 1])
            bad += int(not regular(coefficients[position]))
        end = begin + length
    bad += int(end != nz)
    return bad


class SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kernel = (SRC / "kernel.csl").read_text(encoding="utf-8")
        cls.layout = (SRC / "layout.csl").read_text(encoding="utf-8")
        cls.native = (SRC / "hypersparse_spmv/pe.csl").read_text(encoding="utf-8")
        cls.kf, cls.nf = functions(cls.kernel), functions(cls.native)
        cls.spec = literal_assignment(ROOT / "simulator_driver.py", "SPEC")
        cls.matrix = literal_assignment(ROOT / "simulator_driver.py", "MATRIX")

    def test_five_inherited_dependencies_byte_identical(self):
        for name, expected in DEPENDENCIES.items():
            self.assertEqual(hashlib.sha256((SRC / name).read_bytes()).hexdigest(), expected, name)

    def test_exact_layout_kernel_and_driver_exports(self):
        layout_exports = set(re.findall(r'@export_name\("([^"]+)"', self.layout))
        kernel_exports = set(re.findall(r'@export_symbol\([^;]*,\s*"([^"]+)"\)', self.kernel)) | {"start"}
        self.assertEqual(layout_exports, kernel_exports)
        self.assertEqual(layout_exports, set(self.spec) | set(self.matrix) | {"start", "y_local_buf"})
        self.assertEqual(re.findall(r'@export_name\("([^"]+)",\s*fn\(\)void\)', self.layout), ["start"])
        for name, (extent, dtype) in self.spec.items():
            typ = {"u4": "u32", "f4": "f32"}[dtype]
            source_extent = "local_vec_sz" if name == "x_tx_buf" else str(extent)
            if name == "x_tx_buf":
                self.assertEqual(extent, 3)
                self.assertIn("@comptime_assert(local_vec_sz == 3 and local_out_vec_sz == 3);", self.kernel)
            self.assertRegex(self.kernel, rf"var {name} = @zeros\(\[{source_extent}\]{typ}\)")

    def test_fixed_six_calls_and_input_read_only(self):
        self.assertIn("run_config[0] > 6", self.kf["local_wrapper_errors"])
        self.assertNotRegex(code_only(self.kernel), r"row_input_bits\s*\[[^\]]+\]\s*=(?!=)")
        self.assertNotIn("spmv_mod.spmv(", code_only(self.kernel))
        self.assertIn("spmv_mod.start_gather(&x_tx_buf, &y_local_buf, run_config[0]);", self.kernel)

    def test_live_native_call_graph_excludes_old_arithmetic(self):
        roots = {"reset_hq", "start_gather", "begin_carry"}
        roots |= set(re.findall(r"@bind_local_task\((\w+),", self.native))
        reached, pending = set(), list(roots)
        while pending:
            name = pending.pop()
            if name not in reached:
                reached.add(name)
                pending.extend(calls(self.nf[name], self.nf) - reached)
        for name in ("reset_diagnostics", "neumaier_step", "accumulate_partial", "start_reduce",
                     "post_processing", "finalize_owners", "rounded_add", "rounded_multiply"):
            self.assertNotIn(name, reached)
        self.assertIn("hq_add", reached)
        self.assertIn("hq_multiply", reached)

    def test_q_gather_precedes_physically_drained_boundary(self):
        guard = self.nf["compute_done"]
        self.assertIn("is_tx_north_reset_complete and is_tx_south_reset_complete", guard)
        self.assertIn("!is_north_train_running and !is_south_train_running and is_local_compute_done", guard)
        self.assertIn("f_q_ready();", guard)
        for name in ("compute_north_fn", "compute_south_fn", "compute_local_task"):
            self.assertIn("gather_chunk(", self.nf[name])
            self.assertNotIn("hq_multiply(", self.nf[name])
        self.assertIn("spmv_mod.begin_carry();", self.kf["barrier_done"])

    def test_resource_guards_return_and_negative_mutants_fail(self):
        for name in ("begin_carry", "compute_block", "commit_and_return", "complete_hq", "start_gather",
                     "begin_west_receive", "rx_west_task", "tx_east_task", "rx_east_task", "tx_west_task"):
            body = self.nf[name]
            require_returning_guard(body)
            mutant = body.replace("hq_error(); return;", "hq_error();", 1)
            with self.assertRaises(AssertionError, msg=name):
                require_returning_guard(mutant)

    def test_only_east_send_callback_releases_packet_for_west_receive(self):
        callers = {name for name, body in self.nf.items() if "begin_west_receive" in calls(body, self.nf)}
        self.assertEqual(callers, {"tx_east_task"})
        callback = self.nf["tx_east_task"]
        self.assertLess(callback.index("hq_tx_armed = false"), callback.index("begin_west_receive();"))
        callers = {name for name, body in self.nf.items() if "compute_block" in calls(body, self.nf)}
        self.assertEqual(callers, {"begin_carry", "rx_west_task"})
        self.assertLess(self.nf["rx_west_task"].index("hq_rx_armed = false"), self.nf["rx_west_task"].index("compute_block();"))

    def test_fixed_packet_views_prefix_and_kahan_operations(self):
        block = self.nf["compute_block"]
        self.assertEqual(block.count("hq_multiply("), 1)
        self.assertEqual(block.count("hq_add("), 4)
        self.assertIn("const row: u16 = (y_rows_init_buf.*)[compressed_row];", block)
        self.assertIn("(prefix_bits.*)[2 * i] = hq_packet[1 + i];", block)
        self.assertIn("(prefix_bits.*)[2 * i + 1] = hq_packet[25 + i];", block)
        self.assertIn("const bits: u32 = hq_packet[1 + 3 * pcol_id + i];", self.nf["commit_and_return"])
        for shape in (".extent = 49", ".extent = 25", ".tensor_access = |i|{49}", ".tensor_access = |i|{25}"):
            self.assertIn(shape, self.native)
        self.assertIn("@fadds(hq_dest_dsr, hq_src0_dsr, hq_src1_dsr);", self.nf["hq_add"])
        self.assertIn("@fmuls(hq_dest_dsr, left_snapshot, hq_src1_dsr);", self.nf["hq_multiply"])
        self.assertNotIn("fmac", block + self.nf["hq_add"] + self.nf["hq_multiply"])

    def test_reset_and_same_root_three_clock_points(self):
        reset = self.nf["reset_hq"]
        for field in ("q_column_bits", "prefix_bits", "carry_rx_bits", "return_rx_bits", "output_bits"):
            self.assertRegex(reset, rf"\({field}\.\*\)\[i\] = HQ_POISON")
        self.assertNotIn("reset_diagnostics", reset)
        self.assertEqual(self.kf["before_root_broadcast"].count("timestamp.get_timestamp("), 3)
        self.assertIn("const IS_ROOT: bool = px == 7 and py == 7;", self.kernel)
        self.assertIn("q_ready_clock_status[0] = 0;", self.kf["start"])

    def test_actual_pinned_input_satisfies_exact_structural_precheck_zero_H(self):
        fixture = ROOT / "host/evidence-v1"
        raw = (fixture / "arrays.npz").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), INPUT_SHA)
        meta = json.loads((fixture / "manifest.json").read_bytes())
        self.assertEqual(meta["arrays_sha256"], INPUT_SHA)
        self.assertEqual(meta["input_labels"], ["s", "t", "q"])
        with np.load(fixture / "arrays.npz", allow_pickle=False) as data:
            a = {name: data[name].copy() for name in data.files}
        for name, (extent, dtype) in self.matrix.items():
            self.assertEqual(a["input_" + name].shape, (8, 8, extent))
            self.assertEqual(a["input_" + name].dtype, np.dtype(dtype))
        for label in range(3):
            for y in range(8):
                for x in range(8):
                    q = a["global_rhs_bits"][24 * y + 3 * x:24 * y + 3 * x + 3, label]
                    self.assertEqual(mirrored_precheck(a, y, x, q), 0, (label, y, x))
        self.assertEqual(sum(int(a["input_local_nnz"][y, x, 0]) for y in range(8) for x in range(8)), 7180)
        self.assertGreater(mirrored_precheck(a, 0, 0, np.zeros(3, dtype="u4"), epoch=7), 0)
        broken = {name: value.copy() for name, value in a.items()}
        broken["input_mat_col_loc_buf"][0, 0, 0] = 65535
        self.assertGreater(mirrored_precheck(broken, 0, 0, np.zeros(3, dtype="u4")), 0)
        bound = self.kf["local_wrapper_errors"]
        self.assertLess(bound.index("if (begin > nz)"), bound.index("length > nz - begin"))


if __name__ == "__main__":
    unittest.main()
