"""Tiny local I/O/CLI guard tests; no authenticated snapshot is evaluated."""
import time
START=time.perf_counter()
import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import reconstruct as r


class Tests(unittest.TestCase):
    def test_existing_output_untouched_on_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);existing=root/'preserved';existing.mkdir()
            (existing/'marker').write_bytes(b'unchanged')
            argv=['reconstruct.py','--input-provenance',str(root/'unused'),'--input-provenance-sha256',r.PROVENANCE_SHA,
                  '--output',str(existing)]
            with patch.object(r.sys,'argv',argv),patch.object(r,'run',side_effect=FileExistsError('existing output')):
                with self.assertRaises(FileExistsError):r.main()
            self.assertEqual([p.name for p in existing.iterdir()],['marker'])
            self.assertEqual((existing/'marker').read_bytes(),b'unchanged')

    def test_owned_partial_failure_recorded(self):
        with tempfile.TemporaryDirectory() as temporary:
            output=Path(temporary)/'fresh'
            argv=['reconstruct.py','--input-provenance','unused','--input-provenance-sha256',r.PROVENANCE_SHA,
                  '--output',str(output)]
            def failed(args):
                args.output.mkdir();args.output_created=True
                (args.output/'partial').write_bytes(b'preserved')
                raise TimeoutError('synthetic')
            with patch.object(r.sys,'argv',argv),patch.object(r,'run',side_effect=failed):
                with self.assertRaises(TimeoutError):r.main()
            self.assertEqual(json.loads((output/'failure.json').read_text())['status'],'FAIL_RECONSTRUCTION')
            self.assertEqual((output/'partial').read_bytes(),b'preserved')

    def test_bounded_regular_identity_and_json(self):
        with tempfile.TemporaryDirectory() as temporary:
            file=Path(temporary)/'input';file.write_bytes(b'abc')
            self.assertEqual(r.read(file,r.sha(b'abc'),3),b'abc')
            with self.assertRaises(ValueError):r.read(file,'0'*64)
            with self.assertRaises(ValueError):r.read(file,cap=2)
        with self.assertRaises(ValueError):r.unique_json('{"x":1,"x":2}')
        with self.assertRaises(ValueError):r.unique_json('{"x":NaN}')


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    output=ap.parse_args().output;output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        errors=len(result.errors),failures=len(result.failures),actual_source_reads=0,actual_matrix_evaluations=0,
        active_wall_seconds=time.perf_counter()-START,process_cpu_seconds_before_terminal_write=time.process_time())
    with (output/'result.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
