"""Local auditor unit tests. Synthetic inventory entries are explicitly controls."""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import io
import json
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('water_actual_review', HERE/'audit_actual.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
OUT = None


class Tests(unittest.TestCase):
    def test_hash_reader_never_requests_unbounded_read(self):
        class Capped(io.BytesIO):
            def read(self, size=-1):
                if not 0 < size <= audit.CHUNK:
                    raise AssertionError('Unbounded read')
                return super().read(size)
        value = b'independent control' * 4096
        self.assertEqual(audit.streamed_identity(Capped(value)),
                         dict(bytes=len(value), sha256=hashlib.sha256(value).hexdigest()))

    def inventory(self):
        # Eight exactly32MiB files fill the256MiB bound. Later entries cover
        # total-limit, per-file-limit and trace-preservation exclusions.
        files = {}
        retrieval = {}
        for index in range(8):
            item = dict(bytes=32*1024*1024, sha256='a'*64, returned=True, exclusion_reason=None)
            files['a'+str(index)] = item
            retrieval['a'+str(index)] = audit.file_entry(item)
        for name, size, reason in [('b', 1, 'total_size_limit'),
                                   ('c', 33*1024*1024, 'file_size_limit'),
                                   ('simfab_traces/stream0', 5, 'trace_preserved_remote')]:
            files[name] = dict(bytes=size, sha256='b'*64, returned=False, exclusion_reason=reason)
        retrieval['preserved_inventory.json'] = dict(bytes=123, sha256='c'*64)
        return dict(files=files, returned_bytes=256*1024*1024, no_cleanup=True), retrieval

    def test_exact_bounds_and_all_three_exclusions(self):
        inventory, retrieval = self.inventory()
        total, excluded = audit.verify_preserved_inventory(inventory, retrieval)
        self.assertEqual(total, 256*1024*1024)
        self.assertEqual([x['file'] for x in excluded], ['b', 'c', 'simfab_traces/stream0'])

    def test_wrong_exclusion_reason_is_rejected(self):
        inventory, retrieval = self.inventory()
        inventory['files']['c']['exclusion_reason'] = 'total_size_limit'
        with self.assertRaisesRegex(ValueError, 'Return policy'):
            audit.verify_preserved_inventory(inventory, retrieval)

    def test_unreturned_file_cannot_be_claimed_retrieved(self):
        inventory, retrieval = self.inventory()
        retrieval['b'] = audit.file_entry(inventory['files']['b'])
        with self.assertRaisesRegex(ValueError, 'Excluded file unexpectedly returned'):
            audit.verify_preserved_inventory(inventory, retrieval)

    def test_wrong_total_missing_return_and_tmp_rejected(self):
        inventory, retrieval = self.inventory()
        inventory['returned_bytes'] -= 1
        with self.assertRaisesRegex(ValueError, 'Returned-byte'):
            audit.verify_preserved_inventory(inventory, retrieval)
        inventory, retrieval = self.inventory()
        del retrieval['a0']
        with self.assertRaises((KeyError, ValueError)):
            audit.verify_preserved_inventory(inventory, retrieval)
        inventory, retrieval = self.inventory()
        inventory['files']['tmp/file'] = dict(bytes=0, sha256='a'*64, returned=True, exclusion_reason=None)
        with self.assertRaisesRegex(ValueError, 'tmp path'):
            audit.verify_preserved_inventory(inventory, retrieval)

    def test_unsafe_relative_paths_and_bad_file_metadata_rejected(self):
        for name in ('../file', '/etc/passwd', 'a/../b', 'a\\b', '', '.', 'a//b'):
            with self.assertRaises(ValueError):
                audit.relative_name(name)
        for item in (dict(bytes=-1, sha256='a'*64), dict(bytes=True, sha256='a'*64),
                     dict(bytes=1, sha256='not-a-digest')):
            with self.assertRaises(ValueError):
                audit.file_entry(item)

    def test_known_generic_elf_parser_agrees_with_preserved_record(self):
        generic = audit.ROOT.parent/'generic_spmv_v1/device-evidence-v1'
        record = audit.small_json(generic/'memory.json')['records'][0]
        self.assertEqual(audit.elf_sections(generic/record['file']), record['sections'])

    def test_stage_sequence_complete_and_corruption_rejected(self):
        sequence = [(n, None) for n in ('constructor_begin', 'constructor_end', 'load_begin', 'load_end', 'run_begin', 'run_end')]
        sequence += [(s, n) for n in audit.H2D_ORDER for s in ('h2d_begin', 'h2d_end')]
        sequence += [(n, None) for n in ('entrypoint_begin', 'entrypoint_end')]
        sequence += [(s, n) for n in audit.D2H for s in ('d2h_begin', 'd2h_end')]
        sequence += [('stop_begin', None), ('stop_end', None)]
        for variant, entries in (('complete', sequence), ('missing', sequence[:-1]),
                                 ('duplicate', sequence+[sequence[-1]]),
                                 ('out_of_order', [sequence[1], sequence[0]]+sequence[2:])):
            path = OUT/(variant+'.stderr')
            with path.open('x') as handle:
                for stage, field in entries:
                    handle.write(json.dumps(dict(host_stage=stage, field=field,
                                                 scope='orchestration progress only'))+'\n')
            if variant == 'complete':
                self.assertEqual(audit.check_stage_receipts(path), 62)
            else:
                with self.assertRaisesRegex(ValueError, 'Host-stage receipts'):
                    audit.check_stage_receipts(path)


def main():
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    OUT = parser.parse_args().output.resolve()
    if not OUT.is_relative_to(HERE.resolve()):
        raise ValueError('Output outside review namespace')
    OUT.mkdir(exist_ok=False)
    text = io.StringIO()
    result = unittest.TextTestRunner(stream=text, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record = dict(status='PASS_LOCAL_ACTUAL_AUDITOR_HELPERS' if result.wasSuccessful() else 'FAIL_LOCAL_ACTUAL_AUDITOR_HELPERS',
                  tests_run=result.testsRun, errors=len(result.errors), failures=len(result.failures),
                  audit_script_sha256=audit.digest(HERE/'audit_actual.py'),
                  test_script_sha256=audit.digest(Path(__file__)),
                  scope='Local synthetic control tests and existing small ELF parsing; no actual-water audit run.')
    with (OUT/'tests.txt').open('x') as handle:
        handle.write(text.getvalue())
    with (OUT/'result.json').open('x') as handle:
        json.dump(record, handle, indent=2)
    print(json.dumps(record, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
