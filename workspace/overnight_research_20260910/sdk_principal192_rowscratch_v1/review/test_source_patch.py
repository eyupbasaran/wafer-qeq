"""Bounded local source/reversal and copy-model checks, no SDK execution."""
import hashlib
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "sdk_principal192_v1"
PE = "source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl"
OLD_SHA = "1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472"
MARK = re.compile(r"(?m)^[ \t]*// ROWSCRATCH_BEGIN ([a-z_]+)\n([\s\S]*?)^[ \t]*// ROWSCRATCH_END \1\n")


def state_body(text, direction, state, following):
    start = text.index(f"    }} else if (tx_{direction}_task_state == {state}) {{\n")
    start = text.index("\n", start) + 1
    end = text.index(f"    }} else if (tx_{direction}_task_state == {following}) {{", start)
    return text[start:end]


def reverse_patch(new, old):
    # The two declaration/helper insertions also introduced one adjacent blank
    # line each. Remove those exact formatting additions, not arbitrary space.
    new = new.replace("\n\n// ROWSCRATCH_BEGIN declarations\n", "\n// ROWSCRATCH_BEGIN declarations\n", 1)
    new = new.replace("// ROWSCRATCH_END helpers\n\n", "// ROWSCRATCH_END helpers\n", 1)
    bodies = {"declarations": "", "helpers": "",
              "west_rows": state_body(old, "west", 1, 2),
              "east_rows": state_body(old, "east", 1, 2)}
    found = [match.group(1) for match in MARK.finditer(new)]
    if set(found) != set(bodies) or len(found) != len(bodies):
        raise ValueError("Exact four marked regions required")
    return MARK.sub(lambda match: bodies[match.group(1)], new)


def copy_model(direction, buffer, length, offset, arrays):
    if buffer not in (0, 1) or offset < 0 or length < 0 or length > 24 or offset+length > 24:
        raise ValueError("Rejected before any source read")
    source = {("west", 0): "west", ("west", 1): "north",
              ("east", 0): "east", ("east", 1): "south"}[direction, buffer]
    return [arrays[source][offset+i] for i in range(length)]


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_bytes = (OLD/PE).read_bytes()
        cls.old = cls.old_bytes.decode()
        cls.new = (ROOT/PE).read_text()

    def test_original_and_complete_inventory(self):
        self.assertEqual(hashlib.sha256(self.old_bytes).hexdigest(), OLD_SHA)
        manifest = json.loads((OLD/"package-v1/manifest.json").read_text())["files"]
        expected = {name for name in manifest if name.startswith("source/")}
        actual = {p.relative_to(ROOT).as_posix() for p in (ROOT/"source").rglob("*") if p.is_file()}
        self.assertEqual(len(expected), 11)
        self.assertEqual(actual, expected)
        for name in expected:
            raw = (OLD/name).read_bytes()
            self.assertEqual({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, manifest[name])
            if name != PE:
                self.assertEqual((ROOT/name).read_bytes(), raw)

    def test_exact_reversal_to_original_bytes(self):
        reversed_bytes = reverse_patch(self.new, self.old).encode()
        self.assertEqual(reversed_bytes, self.old_bytes)
        self.assertEqual(hashlib.sha256(reversed_bytes).hexdigest(), OLD_SHA)

    def test_float_and_completion_bodies_unchanged(self):
        for direction in ("west", "east"):
            self.assertEqual(state_body(self.new, direction, 2, 4), state_body(self.old, direction, 2, 4))
        # Full reversal proves every receiver/numerical/resource path outside the four regions unchanged.
        self.assertEqual(reverse_patch(self.new, self.old), self.old)

    def test_exact_row_buffer_mapping(self):
        self.assertIn("y_rows_west_scratch[i] = if (buffer == 0) y_rows_west_buf[start + i]\n"
                      "                               else y_rows_north_buf[start + i];", self.new)
        self.assertIn("y_rows_east_scratch[i] = if (buffer == 0) y_rows_east_buf[start + i]\n"
                      "                               else y_rows_south_buf[start + i];", self.new)
        self.assertIn("@as(u32, offset) + @as(u32, length) <= @as(u32, max_local_nnz_rows)", self.new)
        self.assertIn("buffer > 1 or offset < 0 or length > max_local_nnz_rows", self.new)

    def test_single_direction_specific_send(self):
        for direction, ut in (("west", 2), ("east", 3)):
            body = state_body(self.new, direction, 1, 2)
            self.assertEqual(body.count("@mov16("), 1)
            self.assertIn(f"prepare_{direction}_row_scratch(curr_tx_{direction}_buf, length, offset)", body)
            self.assertIn(f"@set_dsd_length(y_rows_{direction}_scratch_dsd, length)", body)
            self.assertIn(f".ut_id = @get_ut_id({ut})", body)
            self.assertIn(f"if (length == 0) {{ @activate(tx_{direction}); return; }}", body)
            self.assertNotIn("@increment_dsd_offset", body)
            self.assertNotIn("@mov32", body)
            self.assertLess(body.index("prepare_"), body.index("@set_dsd_length"))

    def test_all_valid_capacity24_slices(self):
        arrays = {name: [1000*k+i for i in range(24)] for k, name in enumerate(("west", "north", "east", "south"))}
        checks = 0
        for direction in ("west", "east"):
            for buffer in (0, 1):
                source = {("west", 0): "west", ("west", 1): "north",
                          ("east", 0): "east", ("east", 1): "south"}[direction, buffer]
                for offset in range(25):
                    for length in range(25-offset):
                        result = copy_model(direction, buffer, length, offset, arrays)
                        self.assertEqual(result, arrays[source][offset:offset+length])
                        self.assertEqual(len(result), length)
                        checks += 1
        self.assertEqual(checks, 1300)

    def test_invalid_guard_prevents_reads(self):
        class Trap:
            def __getitem__(self, key):
                raise AssertionError("Invalid access escaped guard")
        arrays = Trap()
        cases = ((2, 1, 0), (65535, 1, 0), (0, 1, -1), (0, 25, 0),
                 (0, 1, 24), (1, 24, 1), (1, 65535, 32767), (1, 1, 32767))
        for direction in ("west", "east"):
            for buffer, length, offset in cases:
                with self.assertRaisesRegex(ValueError, "before any source read"):
                    copy_model(direction, buffer, length, offset, arrays)


if __name__ == "__main__":
    unittest.main()
