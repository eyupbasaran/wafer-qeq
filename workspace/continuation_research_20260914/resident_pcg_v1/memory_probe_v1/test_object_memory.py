"""Synthetic generic ELF tests; no compilation or scientific execution."""
import copy
import hashlib
import struct
import unittest
from pathlib import Path
from unittest import mock

import object_memory as m


def fixture(owner=0, text_extra=0, alias=False, unknown=False, duplicate=False,
            relocate_matrix=False, relocate_data=False, common=False):
    """Create a minimal ET_REL with known bytes and real section-relative symbols."""
    arrays = {name: bytes(((owner + j + i) % 251 + 1 for j in range(size)))
              for i, (name, size) in enumerate(m.MATRIX.items())}
    section_names = ['', '.text', '.data', '.bss', '.matrix', '.strtab', '.symtab', '.shstrtab']
    if relocate_matrix or relocate_data:
        section_names.append('.rela.matrix' if relocate_matrix else '.rela.data')
    ns = bytearray(b'\0')
    nameidx = {}
    for name in section_names[1:]:
        nameidx[name] = len(ns)
        ns.extend(name.encode() + b'\0')
    strs = bytearray(b'\0')
    syms = bytearray(bytes(24))
    def symbol(name, kind, sec, offset, size):
        idx = len(strs)
        strs.extend(name.encode() + b'\0')
        syms.extend(struct.pack('<IBBHQQ', idx, kind, 0, sec, offset, size))
    matrix = bytearray(b'PREFIX')
    for i, (name, raw) in enumerate(arrays.items()):
        spelling = '$$csl_base_address$$%d$$%s' % (i + 90, name) if alias else name
        if unknown and i == 0:
            spelling = 'invented_prefix.' + name
        symbol(spelling, 1, 4, len(matrix), len(raw))
        if duplicate and i == 0:
            symbol(name, 1, 4, len(matrix) + 1, len(raw))
        matrix.extend(raw)
    symbol('large_function', 2, 1, 0, 20 + text_extra)
    symbol('small_function', 2, 1, 20 + text_extra, 4)
    symbol('mutable_word', 1, 2, 0, 4)
    symbol('scratch', 1, 3, 0, 32)
    if common:
        symbol('common_buffer', 1, 0xfff2, 8, 96)
    payloads = [b'', bytes(24 + text_extra), bytes(16), b'', bytes(matrix), bytes(strs), bytes(syms), bytes(ns)]
    kinds = [0, 1, 1, 8, 1, 3, 2, 3]
    flags = [0, 6, 3, 3, 3, 0, 0, 0]
    aligns = [0, 4, 4, 8, 2, 1, 8, 1]
    links = [0, 0, 0, 0, 0, 0, 5, 0]
    infos = [0, 0, 0, 0, 0, 0, len(syms) // 24, 0]
    ents = [0, 0, 0, 0, 0, 0, 24, 0]
    if relocate_matrix or relocate_data:
        site = 0 if relocate_matrix == 'before' or not relocate_matrix else 6
        payloads.append(struct.pack('<QQq', site, (1 << 32) | 7, 0))
        kinds.append(4); flags.append(0); aligns.append(8)
        links.append(6); infos.append(4 if relocate_matrix else 2); ents.append(24)
    blob = bytearray(bytes(64))
    headers = []
    for i, payload in enumerate(payloads):
        if i == 0:
            headers.append((0,) * 10)
            continue
        align = aligns[i]
        blob.extend(bytes((-len(blob)) % align))
        offset = len(blob)
        blob.extend(payload)
        size = 32 if i == 3 else len(payload)
        headers.append((nameidx[section_names[i]], kinds[i], flags[i], 0, offset, size,
                        links[i], infos[i], align, ents[i]))
    blob.extend(bytes((-len(blob)) % 8))
    shoff = len(blob)
    for header in headers:
        blob.extend(struct.pack('<IIQQQQIIQQ', *header))
    blob[:16] = b'\x7fELF\x02\x01\x01' + bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH', blob, 16, 1, 62, 1, 0, 0, shoff, 0, 64, 0, 0, 64, len(headers), 7)
    aggregate = hashlib.sha256(b''.join(arrays.values())).hexdigest()
    tile = dict(owner=owner, x=owner % 40, y=owner // 40, payload_sha256=aggregate,
                arrays={name: m.identity(raw) for name, raw in arrays.items()})
    return bytes(blob), {aggregate: tile}


class ObjectMemoryTests(unittest.TestCase):
    def test_sections_and_symbols_accounted(self):
        data, index = fixture()
        r = m.inspect_object(data, 'misleading-owner-999.o', index)
        self.assertEqual(r['owner'], 0)
        self.assertEqual(r['category_bytes'], dict(code=24, initialized_data=8998, bss=32))
        self.assertEqual(r['raw_allocated_section_bytes'], 9054)
        self.assertEqual(r['raw_sum_minus_capacity_bytes'], 9054 - 49152)
        self.assertEqual(r['maximum_section_alignment'], 8)
        self.assertEqual([s['bytes'] for s in r['function_symbols']], [20, 4])
        self.assertEqual(r['object_symbols'][0]['bytes'], 5520)
        self.assertIsNone(r['linked_endpoint'])
        self.assertFalse(r['linked_fit_proven'])

    def test_csl_observed_alias_attribution(self):
        data, index = fixture(owner=519, alias=True)
        self.assertEqual(m.inspect_object(data, 'arbitrary.o', index)['owner'], 519)

    def test_symbol_offsets_do_not_subtract_section_address(self):
        data, index = fixture()
        b = bytearray(data)
        soff = struct.unpack_from('<Q', b, 40)[0]
        struct.pack_into('<Q', b, soff + 4 * 64 + 16, 0x2000)
        r = m.inspect_object(bytes(b), 'relative.o', index)
        self.assertEqual(r['matrix']['objects']['mat_vals_buf']['section_offset'], 6)

    def test_unknown_matrix_name_rejected(self):
        data, index = fixture(unknown=True)
        with self.assertRaisesRegex(ValueError, 'Missing exact matrix symbol'):
            m.inspect_object(data, 'owner0.o', index)

    def test_duplicate_matrix_backing_rejected(self):
        data, index = fixture(duplicate=True)
        with self.assertRaisesRegex(ValueError, 'Distinct duplicate'):
            m.inspect_object(data, 'owner0.o', index)

    def test_tampered_payload_rejected(self):
        data, index = fixture()
        parsed = m.parse_rel(data)
        b = bytearray(data)
        b[parsed['sections'][4]['file_offset'] + 6] ^= 1
        with self.assertRaisesRegex(ValueError, 'Payload must identify'):
            m.inspect_object(bytes(b), 'owner0.o', index)

    def test_individual_hash_must_match_too(self):
        data, index = fixture()
        next(iter(index.values()))['arrays']['local_nnz']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Exact nine-array match'):
            m.inspect_object(data, 'owner0.o', index)

    def test_unknown_owner_rejected(self):
        data, index = fixture(owner=22)
        with self.assertRaisesRegex(ValueError, 'selected authored owner'):
            m.inspect_object(data, 'owner0.o', index)

    def test_matrix_relocation_rejected(self):
        data, index = fixture(relocate_matrix=True)
        with self.assertRaisesRegex(ValueError, 'inside raw matrix array'):
            m.inspect_object(data, 'owner0.o', index)

    def test_same_section_other_relocation_keeps_raw_diagnostic_uncertain(self):
        data, index = fixture(relocate_matrix='before')
        r = m.inspect_object(data, 'owner0.o', index)
        self.assertEqual(r['owner'], 0)
        self.assertFalse(r['matrix']['matrix_relocation_safety_verified'])
        self.assertFalse(r['matrix']['postlink_coefficient_identity_verified'])
        self.assertEqual(r['matrix']['matrix_section_relocations'][0]['section_offset'], 0)
        self.assertFalse(r['matrix']['relocation_write_widths_known'])

    def test_other_section_relocation_reported(self):
        data, index = fixture(relocate_data=True)
        r = m.inspect_object(data, 'owner0.o', index)
        self.assertEqual(r['relocation_count'], 1)
        self.assertTrue(r['matrix']['matrix_relocation_safety_verified'])
        self.assertFalse(r['matrix']['postlink_coefficient_identity_verified'])

    def test_common_not_silently_added_to_raw_sections(self):
        data, index = fixture(common=True)
        r = m.inspect_object(data, 'owner0.o', index)
        self.assertEqual(r['common_symbols'][0]['bytes'], 96)
        self.assertEqual(r['raw_allocated_section_bytes'], 9054)

    def test_paired_deltas_and_exact_matrix(self):
        base, pilot = [], []
        for owner in m.SELECTED:
            a, index = fixture(owner)
            b, _ = fixture(owner, text_extra=128)
            base.append(m.inspect_object(a, 'baseline.o', index))
            pilot.append(m.inspect_object(b, 'pilot.o', index))
        pairs = m.compare(base, pilot)
        self.assertEqual([r['owner'] for r in pairs], list(m.SELECTED))
        self.assertTrue(all(r['raw_allocated_bytes_delta'] == 128 for r in pairs))
        self.assertTrue(all(r['section_bytes']['.text']['delta'] == 128 for r in pairs))
        pilot[0]['matrix']['payload_sha256'] = 'f' * 64
        with self.assertRaisesRegex(ValueError, 'Paired exact matrix'):
            m.compare(base, pilot)

    def test_duplicate_owner_inventory_rejected(self):
        data, index = fixture()
        with mock.patch.object(m, 'read_regular', return_value=data):
            with self.assertRaisesRegex(ValueError, 'Exactly one payload-authenticated'):
                m.inspect_set([Path('one.o')] * 4, index)

    def test_raw_over_capacity_is_not_linked_overflow_claim(self):
        data, index = fixture(text_extra=50000)
        r = m.inspect_object(data, 'large.o', index)
        self.assertTrue(r['raw_sum_exceeds_capacity'])
        self.assertGreater(r['raw_sum_minus_capacity_bytes'], 0)
        self.assertIsNone(r['linked_overflow_bytes'])
        self.assertFalse(r['linked_fit_proven'])

    def test_wrong_elf_shapes_rejected(self):
        data, _ = fixture()
        for position, value in ((4, 1), (5, 2), (6, 0), (16, 2)):
            b = bytearray(data); b[position] = value
            with self.subTest(position=position), self.assertRaises(ValueError):
                m.parse_rel(bytes(b))
        with self.assertRaises(ValueError):
            m.parse_rel(data[:-40])

    def test_section_alignment_rejected(self):
        data, _ = fixture()
        b = bytearray(data)
        soff = struct.unpack_from('<Q', b, 40)[0]
        struct.pack_into('<Q', b, soff + 64 + 48, 3)
        with self.assertRaisesRegex(ValueError, 'Power-of-two'):
            m.parse_rel(bytes(b))

    def test_pinned_frozen_manifest_structure_readonly(self):
        raw = m.read_regular(m.MANIFEST)
        index = m.manifest_index(raw)
        self.assertEqual(len(index), 1000)
        self.assertEqual({t['owner'] for t in index.values()}, set(range(1000)))
        with self.assertRaisesRegex(ValueError, 'manifest hash'):
            m.manifest_index(raw + b' ')

    def test_existing_linked_baseline_rejected(self):
        path = m.WORKSPACE / 'continuation_research_20260912/full3000_operator_v1/permutation-compile-v1/retrieved/build/bin/out_0_0.elf'
        with self.assertRaisesRegex(ValueError, 'ET_REL required'):
            m.parse_rel(m.read_regular(path))


if __name__ == '__main__':
    unittest.main()
