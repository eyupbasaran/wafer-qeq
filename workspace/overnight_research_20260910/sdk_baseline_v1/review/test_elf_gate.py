import importlib.util
import hashlib
import io
import json
from pathlib import Path
import struct
import unittest
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
BUILD = WORK / 'profiling_20260905/sdk_spmv_baseline_v1/stage_c_v2/compiler_diagnostic_v1/evidence/build-source-no-routes'
SPEC = importlib.util.spec_from_file_location('elf_gate', HERE / 'elf_gate.py')
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)
PARAMS = dict(nrows=105, ncols=105, pcols=15, prows=7, max_local_nnz=105,
              max_local_nnz_cols=7, max_local_nnz_rows=15, local_vec_sz=1,
              local_out_vec_sz=1, y_pad_start_row_idx=15)

class TestGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (BUILD / 'bin/out_0_0.elf').read_bytes()
        cls.header = struct.unpack_from('<HHIQQQIHHHHHH', cls.data, 16)

    def test_real_grouped_images(self):
        result = gate.inspect_build(BUILD, PARAMS, 22, 4, 1)
        self.assertEqual(result['stored_compute_images'], 20)
        self.assertEqual(result['stored_all_images'], 34)
        self.assertLessEqual(result['max_low_memory_end'], 49152)
        obs = result['placement_observations']
        self.assertEqual(obs['distinct_PT_LOAD_paddr_tokens'], 105)
        self.assertTrue(obs['candidate_coordinates_equal_requested_rectangle'])
        self.assertFalse(obs['authoritative_paddr_coordinate_encoding_verified'])

    def test_preserved_build_matches_retrieval_manifest(self):
        raw = (BUILD.parent / 'retrieval-manifest.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), '6c5dc67d4b9317749f1547e0c1d1b557225524da95b843f3b97368912184914b')
        manifest = json.loads(raw)['files']
        for file in list(BUILD.rglob('*.elf')) + [BUILD / 'out.json']:
            data = file.read_bytes()
            self.assertEqual(manifest[file.relative_to(BUILD.parent).as_posix()],
                             dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))

    def test_wrong_coordinate_guess_does_not_become_gate(self):
        result = gate.inspect_build(BUILD, PARAMS, 999, 4, 1)
        self.assertFalse(result['placement_observations']['candidate_coordinates_equal_requested_rectangle'])
        self.assertTrue(result['status'].startswith('PASS_STORED'))

    def test_io_zero_text_is_not_compute(self):
        data = (BUILD / 'east/bin/out_4_0.elf').read_bytes()
        result = gate.inspect_elf(data, 'east/bin/out_4_0.elf', False)
        self.assertEqual(result['low_memory_end'], 1024)
        with self.assertRaisesRegex(ValueError, 'compute text'):
            gate.inspect_elf(data, 'bin/invalid_compute.elf')

    def test_parameter_change(self):
        with self.assertRaisesRegex(ValueError, 'parameter echo'):
            gate.check_params(PARAMS, dict(PARAMS, nrows=3000))

    def test_parameter_missing(self):
        with self.assertRaisesRegex(ValueError, 'key set'):
            gate.check_params({k: v for k, v in PARAMS.items() if k != 'nrows'}, PARAMS)

    def test_truncated_header(self):
        with self.assertRaisesRegex(ValueError, 'header'):
            gate.inspect_elf(self.data[:63], 'malformed')

    def test_bad_section_table(self):
        data = bytearray(self.data)
        struct.pack_into('<Q', data, 40, len(data) + 1)
        with self.assertRaisesRegex(ValueError, 'Section header bounds'):
            gate.inspect_elf(data, 'malformed')

    def test_bad_program_table(self):
        data = bytearray(self.data)
        struct.pack_into('<Q', data, 32, len(data) + 1)
        with self.assertRaisesRegex(ValueError, 'Program header bounds'):
            gate.inspect_elf(data, 'malformed')

    def section_offset(self, name):
        h = self.header
        rows = [struct.unpack_from('<IIQQQQIIQQ', self.data, h[5] + h[10] * i) for i in range(h[11])]
        table = rows[h[12]]
        strings = self.data[table[4]:table[4] + table[5]]
        return next(h[5] + h[10] * i for i, row in enumerate(rows)
                    if strings[row[0]:].split(b'\0', 1)[0].decode() == name)

    def test_section_overflow(self):
        data = bytearray(self.data)
        struct.pack_into('<Q', data, self.section_offset('.text') + 16, 49000)
        with self.assertRaisesRegex(ValueError, 'crosses 48KiB'):
            gate.inspect_elf(data, 'malformed')

    def test_section_overlap(self):
        data = bytearray(self.data)
        struct.pack_into('<Q', data, self.section_offset('.text') + 16, 0)
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            gate.inspect_elf(data, 'malformed')

    def test_program_payload_overflow(self):
        data = bytearray(self.data)
        struct.pack_into('<Q', data, self.header[4] + 8, len(data) + 1)
        with self.assertRaisesRegex(ValueError, 'Program payload bounds'):
            gate.inspect_elf(data, 'malformed')

    def test_program_file_memory_mismatch(self):
        data = bytearray(self.data)
        # First PT_LOAD follows two note segments in this preserved ELF.
        struct.pack_into('<Q', data, self.header[4] + 2 * 56 + 40, 0)
        with self.assertRaisesRegex(ValueError, 'file bytes exceed'):
            gate.inspect_elf(data, 'malformed')

    def test_missing_load_segments(self):
        data = bytearray(self.data)
        for index in range(self.header[9]):
            struct.pack_into('<I', data, self.header[4] + index * 56, 4)
        with self.assertRaisesRegex(ValueError, 'No PT_LOAD'):
            gate.inspect_elf(data, 'malformed')

    def test_string_table_overflow(self):
        data = bytearray(self.data)
        struct.pack_into('<Q', data, self.header[5] + self.header[12] * 64 + 24, len(data))
        with self.assertRaisesRegex(ValueError, 'string table bounds'):
            gate.inspect_elf(data, 'malformed')

if __name__ == '__main__':
    out = HERE / ('test-evidence-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir()
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestGate))
    with (out / 'tests.txt').open('x') as handle:
        handle.write(stream.getvalue())
    actual = gate.inspect_build(BUILD, PARAMS, 22, 4, 1)
    with (out / 'preserved-105-images.json').open('x') as handle:
        json.dump(actual, handle, indent=2)
    with (out / 'result.json').open('x') as handle:
        json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests_run=result.testsRun,
                       failures=len(result.failures), errors=len(result.errors),
                       scope='Local byte mutations only; old build unchanged; no SDK or remote execution.'), handle, indent=2)
    print(stream.getvalue())
    raise SystemExit(0 if result.wasSuccessful() else 2)
