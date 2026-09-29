"""Read-only, SDK-free descriptive comparison of preserved v2/v3 ELF images.

Authenticates every inspected ELF against its supplied retrieval manifest. This
does not authenticate the origin of that manifest, validate an archive, rerun
science, establish stack bounds, or attribute observed cycles to code size.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import unittest


ARMS = {"r1-off": 105, "r3-off": 35, "r3-on": 35, "r1-on": 105}
FUNCTIONS = ("fused_spmv", "advance_collective", "spmv_profile_begin", "spmv_profile_finish")
REMOTE_PREFIX = "/home/ubuntu/qeq-spmv-profile-20260909-"
SECTION = struct.Struct("<IIQQQQIIQQ")
SYMBOL = struct.Struct("<IBBHQQ")
HEADER = struct.Struct("<HHIQQQIHHHHHH")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_json_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def span(data, offset, size, label):
    require(isinstance(offset, int) and isinstance(size, int) and
            offset >= 0 and size >= 0 and offset + size <= len(data),
            f"Out-of-bounds {label}")
    return data[offset:offset + size]


def string_at(table, offset, label):
    require(0 <= offset < len(table), f"Out-of-bounds string offset: {label}")
    end = table.find(b"\0", offset)
    require(end >= 0, f"Unterminated string: {label}")
    return table[offset:end].decode("utf-8", errors="strict")


def parse_elf(data):
    """Parse ELF64LE sections and exact named function symbols without execution."""
    require(len(data) >= 64 and data[:7] == b"\x7fELF\x02\x01\x01",
            "Expected ELF64 little-endian version 1")
    header = HEADER.unpack_from(data, 16)
    require(header[2] == 1 and header[7] == 64, "Unsupported ELF header")
    shoff, shentsize, shnum, shstrndx = header[5], header[10], header[11], header[12]
    require(shentsize == SECTION.size and shnum > 0 and 0 < shstrndx < shnum,
            "Invalid or unsupported extended section numbering")
    span(data, shoff, shentsize * shnum, "section table")
    rows = [SECTION.unpack_from(data, shoff + i * shentsize) for i in range(shnum)]
    require(rows[shstrndx][1] == 3, "Section-name table is not SHT_STRTAB")
    names = span(data, rows[shstrndx][4], rows[shstrndx][5], "section-name table")
    sections = []
    for index, row in enumerate(rows):
        name = string_at(names, row[0], f"section {index}")
        if row[1] != 8:  # SHT_NOBITS occupies memory, not file payload.
            span(data, row[4], row[5], f"section {index} {name}")
        sections.append({"index": index, "name": name, "type": row[1],
                         "flags": row[2], "address": row[3], "bytes": row[5]})
    text = [s for s in sections if s["name"] == ".text"]
    require(len(text) <= 1, "Ambiguous multiple .text sections")
    if text:
        row = rows[text[0]["index"]]
        require(row[1] != 8, ".text cannot be SHT_NOBITS")
        text_info = {**text[0], "present": True,
                     "sha256": digest(span(data, row[4], row[5], ".text"))}
    else:
        text_info = {"present": False, "bytes": None, "sha256": None}

    records = {name: [] for name in FUNCTIONS}
    symbol_tables = []
    for table_index, row in enumerate(rows):
        if row[1] not in (2, 11):  # SHT_SYMTAB / SHT_DYNSYM
            continue
        require(row[9] == SYMBOL.size and row[5] % SYMBOL.size == 0,
                f"Invalid symbol entry size: section {table_index}")
        require(0 < row[6] < len(rows) and rows[row[6]][1] == 3,
                f"Invalid symbol string-table link: section {table_index}")
        linked = rows[row[6]]
        strings = span(data, linked[4], linked[5], "symbol string table")
        symbol_tables.append({"section_index": table_index,
                              "name": sections[table_index]["name"],
                              "entries": row[5] // SYMBOL.size})
        for offset in range(row[4], row[4] + row[5], SYMBOL.size):
            name_offset, info, other, section_index, value, size = SYMBOL.unpack_from(data, offset)
            name = string_at(strings, name_offset, f"symbol at {offset}")
            require(section_index < shnum or section_index >= 0xff00,
                    f"Invalid symbol section index: {name}")
            if info & 15 != 2 or name not in records:
                continue
            ordinary_definition = 0 < section_index < shnum
            records[name].append({"table": sections[table_index]["name"],
                                  "binding": info >> 4, "visibility": other & 3,
                                  "section_index": section_index,
                                  "section": sections[section_index]["name"] if ordinary_definition else None,
                                  "defined_in_section": ordinary_definition,
                                  "value": value, "bytes": size})
    functions = {}
    for name in FUNCTIONS:
        # A symbol present in both tables is one definition, not double code size.
        definitions = sorted({(r["section_index"], r["value"], r["bytes"])
                              for r in records[name] if r["defined_in_section"]})
        functions[name] = {"present": bool(records[name]),
                           "defined_count": len(definitions),
                           "size_bytes": definitions[0][2] if len(definitions) == 1 else None,
                           "records": records[name]}
    return {"text": text_info, "functions": functions,
            "symbol_tables": symbol_tables, "sections": sections}


def safe_relative(value):
    require(isinstance(value, str) and value and "\\" not in value and ":" not in value,
            "Invalid manifest path")
    path = PurePosixPath(value)
    require(bool(path.parts) and not path.is_absolute() and all(p not in ("", ".", "..") for p in path.parts)
            and path.as_posix() == value, f"Unsafe/noncanonical manifest path: {value}")
    return path


def checked_file(root, relative):
    current = root
    for part in safe_relative(relative).parts:
        current = current / part
        require(not current.is_symlink(), f"Symlink input refused: {current}")
    require(current.is_file() and current.resolve().is_relative_to(root),
            f"Missing or escaping input file: {relative}")
    return current


def inspect_evidence(root, version):
    require(version in ("v2", "v3"), "Unknown evidence version")
    require(not root.is_symlink(), "Symlink evidence root refused")
    root = root.resolve(strict=True)
    manifest_path = checked_file(root, "retrieval_manifest.json")
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes, object_pairs_hook=unique_json_pairs)
    require(manifest.get("root") == REMOTE_PREFIX + version, "Unexpected retrieval namespace")
    require(isinstance(manifest.get("files"), list), "Missing retrieval file inventory")
    inventory = {}
    for item in manifest["files"]:
        require(isinstance(item, dict), "Invalid retrieval file record")
        relative = item.get("path")
        safe_relative(relative)
        require(relative not in inventory, f"Duplicate manifest path: {relative}")
        require(type(item.get("bytes")) is int and item["bytes"] >= 0,
                f"Invalid file size: {relative}")
        require(isinstance(item.get("sha256"), str) and
                re.fullmatch(r"[0-9a-f]{64}", item["sha256"]),
                f"Invalid SHA-256: {relative}")
        inventory[relative] = item
    arms = {}
    for arm, count in ARMS.items():
        prefix = f"builds/{arm}/bin/"
        expected = {f"{prefix}out_{rank}_0.elf" for rank in range(count)}
        listed = {p for p in inventory if p.startswith(prefix) and p.endswith(".elf")}
        require(listed == expected, f"Unexpected manifested PE ELF inventory: {arm}")
        bin_path = root / "builds" / arm / "bin"
        require(bin_path.is_dir() and not bin_path.is_symlink(), f"Invalid bin directory: {arm}")
        actual = {p.relative_to(root).as_posix() for p in bin_path.rglob("*.elf")}
        require(actual == expected, f"Actual/manifested PE ELF inventory differs: {arm}")
        per_pe = []
        for rank in range(count):
            relative = f"{prefix}out_{rank}_0.elf"
            data = checked_file(root, relative).read_bytes()
            record = inventory[relative]
            sha = digest(data)
            require(len(data) == record["bytes"] and sha == record["sha256"],
                    f"ELF size/hash mismatch: {version}/{relative}")
            per_pe.append({"image_index": rank, "file": relative,
                           "file_bytes": len(data), "file_sha256": sha, **parse_elf(data)})
        arms[arm] = per_pe
    return {"evidence_root": str(root), "retrieval_root": manifest["root"],
            "retrieval_manifest_sha256": digest(manifest_bytes),
            "manifested_file_count": len(inventory),
            "authenticated_elf_count": sum(ARMS.values()), "arms": arms}


def distribution(values):
    values = list(values)
    counts = Counter(values)
    return {"count": len(values), "min": min(values) if values else None,
            "max": max(values) if values else None, "sum": sum(values),
            "mean": sum(values) / len(values) if values else None,
            "histogram": [{"bytes": size, "images": counts[size]} for size in sorted(counts)]}


def summarize(images):
    funcs = {}
    for name in FUNCTIONS:
        values = [image["functions"][name] for image in images]
        funcs[name] = {"present_images": sum(v["present"] for v in values),
                       "absent_images": sum(not v["present"] for v in values),
                       "undefined_or_special_only_images": sum(v["present"] and v["defined_count"] == 0 for v in values),
                       "single_defined_images": sum(v["defined_count"] == 1 for v in values),
                       "multiple_defined_images": sum(v["defined_count"] > 1 for v in values),
                       "size_bytes": distribution(v["size_bytes"] for v in values if v["size_bytes"] is not None)}
    return {"images": len(images),
            "text_present_images": sum(i["text"]["present"] for i in images),
            "text_bytes": distribution(i["text"]["bytes"] for i in images if i["text"]["present"]),
            "functions": funcs}


def compare(v2, v3):
    arms = {}
    for arm, count in ARMS.items():
        before, after = v2["arms"][arm], v3["arms"][arm]
        require(len(before) == len(after) == count, f"Image-count mismatch: {arm}")
        pairs = list(zip(before, after))
        require(all(a["file"] == b["file"] for a, b in pairs), f"Unpaired filenames: {arm}")
        arms[arm] = {
            "v2": summarize(before), "v3": summarize(after),
            "paired_text_delta_bytes_v3_minus_v2": distribution(
                b["text"]["bytes"] - a["text"]["bytes"] for a, b in pairs
                if a["text"]["present"] and b["text"]["present"]),
            "paired_text_identical_images": sum(a["text"]["present"] and b["text"]["present"] and
                                                a["text"]["sha256"] == b["text"]["sha256"] for a, b in pairs),
            "paired_function_delta_bytes_v3_minus_v2": {
                name: distribution(b["functions"][name]["size_bytes"] - a["functions"][name]["size_bytes"]
                                   for a, b in pairs if a["functions"][name]["size_bytes"] is not None
                                   and b["functions"][name]["size_bytes"] is not None)
                for name in FUNCTIONS},
            "representative_out_0_0": {"v2": before[0], "v3": after[0]},
        }
    return arms


def ensure_output(output, roots):
    resolved = output.resolve()
    require(not output.exists() and not output.is_symlink(), f"Output already exists: {output}")
    require(output.parent.is_dir(), "Output parent directory must already exist")
    require(all(not resolved.is_relative_to(root.resolve()) for root in roots),
            "Output must be outside both evidence directories")


def synthetic_elf(symbol_name="fused_spmv", symbol_type=2):
    """Small in-memory ELF fixture; never a compiler or device correctness test."""
    strings = b"\0" + symbol_name.encode() + b"\0"
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
    payloads = [b"", b"\x01\x02\x03\x04", b"\0" * 24 + SYMBOL.pack(1, symbol_type, 0, 1, 0x100, 4), strings, names]
    offsets, cursor = [], 64
    for payload in payloads:
        offsets.append(cursor)
        cursor += len(payload)
    header = b"\x7fELF\x02\x01\x01" + b"\0" * 9 + HEADER.pack(2, 0, 1, 0, 0, cursor, 0, 64, 0, 0, 64, 5, 4)
    rows = [(0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 6, 0x100, offsets[1], 4, 0, 0, 1, 0),
            (7, 2, 0, 0, offsets[2], len(payloads[2]), 3, 1, 8, 24),
            (15, 3, 0, 0, offsets[3], len(strings), 0, 0, 1, 0),
            (23, 3, 0, 0, offsets[4], len(names), 0, 0, 1, 0)]
    return header + b"".join(payloads) + b"".join(SECTION.pack(*r) for r in rows)


class SelfTests(unittest.TestCase):
    def test_exact_function_and_text(self):
        result = parse_elf(synthetic_elf())
        self.assertEqual(result["text"]["bytes"], 4)
        self.assertEqual(result["functions"]["fused_spmv"]["size_bytes"], 4)
        self.assertFalse(result["functions"]["spmv_profile_begin"]["present"])

    def test_non_function_and_similar_name_are_not_exact_function(self):
        self.assertFalse(parse_elf(synthetic_elf(symbol_type=1))["functions"]["fused_spmv"]["present"])
        self.assertFalse(parse_elf(synthetic_elf("fused_spmv.clone"))["functions"]["fused_spmv"]["present"])

    def test_missing_symbol_table_is_reported_not_interpreted(self):
        data = bytearray(synthetic_elf())
        shoff = HEADER.unpack_from(data, 16)[5]
        struct.pack_into("<I", data, shoff + 2 * 64 + 4, 1)
        self.assertEqual(parse_elf(data)["symbol_tables"], [])

    def test_unsupported_or_truncated_elf(self):
        for data in (b"", synthetic_elf()[:63], b"BAD!" + synthetic_elf()[4:], synthetic_elf()[:-1]):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                parse_elf(data)

    def test_out_of_bounds_section(self):
        data = bytearray(synthetic_elf())
        shoff = HEADER.unpack_from(data, 16)[5]
        struct.pack_into("<Q", data, shoff + 64 + 24, len(data) + 1)
        with self.assertRaises(ValueError):
            parse_elf(data)

    def test_bad_symbol_link_and_entry_size(self):
        for field, fmt, value in ((40, "<I", 1), (56, "<Q", 12)):
            data = bytearray(synthetic_elf())
            shoff = HEADER.unpack_from(data, 16)[5]
            struct.pack_into(fmt, data, shoff + 2 * 64 + field, value)
            with self.subTest(field=field), self.assertRaises(ValueError):
                parse_elf(data)

    def test_bad_symbol_name_offset(self):
        data = bytearray(synthetic_elf())
        struct.pack_into("<I", data, 64 + 4 + 24, 0xffff)
        with self.assertRaises(ValueError):
            parse_elf(data)

    def test_unterminated_string(self):
        with self.assertRaises(ValueError):
            string_at(b"abc", 0, "test")

    def test_safe_paths(self):
        for value in (".", "/x", "../x", "a/../b", "a\\b", "C:/x", "a//b", "./x", "a/"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                safe_relative(value)
        self.assertEqual(str(safe_relative("builds/r1-on/bin/out_0_0.elf")), "builds/r1-on/bin/out_0_0.elf")

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            json.loads('{"x":1,"x":2}', object_pairs_hook=unique_json_pairs)

    def test_distribution_retains_missing_denominator(self):
        self.assertEqual(distribution([])["count"], 0)
        self.assertIsNone(distribution([])["mean"])
        self.assertEqual(distribution([4, 4, 8])["histogram"], [{"bytes": 4, "images": 2}, {"bytes": 8, "images": 1}])

    def test_undefined_symbol_has_no_defined_size(self):
        data = bytearray(synthetic_elf())
        struct.pack_into("<H", data, 64 + 4 + 24 + 6, 0)
        result = parse_elf(data)
        self.assertTrue(result["functions"]["fused_spmv"]["present"])
        self.assertIsNone(result["functions"]["fused_spmv"]["size_bytes"])
        self.assertEqual(summarize([result])["functions"]["fused_spmv"]["undefined_or_special_only_images"], 1)

    def test_paired_comparison_does_not_treat_absence_as_zero(self):
        arms = {}
        for arm, count in ARMS.items():
            arms[arm] = [{"file": f"builds/{arm}/bin/out_{i}_0.elf", **parse_elf(synthetic_elf())}
                         for i in range(count)]
        result = compare({"arms": arms}, {"arms": arms})
        self.assertEqual(result["r3-on"]["paired_text_delta_bytes_v3_minus_v2"]["sum"], 0)
        self.assertEqual(result["r3-on"]["paired_text_identical_images"], 35)
        self.assertEqual(result["r3-on"]["paired_function_delta_bytes_v3_minus_v2"]["spmv_profile_begin"]["count"], 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v2-evidence", type=Path)
    parser.add_argument("--v3-evidence", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        require(not any((args.v2_evidence, args.v3_evidence, args.output)), "Self-test accepts no evidence/output paths")
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SelfTests))
        raise SystemExit(0 if result.wasSuccessful() else 1)
    require(all((args.v2_evidence, args.v3_evidence, args.output)), "All evidence and output paths are required")
    roots = [args.v2_evidence, args.v3_evidence]
    require(roots[0].resolve() != roots[1].resolve(), "Evidence roots must differ")
    ensure_output(args.output, roots)
    v2 = inspect_evidence(roots[0], "v2")
    v3 = inspect_evidence(roots[1], "v3")
    report = {"schema": "qeq-spmv-profile-elf-comparison-v1", "status": "descriptive-comparison-complete",
              "script_sha256": digest(Path(__file__).read_bytes()),
              "scope": "ELF bytes and exact STT_FUNC symbols; no SDK/compiler/runtime/science execution",
              "manifest_authentication_scope": "All 280 PE ELF inputs per campaign checked against their supplied retrieval manifest; other files and archive origins are not revalidated.",
              "interpretation_limits": [
                  "This descriptive diagnostic adds no acceptance gate to the profiling campaign.",
                  "Symbol size and .text differences do not establish cycle costs, inlining decisions, or causes of profiling overhead.",
                  "Absent exact function symbols can reflect inlining, stripping, naming, or other compilation choices; absence alone does not prove which occurred.",
                  "Only unique ordinary-section definitions enter function-size distributions; absent, undefined, and multiple definitions are counted separately.",
                  "Paired image filenames use this campaign's qualified 105/35-image inventory; this is not a general physical-tile ELF decoder.",
                  "Section addresses/sizes are descriptive and are not a stack, memory-fit, or resource-liveness proof."],
              "comparison": compare(v2, v3), "v2": v2, "v3": v3}
    # Recheck destination after all reads. Exclusive creation remains authoritative.
    ensure_output(args.output, roots)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"status": report["status"], "output": str(args.output.resolve()),
                      "authenticated_elf_inputs": 560}, indent=2))


if __name__ == "__main__":
    main()
