"""Offline, all-object binding tests. No connection, compiler or simulator."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
import numpy as np
import prepare as p

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'controls-v1/admission'))
import contract as c
import compile_admission as a


class Bindings(unittest.TestCase):
    def test_all_auditor_dependencies_and_paths(self):
        self.assertEqual(a.ROOT, HERE.parent.parent)
        for path,sha in ((a.REPLAY_SOURCE,a.REPLAY_SOURCE_SHA),(a.REPLAY_TESTS,a.REPLAY_TESTS_SHA),(a.PARSER,a.PARSER_SHA)):
            self.assertEqual(c.identity(c.read(path))['sha256'],sha)

    def test_every_compiled_initializer_expectation(self):
        _,z,_=c.load_inputs(HERE/'candidate-v1/fixture')
        expected=c.static_arrays(z,'sparse')
        source=json.loads((HERE/'candidate-v1/sparse/manifest.json').read_bytes())
        records={(r['owner'],r['symbol']):r for r in source['initializers']}
        self.assertEqual(len(records),11000)
        for symbol,values in expected.items():
            for owner,row in enumerate(values.reshape(1000,-1)):
                record=records[(owner,symbol)]
                self.assertEqual(c.identity(row.tobytes()),{k:record[k] for k in ('bytes','sha256')})
                self.assertEqual(record['shape'],[row.size])
        self.assertEqual(expected['csr_values'].shape,(25,40,1327))
        self.assertEqual(expected['descriptor_words'].shape,(25,40,609))

    def test_control_freeze_matches_every_file(self):
        folder=HERE/'controls-v1'
        freeze=json.loads((folder/'FREEZE.json').read_bytes())
        for name,pin in freeze['files'].items():
            self.assertEqual(c.identity(c.read(folder/name)),pin)
        self.assertFalse(freeze['native_admission_exists'])

    def test_old_fixture_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError,'Exact local fixture manifest'):
            c.load_inputs(p.FIXTURE)

    def test_old_compile_cannot_be_admitted_as_block3(self):
        window=HERE.parent
        output=HERE/'unexpected-old-compile-admission-TEST-FAILURE.json'
        self.assertFalse(output.exists())
        with self.assertRaisesRegex(ValueError,'Authenticated exact source candidate'):
            a.assemble(window/'sparse_natural_compile_v2',window/'sparse-natural-elf-audit-v1/result.json',
                'c2768dba59e0a39a597659f7f7692b5faea5e619077d3dbe9f931f9418b30354',
                '0bf1e811ba4fc70ba870933578a303ad63fd8a7557c69590e953e76715197186',
                'f06c37e66457a61fbfa0ccc61618eb25466ed6ce4b0ad06df7bad0efcbef7e2a',output)
        self.assertFalse(output.exists())


if __name__=='__main__':
    unittest.main()
