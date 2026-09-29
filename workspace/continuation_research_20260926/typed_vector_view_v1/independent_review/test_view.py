"""Host-only representation/index checks; this is not a CSL execution test."""
from pathlib import Path
import hashlib
import json
import re
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "prevalidated_executor_v1/candidate-v1/sparse"
CANDIDATE = ROOT / "typed_vector_view_v1/candidate-v1"
FIXTURE = ROOT / "operator_harness_v1/fixture-v1/initialization.npz"
BASE_MANIFEST_SHA = "5644f33dafcd8c440eda0060fc3b00236daff963e2803eb14c5b23c99633bc18"
FIXTURE_SHA = "a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b"
FIXTURE_MANIFEST_SHA = "c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14"
OLD = "fn vector_value(index: u16) f32 { return @bitcast(f32, compact_bits[index]); }"
NEW = """fn vector_value(index: u16) f32 {
    const values: [*]f32 = @ptrcast([*]f32, &compact_bits);
    return values[index];
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def function(text):
    match = re.search(r"fn vector_value\(index: u16\) f32 \{([^}]*)\}", text)
    if not match:
        raise AssertionError("Missing exact vector_value signature/body")
    return match.group(0)


def in_bounds(indices, size):
    return bool(np.all(indices >= 0) and np.all(indices < size))


class ViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert sha(BASE / "manifest.json") == BASE_MANIFEST_SHA
        assert sha(FIXTURE) == FIXTURE_SHA
        cls.manifest = json.loads((BASE / "manifest.json").read_text())
        cls.source = (BASE / "source/kernel.csl").read_text()
        with np.load(FIXTURE, allow_pickle=False) as values:
            cls.data = {key: values[key].copy() for key in values.files}
        fixture_manifest = FIXTURE.parent / "manifest.json"
        assert sha(fixture_manifest) == FIXTURE_MANIFEST_SHA
        record = json.loads(fixture_manifest.read_text())["artifacts"]["inputs.npz"]
        inputs = FIXTURE.parent / "inputs.npz"
        assert sha(inputs) == record["sha256"] and inputs.stat().st_size == record["bytes"]
        with np.load(inputs, allow_pickle=False) as values:
            cls.q_bits = values["input_bits"].reshape(1000, 6).copy()

    def test_one_function_reversible_proposal(self):
        self.assertEqual(self.source.count(OLD), 1)
        changed = self.source.replace(OLD, NEW)
        self.assertEqual(changed.replace(NEW, OLD), self.source)
        self.assertEqual(function(changed), NEW)
        self.assertNotIn("@as", NEW)
        self.assertNotIn("comptime", NEW)
        self.assertIn("var compact_bits = @zeros([VECTOR_SIZE]u32);", changed)

    def test_host_bit_view_all_exponents_and_payload_samples(self):
        words = np.array([(sign << 31) | (exp << 23) | mantissa
                          for sign in (0, 1) for exp in range(256)
                          for mantissa in (0, 1, 0x3fffff, 0x7fffff)], dtype="<u4")
        view = words.view("<f4")
        self.assertTrue(np.shares_memory(view, words))
        self.assertEqual(view.strides, words.strides)
        np.testing.assert_array_equal(view.view("<u4"), words)
        # Pure reinterpretation preserves invalid payloads too; unchanged
        # transport_finish must reject them before row arithmetic runs.
        words[0] = 0x3f800000
        self.assertEqual(view[0], np.float32(1.0))
        words[0] = 0xbf800000
        self.assertEqual(view[0], np.float32(-1.0))

    def test_all_frozen_owner_indices_and_both_vector_epochs(self):
        d = self.data
        self.assertEqual(self.q_bits.shape, (1000, 6))
        visits = 0
        for epoch in range(2):
            global_bits = self.q_bits[:, 3 * epoch:3 * epoch + 3].reshape(-1)
            global_bits = global_bits.copy()
            global_bits[(global_bits & 0x7fffffff) == 0] = 0
            for owner in range(1000):
                size = int(d["compact_slots"][owner])
                end = int(d["csr_rowptr"][owner, 3])
                indices = d["csr_columns_compact"][owner, :end]
                self.assertTrue(in_bounds(indices, size))
                columns = d["compact_global_columns"][owner, :size]
                self.assertTrue(in_bounds(columns, 3000))
                words = global_bits[columns].copy()
                # Integer-load then host view vs typed view then index.
                old = words[indices].view("<f4").view("<u4")
                new = words.view("<f4")[indices].view("<u4")
                np.testing.assert_array_equal(old, new)
                np.testing.assert_array_equal(
                    columns[indices], d["csr_columns_global"][owner, :end])
                visits += end
        self.assertEqual(visits, 2_519_340)

    def test_host_gate_rejects_invalid_extent(self):
        self.assertTrue(in_bounds(np.array([0, 455]), 456))
        self.assertFalse(in_bounds(np.array([456]), 456))
        self.assertFalse(in_bounds(np.array([-1]), 456))

    def test_actual_candidate_when_present(self):
        path = CANDIDATE / "manifest.json"
        if not path.is_file():
            self.skipTest("Actual candidate not yet generated; proposal only")
        m = json.loads(path.read_text())
        source = (CANDIDATE / "source/kernel.csl").read_text()
        body = function(source)
        self.assertEqual(re.sub(r"\s+", "", body), re.sub(r"\s+", "", NEW))
        self.assertEqual(source.replace(body, OLD), self.source)
        for key in ("exports", "initializers", "fixture", "params", "execution_policy", "fault_model"):
            self.assertEqual(m[key], self.manifest[key], key)
        self.assertEqual(set(m["sources"]), set(self.manifest["sources"]))
        for name, expected in m["sources"].items():
            actual = CANDIDATE / "source" / name
            self.assertEqual(actual.stat().st_size, expected["bytes"], name)
            self.assertEqual(sha(actual), expected["sha256"], name)
            if name != "kernel.csl":
                self.assertEqual(expected, self.manifest["sources"][name], name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
