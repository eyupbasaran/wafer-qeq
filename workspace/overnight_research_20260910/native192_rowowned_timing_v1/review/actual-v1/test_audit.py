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
        for y in range(8):
            for x in range(8):
                diagonal=int(x==y)
                raw['transpose_status'][y,x]=[epoch,mode,1,2*mode,(1-diagonal)*mode,(1-diagonal)*mode,
                    diagonal*mode,(1-diagonal)*mode,3*mode,2*(1-diagonal)*mode,0,mode]
                raw['transpose_init_result'][y,x]=[64,64*epoch,0]
                raw['transpose_phase_results'][y,x]=[28,28,0,28,28,0] if mode else [0]*6
                raw['x_tx_buf'][y,x]=self.arrays['input_x_'+label][y,x] if mode else -12345.25
                raw['transpose_received'][y,x]=np.full(4,0xdeadbeef,dtype='u4')
                if mode and not diagonal:
                    raw['transpose_received'][y,x,0]=(epoch<<16)|(y+8*x)
                    raw['transpose_received'][y,x,1:]=self.arrays['input_x_'+label][y,x].view('u4')
        raw['time_words'][7,7]=[65535,65535,1,0,0,2]
        return raw

    def test_prospective_package_and_reference_pins(self):
        self.assertEqual(self.common.identity(a.ROOT/'package-v1/package.tar.gz'),a.PACKAGE)
        self.assertEqual(a.sha(a.ROOT/'review/source-gate-v3/result.json'),a.SOURCE_RECEIPT_SHA)
        self.assertEqual(a.sha(a.ROOT/'launch_tiny.py'),a.LAUNCHER_SHA)

    def test_exact_protocol_counts(self):
        ops,records=a.protocol()
        self.assertEqual(len(ops),149);self.assertEqual(len(records),121)
        self.assertEqual(sum(64*r[3] for r in records),92096)
        self.assertEqual([o['symbol'] for o in ops if o['operation']=='launch'],['start']*6)
        self.assertEqual(len({r[0] for r in records}),121)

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

    def test_all_new_status_packet_mapping_lanes_reject_bit_corruption(self):
        for name in ('transpose_status','transpose_init_result','transpose_phase_results','transpose_received','x_tx_buf'):
            for y,x in ((0,0),(0,1),(1,0),(7,7)):
                for lane in range(a.FIELDS[name][0]):
                    raw=self.values();raw[name].view('u4')[y,x,lane]^=1
                    with self.subTest(name=name,y=y,x=x,lane=lane), self.assertRaises(ValueError):
                        a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)

    def test_new_fields_strict_type_shape_and_modezero_poison(self):
        for name in ('transpose_status','transpose_init_result','transpose_phase_results','transpose_received','x_tx_buf'):
            raw=self.values();raw[name]=raw[name].astype('i4' if raw[name].dtype.kind=='u' else 'f8')
            with self.assertRaises(ValueError):a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)
            raw=self.values();raw[name]=raw[name][:,:,:-1]
            with self.assertRaises(ValueError):a.check_epoch(raw,self.arrays,2,1,'s',self.oracle)
        for name in ('x_tx_buf','transpose_received'):
            raw=self.values(1,0);raw[name].view('u4')[0,1,0]^=1
            with self.assertRaises(ValueError):a.check_epoch(raw,self.arrays,1,0,'s',self.oracle)

    def test_row_owner_formula_and_no_native_input_upload(self):
        for label in ('s','t'):
            row=a.row_owned(self.arrays,label)
            for owner in range(64):
                y,x=divmod(owner,8)
                np.testing.assert_array_equal(row[y,x],self.arrays['global_rhs_bits'][owner*3:owner*3+3,int(label=='t')])
            bad={k:v.copy() for k,v in self.arrays.items()}
            bad['input_x_'+label].view('u4')[0,1,0]^=1
            with self.assertRaises(ValueError):a.row_owned(bad,label)
        ops,_=a.protocol()
        self.assertFalse(any(x['operation']=='h2d' and x['symbol']=='x_tx_buf' for x in ops))
        self.assertEqual(sum(x['operation']=='h2d' and x['symbol']=='row_input_bits' for x in ops),6)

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
            self.assertEqual(a.stages(path),306)
            path.write_text('\n'.join(rows[:-1]))
            with self.assertRaisesRegex(ValueError,'306'):a.stages(path)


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


