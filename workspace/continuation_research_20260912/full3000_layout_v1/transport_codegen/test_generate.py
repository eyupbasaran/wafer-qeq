"""Synthetic coordinate/source tests only; never read actual ownership/matrix."""
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import generate as g


def synthetic_ownership():
    # Construct permutation from source/target vector-chunk coordinates rather
    # than invoking generator.destination or the root's producer implementation.
    dest = [None] * 1000
    for tx in range(40):
        for ty in range(25):
            source = 25 * tx + ty
            dest[source] = ty * 40 + tx
    cycles, remaining = [], set(range(1000))
    while remaining:
        first = min(remaining)
        cycle, owner = [], first
        while owner in remaining:
            remaining.remove(owner)
            cycle.append(owner)
            owner = dest[owner]
        if owner != first:
            raise AssertionError('Synthetic cycle closure')
        cycles.append(cycle)
    phases = [[], [], []]
    fixed = []
    for cycle in cycles:
        if len(cycle) == 1:
            fixed.append(cycle[0])
        else:
            for i in range(len(cycle)):
                phase = 2 if len(cycle) % 2 and i + 1 == len(cycle) else i % 2
                phases[phase].append([cycle[i], cycle[(i + 1) % len(cycle)]])
    return dict(width=40, height=25, words_per_owner=3, destination=dest,
                cycles=cycles, phases=phases, fixed_points=fixed,
                tag=dict(epoch_bits=16, kind_bits=6, owner_bits=10),
                schedule_metrics=dict(
                    cycle_length_histogram={str(k): n for k, n in sorted(Counter(map(len, cycles)).items())},
                    phase_packets=[496, 496, 4], remote_packets=996,
                    application_words_per_packet=4, application_words=3984, fixed_point_count=4))


def parse_emitted_tree(text):
    # Parse the emitted CSL literal branch grammar independently of phase_tree.
    body = text.split('@comptime_assert(owner < 1000);', 1)[1].split('fn get_params', 1)[0].strip()
    if not body.endswith('}'):
        raise AssertionError('Outgoing function closure')
    tokens = re.findall(r'if|else|return|owner|\d+|[(){};<]', body[:-1])
    pos = 0

    def take(want=None):
        nonlocal pos
        token = tokens[pos]
        pos += 1
        if want is not None and token != want:
            raise AssertionError((want, token))
        return token

    def statement():
        if tokens[pos] == 'return':
            take('return'); phase = int(take()); take(';')
            return phase
        take('if'); take('('); take('owner'); take('<')
        cut = int(take()); take(')'); take('{')
        left = statement(); take('}'); take('else'); take('{')
        right = statement(); take('}')
        return cut, left, right

    tree = statement()
    if pos != len(tokens):
        raise AssertionError('Unparsed branch text')
    return tree


def evaluate_tree(tree, owner):
    while isinstance(tree, tuple):
        cut, left, right = tree
        tree = left if owner < cut else right
    return tree


def role(params, phase):
    if params['local_copy']:
        return 0
    return 1 if phase == params['send_phase'] else 2 if phase == params['receive_phase'] else 0


class CodegenTests(unittest.TestCase):
    def setUp(self):
        self.value = synthetic_ownership()
        self.params, self.receipt = g.validate(self.value)

    def test_full_synthetic_geometry_and_exact_result_contract(self):
        self.assertEqual(len(self.params), 1000)
        self.assertEqual(self.receipt['status'], 'PASS_FIXED_40X25_OWNERSHIP_INDEPENDENT_CHECKS')
        self.assertEqual(self.receipt['lane_mappings_checked'], 6000)
        self.assertEqual(self.receipt['phase_packets'], [496, 496, 4])
        self.assertEqual(self.receipt['fixed_points'], [0, 333, 666, 999])
        self.assertEqual(g.STATUS, 'PASS_COMPTIME_TRANSPORT_CODEGEN_UNCOMPILED')

    def test_every_owner_lane_and_phase_round_trip(self):
        source = [[10000 + 3*k+j for j in range(3)] for k in range(1000)]
        frozen = copy.deepcopy(source)
        incoming = [None] * 1000
        sends, receives = [0]*1000, [0]*1000
        for k in self.value['fixed_points']:
            incoming[k] = source[k].copy()
        for phase in range(3):
            endpoints = set()
            for k, p in enumerate(self.params):
                r = role(p, phase)
                self.assertIn(r, (0, 1, 2))
                if r == 1:
                    target = p['destination_owner']
                    self.assertEqual(role(self.params[target], phase), 2)
                    self.assertEqual(self.params[target]['source_owner'], k)
                    self.assertNotIn(k, endpoints); self.assertNotIn(target, endpoints)
                    endpoints.update((k, target))
                    self.assertEqual((p['destination_x'], p['destination_y']), (target % 40, target // 40))
                    self.assertIsNone(incoming[target])
                    incoming[target] = source[k].copy()
                    sends[k] += 1; receives[target] += 1
                elif r == 2:
                    source_owner = p['source_owner']
                    self.assertEqual(role(self.params[source_owner], phase), 1)
                    self.assertEqual((p['source_x'], p['source_y']), (source_owner % 40, source_owner // 40))
        for owner, p in enumerate(self.params):
            expected_count = 0 if p['local_copy'] else 1
            self.assertEqual((sends[owner], receives[owner]), (expected_count, expected_count))
            for lane in range(3):
                self.assertEqual(incoming[owner][lane], 10000 + 75*(owner % 40) + 3*(owner // 40) + lane)
        self.assertEqual(source, frozen)

    def test_emitted_literal_tree_all_owners_incoming_and_outgoing(self):
        text = g.render_layout(self.params)
        tree = parse_emitted_tree(text)
        for owner, p in enumerate(self.params):
            self.assertEqual(evaluate_tree(tree, owner), p['send_phase'])
            self.assertEqual(evaluate_tree(tree, p['source_owner']), p['receive_phase'])
            for phase in range(3):
                emitted = 0 if p['local_copy'] else 1 if evaluate_tree(tree, owner) == phase else 2 if evaluate_tree(tree, p['source_owner']) == phase else 0
                self.assertEqual(emitted, role(p, phase))
        self.assertIn('.source_owner = source', text)
        self.assertIn('const source: u16 = HEIGHT * px + py;', text)
        self.assertIn('WIDTH * (owner % HEIGHT) + owner / HEIGHT', text)

    def test_no_runtime_table_or_cross_import(self):
        layout, protocol = g.render_layout(self.params), g.render_protocol()
        for text in (layout, protocol):
            stripped = re.sub(r'//[^\n]*', '', text)
            self.assertNotRegex(stripped, r'\bvar\b|@zeros|@constants|\[\s*1000\s*\]')
            self.assertNotRegex(stripped, r'@import_module')
        self.assertIn('layout-time only', layout)
        self.assertIn('param ownership;', protocol)
        self.assertIn('fn get_params(px: u16, py: u16) Params', layout)

    def test_typed_tag_fields_domains_and_every_owner(self):
        text = g.render_protocol()
        for marker in ('fn make_tag(epoch: u32, kind: u32, source_owner: u32) u32',
                       'epoch > 0 and epoch <= 65535', 'kind > 0 and kind <= 63',
                       'source_owner < OWNER_COUNT', '(epoch << 16) | (kind << 10) | source_owner',
                       'const SELF_OWNER: u32 = @as(u32, ownership.owner);'):
            self.assertIn(marker, text)
        for epoch in (1, 401, 65535):
            seen = set()
            for kind in (1, 2, 3, 16, 63):
                for owner in range(1000):
                    tag = g.encode_tag(epoch, kind, owner)
                    self.assertEqual((tag >> 16, (tag >> 10) & 63, tag & 1023), (epoch, kind, owner))
                    self.assertLessEqual(tag, 0xffffffff)
                    self.assertNotIn(tag, seen)
                    seen.add(tag)
        for args in ((0,1,0), (65536,1,0), (-1,1,0), (1,0,0), (1,64,0), (1,1,1000), (1,1,-1),
                     (True,1,0), (1,True,0), (1,1,False), (1.0,1,0)):
            with self.assertRaises(ValueError): g.encode_tag(*args)

    def test_packet_gather_constants_and_tag_kinds(self):
        text = g.render_protocol()
        expected = {'CHUNK_WORDS':3, 'PERMUTATION_WORDS':4, 'ROWS_PER_BLOCK':120,
                    'COLUMN_VALUES':75, 'GATHER_CHUNKS':25, 'EAST_WORDS':241, 'WEST_WORDS':121,
                    'KIND_EAST':1, 'KIND_WEST':2, 'KIND_PERMUTATION':3}
        for name, number in expected.items():
            self.assertRegex(text, rf'const {name}: u(?:16|32) = {number};')
        self.assertIn('const GATHER_SEEN_MASK: u32 = 0x01ffffff;', text)
        self.assertEqual(sum(1 << row for row in range(25)), 0x01ffffff)
        self.assertEqual(1 + 2*120, 241)
        self.assertEqual(1 + 120, 121)

    def test_previous_row16_tag_collision_is_removed(self):
        old = lambda epoch, kind, y, x: (epoch << 16) | (kind << 12) | (y << 8) | x
        self.assertEqual(old(1, 1, 0, 0), old(1, 1, 16, 0))
        self.assertNotEqual(g.encode_tag(1, 1, 0), g.encode_tag(1, 1, 40*16))

    def test_bad_geometry_extra_keys_and_scalar_types(self):
        for key, bad in [('width',8), ('height',True), ('words_per_owner',4), ('unexpected',1)]:
            value = copy.deepcopy(self.value); value[key] = bad
            with self.assertRaises(ValueError): g.validate(value)
        value = copy.deepcopy(self.value); value['schedule_metrics']['fixed_point_count'] = 4.0
        with self.assertRaises(ValueError): g.validate(value)

    def test_wrong_missing_duplicate_destination_and_lane_ownership(self):
        for mutation in ('swap', 'missing', 'duplicate', 'bool'):
            value = copy.deepcopy(self.value)
            if mutation == 'swap': value['destination'][1], value['destination'][2] = value['destination'][2], value['destination'][1]
            elif mutation == 'missing': value['destination'].pop()
            elif mutation == 'duplicate': value['destination'][1] = value['destination'][2]
            else: value['destination'][0] = False
            with self.assertRaises(ValueError): g.validate(value)

    def test_cycles_reversed_rotated_missing_duplicate_rejected(self):
        index = next(i for i,c in enumerate(self.value['cycles']) if len(c) > 2)
        for mutation in ('reverse', 'rotate', 'missing', 'duplicate'):
            value = copy.deepcopy(self.value); cycle = value['cycles'][index]
            if mutation == 'reverse': cycle[1:] = reversed(cycle[1:])
            elif mutation == 'rotate': value['cycles'][index] = cycle[1:] + cycle[:1]
            elif mutation == 'missing': value['cycles'].pop(index)
            else: value['cycles'].append(cycle.copy())
            with self.assertRaises(ValueError): g.validate(value)

    def test_phase_conflicts_wrong_color_missing_and_duplicate_rejected(self):
        for mutation in ('wrong_phase', 'missing', 'duplicate', 'reverse', 'extra_phase'):
            value = copy.deepcopy(self.value)
            if mutation == 'wrong_phase': value['phases'][1].append(value['phases'][0].pop())
            elif mutation == 'missing': value['phases'][0].pop()
            elif mutation == 'duplicate': value['phases'][0].append(value['phases'][0][0].copy())
            elif mutation == 'reverse': value['phases'][0][0].reverse()
            else: value['phases'].append([])
            with self.assertRaises(ValueError): g.validate(value)

    def test_fixed_tag_and_summary_corruption_rejected(self):
        for mutation in ('fixed', 'tag', 'packets', 'histogram', 'words'):
            value = copy.deepcopy(self.value)
            if mutation == 'fixed': value['fixed_points'][1] = 334
            elif mutation == 'tag': value['tag']['owner_bits'] = 8
            elif mutation == 'packets': value['schedule_metrics']['phase_packets'] = [498,498,0]
            elif mutation == 'histogram': value['schedule_metrics']['cycle_length_histogram']['3'] = True
            else: value['schedule_metrics']['application_words'] = 3000
            with self.assertRaises(ValueError): g.validate(value)

    def test_authentication_duplicate_json_and_no_output_on_bad_pin(self):
        with self.assertRaises(ValueError): json.loads('{"a":1,"a":2}', object_pairs_hook=g.no_duplicate_keys)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); path = root/'synthetic.json'; path.write_text('{}', encoding='utf8')
            with self.assertRaises(ValueError): g.emit(path, root/'out')
            self.assertFalse((root/'out').exists())

    def test_synthetic_emission_exact_hashes_and_no_clobber(self):
        raw = json.dumps(self.value).encode('utf8')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); path = root/'synthetic.json'; path.write_bytes(raw)
            with patch.object(g, 'OWNERSHIP_BYTES', len(raw)), patch.object(g, 'OWNERSHIP_SHA256', hashlib.sha256(raw).hexdigest()):
                result = g.emit(path, root/'generated')
                self.assertEqual(result['status'], g.STATUS)
                self.assertEqual(set(result['files']), {'ownership_layout.csl','protocol.csl','params.json'})
                for name, receipt in result['files'].items():
                    data = (root/'generated'/name).read_bytes()
                    self.assertEqual(receipt, dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
                self.assertEqual(json.loads((root/'generated/result.json').read_text()), result)
                for name in ('matrix_arrays_opened','H_products','compiler_invocations','native_calls'):
                    self.assertEqual(result[name], 0)
                before = (root/'generated/result.json').read_bytes()
                with self.assertRaises(ValueError): g.emit(path, root/'generated')
                self.assertEqual(before, (root/'generated/result.json').read_bytes())


if __name__ == '__main__':
    unittest.main(verbosity=2)
