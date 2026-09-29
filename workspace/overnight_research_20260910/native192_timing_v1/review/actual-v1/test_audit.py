"""Synthetic/fixture tests for actual auditor; never reads actual timing capture."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('native_timing_actual_audit',HERE/'audit.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)


class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.common,cls.elf,cls.oracle=a.helpers()
        with np.load(a.ROOT/'host/evidence-v1/arrays.npz',allow_pickle=False) as z:cls.arrays={k:z[k].copy() for k in z.files}

    def values(self,epoch=2,mode=1,label='s'):
        raw={name:np.zeros((8,8,n),dtype=kind) for name,(n,kind) in a.FIELDS.items()}
        raw['y_local_buf'][:]=self.arrays['reference64'][:,int(label=='t')].astype('f4').reshape(8,8,3) if mode else -12345.25
        for y in range(8):
            for x in range(8):
                root=int(x==7 and y==7)
                raw['wrapper_status'][y,x]=[1,epoch,2,0,root,root,1,1,1,mode,epoch,epoch]
                raw['body_status'][y,x]=[1,mode,mode,mode]
                raw['precheck_result'][y,x]=[epoch,mode,0]
                raw['ready_result'][y,x]=raw['done_result'][y,x]=[64,64*epoch,0]
        raw['time_words'][7,7]=[65535,65535,1,0,0,2]
        return raw

    def test_prospective_package_and_reference_pins(self):
        self.assertEqual(self.common.identity(a.ROOT/'package-v1/package.tar.gz'),a.PACKAGE)
        self.assertEqual(a.sha(a.ROOT/'review/source-tests-v1/result.json'),a.SOURCE_RECEIPT_SHA)
        self.assertEqual(a.sha(a.ROOT/'launch_tiny.py'),a.LAUNCHER_SHA)

    def test_exact_protocol_counts(self):
        ops,records=a.protocol()
        self.assertEqual(len(ops),119);self.assertEqual(len(records),91)
        self.assertEqual(sum(64*r[3] for r in records),81344)
        self.assertEqual([o['symbol'] for o in ops if o['operation']=='launch'],['start']*6)
        self.assertEqual(len({r[0] for r in records}),91)

    def test_six_good_epoch_shapes_and_exact_oracle(self):
        for epoch,mode,label in a.EPOCHS:
            result=a.check_epoch(self.values(epoch,mode,label),self.arrays,epoch,mode,label,self.oracle)
            self.assertEqual(result['cycles'],1)
            self.assertEqual(result['numerical'] is None,mode==0)

    def test_every_wrapper_body_field_mutation_and_nonroot_time_rejected(self):
        for name,n in [('wrapper_status',12),('body_status',4)]:
            for k in range(n):
                raw=self.values();raw[name][7,7,k]^=np.uint32(1)
                with self.assertRaises(ValueError):a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)
        raw=self.values();raw['time_words'][3,4,0]=1
        with self.assertRaisesRegex(ValueError,'Nonroot'):a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)

    def test_bad_time_words_wrap_and_partial_inventory_rejected(self):
        for words in ([0,0,0,1,0,0],[10,0,0,9,0,0],[1,0,0,65536,0,0]):
            raw=self.values();raw['time_words'][7,7]=words
            with self.assertRaises(ValueError):a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)
        raw=self.values();raw.pop('done_result')
        with self.assertRaisesRegex(ValueError,'fields'):a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)

    def test_nonfinite_wrong_numerical_and_noop_poison_rejected(self):
        for value in [np.nan,np.inf,np.float32(1e-45),1e20]:
            raw=self.values();raw['y_local_buf'][3,4,1]=value
            with self.assertRaises(ValueError):a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)
        raw=self.values(1,0);raw['y_local_buf'][0,0,0]=0
        with self.assertRaisesRegex(ValueError,'sentinel'):a.check_epoch(raw,self.arrays,1,0,'s',self.oracle)

    def test_partial_session_cannot_reach_complete_raw_audit(self):
        fake=SimpleNamespace(small_json=lambda _: {'error':'partial','stop_error':None})
        with self.assertRaisesRegex(ValueError,'partial'):a.check_capture(Path('unused'),self.arrays,fake,self.oracle,{})

    def test_host_stage_exact_sequence_and_missing_record_rejected(self):
        expected=[(n,None) for n in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
        for op in a.protocol()[0]:
            prefix='entrypoint' if op['operation']=='launch' else op['operation'];field=op.get('label',op['symbol'])
            expected += [(prefix+'_begin',field),(prefix+'_end',field)]
        expected += [('stop_begin',None),('stop_end',None)]
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            path=Path(directory)/'stages.txt'
            rows=[json.dumps({'host_stage':n,'field':f,'scope':'orchestration progress only'}) for n,f in expected]
            path.write_text('\n'.join(rows))
            self.assertEqual(a.stages(path),246)
            path.write_text('\n'.join(rows[:-1]))
            with self.assertRaisesRegex(ValueError,'246'):a.stages(path)


if __name__=='__main__':
    out=HERE/'test-evidence-v1';out.mkdir();stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestAudit))
    with (out/'tests.txt').open('x') as f:f.write(stream.getvalue())
    record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,
            'failures':len(result.failures),'errors':len(result.errors),
            'audit_sha256':hashlib.sha256((HERE/'audit.py').read_bytes()).hexdigest(),
            'scope':'Synthetic raw/status/stage and fixed reference/package tests; no actual timing capture audit or runtime.'}
    with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2));raise SystemExit(0 if result.wasSuccessful() else 1)
