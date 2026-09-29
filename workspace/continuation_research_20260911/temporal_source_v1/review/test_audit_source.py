"""Synthetic custody/completion guard tests; never load actual source outputs."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import audit_source as subject


def complete():
    return dict(status='PASS_SOURCE_EXECUTION_AND_MATCHED_STATES',source_commit=subject.COMMIT,
        stock_sha256=subject.STOCK_SHA,source_steps=1016,window=list(subject.STEPS),
        source_processes_started=2,old_paths_modified=False,
        stages=[dict(name=name,known_terminated=True,returncode=0,failure=None,
                     cpu_seconds=1.,cpu_limit=10.,wall_seconds=2.,wall_limit=10.)
                for name in ('source-archive','enable-reaxff','build-serial','stock','exporter')])


class Tests(unittest.TestCase):
    def test_manifest_schema_identity_and_required_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'stock').mkdir();p=root/'stock/state.dump';p.write_bytes(b'synthetic only\n')
            manifest={'stock/state.dump':dict(size=p.stat().st_size,sha256=subject.sha(p))}
            m=root/'manifest.json';m.write_text(json.dumps(manifest));pin=subject.sha(m)
            self.assertEqual(subject.load_inventory(root,m,pin,subject.Guard()),manifest)
            p.write_bytes(b'changed bytes\n')
            with self.assertRaises(ValueError):subject.load_inventory(root,m,pin,subject.Guard())
        expected=subject.required_files()
        self.assertIn('logs/stock.stdout',expected)
        self.assertEqual(sum(p.endswith('.history') for p in expected),20)
        self.assertEqual(sum(p.endswith('.wqeq') for p in expected),20)
        self.assertFalse(subject.SCOPE['source_true_residual_checked'])

    def test_manifest_negative_schema_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'a';p.write_bytes(b'x');m=root/'manifest.json';base=dict(size=1,sha256=subject.sha(p))
            raw_variants=[json.dumps({'a':dict(bytes=1,sha256=base['sha256'])}),
                json.dumps({'a':dict(size=True,sha256=base['sha256'])}),
                json.dumps({'a':dict(size=1,sha256='f'*64)}),json.dumps({'../a':base}),
                json.dumps({'a':base,'A':base}),json.dumps({'manifest.json':base}),
                '{"a":'+json.dumps(base)+',"a":'+json.dumps(base)+'}']
            for raw in raw_variants:
                m.write_text(raw)
                with self.assertRaises(ValueError):subject.load_inventory(root,m,subject.sha(m),subject.Guard())

    def test_completion_ledger_failures(self):
        self.assertEqual(subject.execution_gate(complete())['stages'],5)
        edits=[lambda r:r.update(status='FAIL_PRESERVED'),lambda r:r.update(source_processes_started=3),
            lambda r:r['stages'][3].update(returncode=2),lambda r:r['stages'][3].update(known_terminated=False),
            lambda r:r['stages'][3].update(cpu_seconds=11),lambda r:r['stages'][3].update(wall_seconds=float('nan')),
            lambda r:r['stages'].reverse(),lambda r:r.update(window=list(range(998,1018))),
            lambda r:r.update(old_paths_modified=True)]
        for edit in edits:
            record=copy.deepcopy(complete());edit(record)
            with self.assertRaises(ValueError):subject.execution_gate(record)

    def test_guard_and_exclusive_output_failure_preservation(self):
        guard=subject.Guard(-1)
        with self.assertRaises(ValueError):guard.check()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'out';manifest=root/'manifest.json';manifest.write_text('{}')
            old=root/'old';old.write_text('synthetic')
            argv=['audit_source','--root',str(root),'--inventory',str(manifest),
                  '--inventory-sha256',subject.sha(manifest),'--old-dump',str(old),
                  '--old-dump-sha256',subject.sha(old),'--output',str(out)]
            with patch('sys.argv',argv):self.assertEqual(subject.main(),2)
            self.assertEqual(json.loads((out/'result.json').read_text())['status'],'FAIL_PRESERVED')
            with patch('sys.argv',argv),self.assertRaises(FileExistsError):subject.main()


if __name__=='__main__':unittest.main()
