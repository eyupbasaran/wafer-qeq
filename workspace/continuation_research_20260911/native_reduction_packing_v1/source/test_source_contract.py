"""Static source-contract checks only; these do not compile or simulate CSL."""
import hashlib
from pathlib import Path
import re
import unittest


SRC = Path(__file__).resolve().parent / "benchmarks/spmv-hypersparse/src"
DEPENDENCIES = {
    "third_party/cerebras_allreduce/pe.csl": "9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3",
    "third_party/cerebras_allreduce/layout.csl": "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3",
    "hypersparse_spmv/pe.csl": "4d3ba3164948b6163d99fdbeb828ca000d3a8d7ecb4178d06e8541f8d0f4640f",
    "hypersparse_spmv/layout.csl": "b3f53a98479e28ef8a256e9fc6e6b793b174aa7e3905501726ca5353a06599df",
    "allreduce2R1E/pe.csl": "6c1f1b6b7480753824e3329ec04609677ae70b1c4b3338cd342bf68de30e3da2",
    "allreduce2R1E/layout.csl": "8d358774422abb60d991e9e462035e757e3cf7c8fd5960a3b256c429e940a669",
}


def code_only(text):
    return re.sub(r"//[^\n]*", "", text)


class SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kernel = (SRC / "kernel.csl").read_text(encoding="utf-8")
        cls.layout = (SRC / "layout.csl").read_text(encoding="utf-8")
        cls.code = code_only(cls.kernel)

    def test_inherited_dependencies_are_byte_identical(self):
        for name, expected in DEPENDENCIES.items():
            self.assertEqual(hashlib.sha256((SRC / name).read_bytes()).hexdigest(), expected, name)

    def test_only_primitive_launch_is_exported(self):
        entries = re.findall(r'@export_name\("([^"]+)",\s*fn\(\)void\)', self.layout)
        self.assertEqual(entries, ["start"])
        self.assertNotRegex(self.code, r"spmv_mod\.spmv\s*\(")
        self.assertNotRegex(self.code, r"mp\.(send_message|recv_message)\s*\(")
        self.assertIn("spmv_mod.reset_diagnostics();", self.code)
        self.assertIn("mp.init();", self.code)

    def test_export_names_match(self):
        layout_exports = set(re.findall(r'@export_name\("([^"]+)"', self.layout))
        kernel_exports = set(re.findall(r'@export_symbol\([^;]*,\s*"([^"]+)"\)', self.kernel))
        kernel_exports.add("start")
        self.assertEqual(layout_exports, kernel_exports)

    def test_runtime_mode_same_binary_and_frozen_input(self):
        self.assertIn("var run_config = @zeros([2]u32)", self.code)
        self.assertNotRegex(code_only(self.layout), r"param\s+(?:mode|packing)")
        self.assertNotRegex(self.code, r"(?<![\w_])input_bits\s*\[[^\]]+\]\s*=(?!=)")
        self.assertIn("input_echo_bits[j] = input_bits[j];", self.code)
        self.assertIn("work[j] = @bitcast(f32, input_bits[j]);", self.code)

    def test_body_sum_shape_and_order(self):
        self.assertIn("const lane_ptr = @ptrcast([*]f32, &work[serial_lane]);", self.code)
        self.assertIn("reduce_mod.allreduce(1, lane_ptr, reduce_mod.TYPE_BINARY_OP.ADD);", self.code)
        self.assertIn("reduce_mod.allreduce(3, &work, reduce_mod.TYPE_BINARY_OP.ADD);", self.code)
        self.assertIn("serial_lane = 0;", self.code)
        self.assertIn("if (serial_lane < 2)", self.code)
        self.assertIn("serial_lane += 1;", self.code)
        self.assertEqual(self.code.count("reduce_mod.allreduce("), 5)

    def test_source_resource_contract(self):
        self.assertIn("@comptime_assert(prows == 8 and pcols == 8)", self.layout)
        for value in ["nrows == 192 and ncols == 192", "max_local_nnz == 200",
                      "max_local_nnz_cols == 24", "max_local_nnz_rows == 24",
                      "local_vec_sz == 3 and local_out_vec_sz == 3"]:
            self.assertIn(value, self.code)
        self.assertIn(".input_queues = [1]u16{3}, .output_queues = [1]u16{6}", self.code)
        self.assertIn(".dest_dsr_ids = [1]u16{1}, .src0_dsr_ids = [1]u16{1}, .src1_dsr_ids = [1]u16{1}", self.code)
        self.assertIn(".input_queues=[4]u16{4, 5, 6, 7}", self.code)
        self.assertIn(".output_queues=[4]u16{2,3,4,5}", self.code)
        self.assertIn(".input_queue_id = 2, .output_queue_id = 7", self.code)

    def test_root_clock_and_poison_source_contract(self):
        self.assertIn("const IS_ROOT: bool = px == 7 and py == 7;", self.code)
        self.assertEqual(self.code.count("timestamp.get_timestamp("), 2)
        self.assertIn("const OUTPUT_POISON: u32 = 0xdeadbeef;", self.code)
        self.assertIn("output_bits[j] = OUTPUT_POISON;", self.code)
        self.assertIn("lane_status[4 * j + 2] = 0;", self.code)
        self.assertIn("if (run_config[1] == 0) { finish_body(); return; }", self.code)
        self.assertIn("if (wrapper_phase == PRECHECK or wrapper_phase == BODY) { return; }", self.code)


if __name__ == "__main__":
    unittest.main()
