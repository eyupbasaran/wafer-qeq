"""Source identity/diff and scratch oracle checks; no compiler or simulator."""
import hashlib
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "horizontal_framing_replay_v1/device"
PINS = {"pe_replay.csl": "4a187058a7cdcc58d37be1529eec78e81c621c6335165db838fd35feb91a28ac",
        "layout_halo.csl": "78c191bf917bc56cc50cafc16b186f5eb9c544932c6fead73cecd7bff2431d41"}


def function(text, name):
    start = text.index("fn " + name + "(")
    brace = text.index("{", start)
    depth = 1
    for end in range(brace+1, len(text)):
        depth += (text[end] == "{") - (text[end] == "}")
        if depth == 0:
            return text[start:end+1]
    raise ValueError("Unclosed function")


def strip_scratch(text):
    return re.sub(r"(?m)^[ \t]*// SCRATCH_BEGIN ([a-z_]+)\n[\s\S]*?^[ \t]*// SCRATCH_END \1\n", "", text)


def old_original_extents(text):
    original = ('fn load_tx_payload(length: u16) void {\n'
                '  @load_to_dsr(tx_dsr, tx_fab, .{ .async = true, .activate = TX_TASK, .ut_id = @get_ut_id(2) });\n}')
    text = text.replace(function(text, "load_tx_payload"), original)
    for array in ("rows0_dsd", "rows1_dsd", "vals0_dsd", "vals1_dsd"):
        old = ('    if (mode == 0) {\n'
               f'      @load_to_dsr(rx_mem_dsr, {array});\n'
               '    } else {\n'
               f'      const equal_mem = @set_dsd_length({array}, length);\n'
               '      @load_to_dsr(rx_mem_dsr, equal_mem);\n'
               '    }')
        if old not in text:
            raise ValueError("Expected receiver extent arm not found")
        text = text.replace(old, f'    @load_to_dsr(rx_mem_dsr, {array});')
    return text.replace('// One source and one sink, four varying coaches, original/equal-extents arms.',
                        '// One source and one sink, original-offset/zero-offset-row-scratch arms.').replace(
        '// epoch,mode0 original/mode1 equal payload extents',
        '// epoch,mode0 original rows/mode1 zero-offset scratch rows').replace(
        '// Mode0 retains native fabout extent1; only mode1 matches payload extent.',
        '// Original fabric-output extent1 is fixed in both arms.')


def scratch_reference():
    source = list(range(23, -1, -1))
    return [source[offset:offset+length] + [65535]*(24-length)
            for length, offset in ((11, 0), (12, 3), (9, 1), (7, 2))]


def require_scratch(actual):
    if actual != scratch_reference():
        raise ValueError("Scratch prefix/tail mismatch")


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pe = (ROOT / "device/pe_replay.csl").read_text()
        cls.old = (OLD / "pe_replay.csl").read_text()
        cls.layout = (ROOT / "device/layout_halo.csl").read_text()

    def test_preserved_sources(self):
        for name, expected in PINS.items():
            self.assertEqual(hashlib.sha256((OLD/name).read_bytes()).hexdigest(), expected)

    def test_exact_allowed_diff(self):
        self.assertEqual(strip_scratch(self.pe), old_original_extents(self.old))
        self.assertEqual(strip_scratch(self.layout), (OLD/"layout_halo.csl").read_text())

    def test_float_path_unchanged(self):
        self.assertEqual(function(self.pe, "send_vals"), function(self.old, "send_vals"))
        self.assertNotIn("mode", function(self.pe, "receive_vals"))
        self.assertNotIn("mode", function(self.pe, "receive_rows"))
        self.assertNotIn("equal_fab", self.pe)

    def test_one_mode_selected_operand(self):
        self.assertEqual(self.pe.count("if (mode == 1)"), 1)
        self.assertIn("if (mode == 1)", function(self.pe, "send_rows"))
        self.assertIn("@set_dsd_length(row_scratch_dsd, length)", function(self.pe, "send_rows"))
        self.assertNotIn("@increment_dsd_offset", function(self.pe, "prepare_row_scratch"))

    def test_common_preparation_capture_and_lifetime(self):
        prepare = function(self.pe, "prepare_buffer")
        self.assertEqual(prepare.count("prepare_row_scratch();"), 1)
        self.assertNotIn("mode", prepare)
        self.assertIn("row_scratch[i] = 65535", function(self.pe, "prepare_row_scratch"))
        self.assertIn("rows0[offset + i] else rows1[offset + i]", function(self.pe, "prepare_row_scratch"))
        tx = self.pe[self.pe.index("task tx_step"):self.pe.index("task rx_step")]
        self.assertLess(tx.index("capture_row_scratch();"), tx.index("record_step(0,"))
        self.assertEqual(tx.count("capture_row_scratch();"), 1)
        self.assertEqual(function(self.pe, "finish_coach"), function(self.old, "finish_coach"))

    def test_ranges_and_counts(self):
        for length, offset in ((11, 0), (12, 3), (9, 1), (7, 2)):
            self.assertTrue(0 < length <= 24 and 0 <= offset and offset + length <= 24)
            self.assertTrue(all(0 <= offset+i < 24 for i in range(length)))
        self.assertEqual(2*(8+4+96+96+64+96)+8, 736)
        self.assertEqual(self.pe.count("record_step("), 9)
        self.assertEqual(self.pe.count("diag.fmt("), 1)

    def test_scratch_reference_and_mutations(self):
        reference = scratch_reference()
        require_scratch(reference)
        self.assertEqual(reference[1][:12], list(range(20, 8, -1)))
        for coach, index in ((1, 7), (0, 23)):
            mutated = [row[:] for row in reference]
            mutated[coach][index] = 0
            with self.assertRaisesRegex(ValueError, "prefix/tail"):
                require_scratch(mutated)


if __name__ == "__main__":
    unittest.main()
