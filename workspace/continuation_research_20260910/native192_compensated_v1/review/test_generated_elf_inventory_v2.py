"""Synthetic ELF-only regressions; no actual device evidence is loaded."""
import hashlib
import ast
import json
from pathlib import Path
import struct
import tempfile
import unittest

import generated_elf_inventory_v2 as subject


def elf(vaddr=49152, allocated=False):
    data = bytearray(512)
    data[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
    struct.pack_into("<HHIQQQIHHHHHH", data, 16, 2, 0, 1, 0, 64, 256, 0, 64, 56, 1, 64, 3, 1)
    struct.pack_into("<IIQQQQQQ", data, 64, 1, 7, 128, vaddr, 99, 4, 4, 4)
    data[128:132] = bytes((1, 2, 3, 4))
    strings = b"\0.shstrtab\0.note\0"
    data[144:144+len(strings)] = strings
    struct.pack_into("<IIQQQQIIQQ", data, 320, 1, 3, 0, 0, 144, len(strings), 0, 0, 1, 0)
    struct.pack_into("<IIQQQQIIQQ", data, 384, 11, 7, 2 if allocated else 0, 0, 128, 4, 0, 0, 4, 0)
    return bytes(data)


class Parser:
    LIMIT = 49152
    def __init__(self): self.calls = []
    def check_params(self, actual, expected):
        if actual != expected: raise ValueError("params")
    def inspect_elf(self, data, name, compute):
        self.calls.append((name, compute))
        return dict(file=name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), low_memory_end=100)


class Tests(unittest.TestCase):
    def test_unverified_loader_fields_are_reported_not_reinterpreted(self):
        data=bytearray(elf(allocated=True))
        struct.pack_into("<Q",data,64+32,6)
        struct.pack_into("<Q",data,64+40,2)
        report=subject.inventory_auxiliary(bytes(data),"generated/MEMCPY_XY_ROUTES.elf")
        self.assertEqual(report["allocated_section_bytes"],4)
        self.assertFalse(report["loader_semantics_validated"])
        self.assertEqual(len(report["filesz_gt_memsz_program_headers"]),1)
        self.assertEqual(report["filesz_gt_memsz_program_headers"][0]["file_bytes"],6)
        self.assertEqual(report["filesz_gt_memsz_program_headers"][0]["memory_bytes"],2)
        self.assertEqual(report["header_fields"]["phnum"],1)
        self.assertEqual(report["sections"][2]["link"],0)
        # Zero memsz is another raw-field convention, not permission to read
        # outside the file or a fabricated statement of actual loaded bytes.
        struct.pack_into("<Q",data,64+40,0)
        self.assertEqual(subject.inventory_auxiliary(bytes(data),"generated/MEMCPY_XY_ROUTES.elf")["load_memory_bytes"],0)
        struct.pack_into("<Q",data,64+8,510)
        with self.assertRaisesRegex(ValueError,"payload bounds"):
            subject.inventory_auxiliary(bytes(data),"generated/MEMCPY_XY_ROUTES.elf")

    def test_v3_capture_and_arithmetic_path_unchanged(self):
        root=Path(__file__).parent
        old=ast.parse((root/"audit_saved.py").read_text())
        new=ast.parse((root/"audit_saved_v3.py").read_text())
        old_functions={n.name:ast.dump(n) for n in old.body if isinstance(n,ast.FunctionDef)}
        new_functions={n.name:ast.dump(n) for n in new.body if isinstance(n,ast.FunctionDef)}
        self.assertEqual(set(old_functions),set(new_functions))
        for name in set(old_functions)-{"audit"}:
            self.assertEqual(old_functions[name],new_functions[name],name)
        self.assertNotIn("inspect_build(",(root/"audit_saved_v2.py").read_text())
        self.assertEqual(hashlib.sha256((root/"audit_saved.py").read_bytes()).hexdigest(),
                         "a23ab8df5abaa3574e68f25d9ef5111ac8536af7b3a9f4b59a7d8d0380097b84")

    def test_sectionless_loads_remain_visible(self):
        low = subject.inventory_auxiliary(elf(0), "generated/default.elf")
        self.assertEqual(low["allocated_section_bytes"], 0)
        self.assertEqual(low["load_file_bytes"], 4)
        self.assertEqual(len(low["low_address_load_segments"]), 1)
        self.assertFalse(low["sram_fit_claim"])
        high = subject.inventory_auxiliary(elf(63000), "generated/coord.elf")
        self.assertEqual(len(high["high_address_load_segments"]), 1)

    def test_auxiliary_invalid_headers_ranges_and_new_sections(self):
        for data in (elf()[:50],):
            with self.assertRaises(ValueError): subject.inventory_auxiliary(data, "generated/default.elf")
        for offset, value in ((64+8, 510), (40, 500)):
            data = bytearray(elf()); struct.pack_into("<Q", data, offset, value)
            with self.assertRaises(ValueError): subject.inventory_auxiliary(bytes(data), "generated/default.elf")
        with self.assertRaises(ValueError): subject.inventory_auxiliary(elf(), "generated/unknown.elf")

    def fixture(self, root):
        (root / "bin").mkdir(); (root / "generated").mkdir()
        (root / "out.json").write_text(json.dumps({"params":{"p":1}}))
        original=b"unchanged compute image"; (root / "bin/one.elf").write_bytes(original)
        for name in subject.EXTRAS: (root/name).write_bytes(elf(0 if "default" in name else 63000))
        parser=Parser(); rec=parser.inspect_elf(original,"bin/one.elf",True); parser.calls.clear()
        recorded=dict(status="PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO", expected_params={"p":1},
                      sram_limit_bytes=49152, images=[rec], stored_all_images=1, stored_compute_images=1,
                      min_low_memory_end=100, max_low_memory_end=100, limitations=[])
        return parser,recorded

    def test_unchanged_record_full_parser_and_exact_extra_closure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);parser,recorded=self.fixture(root)
            report=subject.recheck(root,recorded,{"p":1},parser,expected_recorded_count=1)
            self.assertEqual(parser.calls,[("bin/one.elf",True)])
            self.assertEqual(report["total_postruntime_elf_files"],4)
            self.assertEqual(len(report["generated_auxiliaries"]),3)
            (root/"generated/unexpected.elf").write_bytes(elf())
            with self.assertRaisesRegex(ValueError,"closure"): subject.recheck(root,recorded,{"p":1},parser,1)

    def test_changed_or_missing_record_and_missing_aux_fail_closed(self):
        for mutation in ("changed", "missing", "aux", "count", "metadata"):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);parser,recorded=self.fixture(root)
                if mutation=="changed": (root/"bin/one.elf").write_bytes(b"changed")
                if mutation=="missing": (root/"bin/one.elf").unlink()
                if mutation=="aux": (root/"generated/coord.elf").unlink()
                if mutation=="count": recorded["stored_all_images"]=2
                if mutation=="metadata": recorded["images"][0]["low_memory_end"]=101
                with self.assertRaises(ValueError): subject.recheck(root,recorded,{"p":1},parser,1)


if __name__ == "__main__": unittest.main()

