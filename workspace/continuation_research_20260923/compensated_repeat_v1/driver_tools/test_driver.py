"""Fake-SDK reset/custody tests. No native calls and no H product."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import driver as d
import audit_capture as a
import derive
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
FIXTURE=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/fixture-v1'
MATRIX=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1'
FIXTURE_SHA='1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'
class Kind:MEMCPY_16BIT='16';MEMCPY_32BIT='32'
class Order:COL_MAJOR='COL_MAJOR'
class Fake:
    instances=[];operator=None;arrays=None;vectors=None;fault=None
    def __init__(self,build,suppress_simfab_trace):
        assert suppress_simfab_trace is True
        self.mem={n:self.arrays['input_'+n].astype('u4' if k=='u2' else k).copy() for n,(_,k) in self.operator.MATRIX.items()}
        self.launches=[];self.transfers=[];self.stopped=False;self.instances.append(self)
    def load(self):pass
    def run(self):pass
    def stop(self):
        self.stopped=True
        if self.fault=='stop':raise RuntimeError('fake stop failure')
    def get_id(self,n):return n
    def memcpy_h2d(self,n,wire,x,y,w,h,extent,**kw):
        assert n not in self.operator.MATRIX
        assert (x,y,w,h)==(0,0,40,25) and not kw['streaming'] and not kw['nonblock']
        self.mem[n]=self.operator.from_wire(wire,extent);self.transfers.append(('h2d',n))
    def memcpy_d2h(self,wire,n,x,y,w,h,extent,**kw):
        assert (x,y,w,h)==(0,0,40,25)
        if self.fault=='readback' and len(self.launches)==2 and n=='y_local_buf':raise RuntimeError('fake D2H failure')
        values=self.mem[n][...,:extent].copy()
        if self.fault=='input_echo' and len(self.launches)==1 and n=='row_input_bits':values[0,0,0]^=np.uint32(1)
        wire[:]=values.ravel(order='F');self.transfers.append(('d2h',n))
    def launch(self,name,nonblock):
        assert name=='start' and nonblock is False
        epoch=len(self.launches)+1;assert self.mem['run_config'][0,0].tolist()==[epoch,0]
        np.testing.assert_array_equal(self.mem['row_input_bits'].reshape(-1),self.vectors[epoch-1])
        self.launches.append([epoch,0]);p=self.operator._protocol
        snap={n:np.zeros((25,40,size),dtype=k) for n,(size,k) in p.SPEC.items()}
        snap.update(p.expected_fields(self.vectors[epoch-1],self.arrays['input_local_nnz'],epoch))
        # Distinct fixed sentinels test plumbing. These values are not Hq references.
        output=np.full((25,40,3),np.float32(epoch));snap['y_local_buf']=output;snap['output_bits']=output.view('u4').copy()
        snap['time_words'][24,39]=[10*epoch,0,0,10*epoch+5,0,0]
        if epoch==2:
            if self.fault=='stale_epoch':snap['native_status'][0,0,0]=1
            if self.fault=='cumulative_error':snap['cumulative_errors'][0,0,0]=1
            if self.fault=='counter':snap['native_status'][0,0,18]=2
            if self.fault=='alias':snap['output_bits'][0,0,0]^=np.uint32(1)
        self.mem.update(snap)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods,cls.meta=d.helpers();cls.op=cls.mods['operator_driver'];cls.matrix=cls.op.load_fixture(MATRIX)
        cls.vectors=[cls.mods['input_reader'].load_checkpoint(FIXTURE,FIXTURE_SHA,s)[0] for s in d.STEPS]
    def setUp(self):
        Fake.instances=[];Fake.operator=self.op;Fake.arrays=self.matrix;Fake.vectors=self.vectors;Fake.fault=None
        self.binding=dict(receipt_sha256='a'*64,candidate_manifest_sha256=d.CANDIDATE_SHA,authenticated_original_files=1000)
    def session(self,root,fault=None):
        Fake.instances=[];Fake.fault=fault
        with patch.object(d,'helpers',return_value=(self.mods,self.meta)),patch.object(d,'verify_build',return_value=self.binding),contextlib.redirect_stderr(io.StringIO()):
            value=d.run(root/'build',MATRIX,FIXTURE,FIXTURE_SHA,root/'receipt.json','a'*64,root/'candidate.json',d.CANDIDATE_SHA,root/'output',lambda:(Fake,Kind,Order))
        return value
    def replay(self,root):
        with patch.object(a.d,'verify_build',return_value=self.binding):
            return a.audit_output(root/'output',root/'build',MATRIX,FIXTURE,FIXTURE_SHA,root/'receipt.json','a'*64,root/'candidate.json',d.CANDIDATE_SHA)
    def test_exact_reversible_helper_derivation(self):
        outputs,meta=derive.derive()
        for name,raw in outputs.items():
            self.assertEqual(raw,(HERE/name).read_bytes())
            for before,after in reversed(meta['edits'].get(name,[])):
                self.assertEqual(raw.count(after.encode()),1);raw=raw.replace(after.encode(),before.encode(),1)
            original={'input_reader.py':'driver.py','capture_reader.py':'audit_capture.py'}.get(name,name)
            self.assertEqual(derive.sha(raw),derive.PINS[original])
    def test_one_session_three_fixed_calls_and_independent_replay(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            root=Path(temp);value=self.session(root)
            self.assertEqual(value['status'],d.STATUS);self.assertEqual(len(Fake.instances),1)
            self.assertEqual(Fake.instances[0].launches,[[1,0],[2,0],[3,0]]);self.assertTrue(Fake.instances[0].stopped)
            self.assertTrue(all(n not in self.op.MATRIX for k,n in Fake.instances[0].transfers if k=='h2d'))
            replay=self.replay(root);self.assertEqual(replay['status'],'PASS_REPEAT_RAW_PROTOCOL_ONLY')
            self.assertFalse(replay['native_execution_proven']);self.assertFalse(replay['q55_repeat_bits_identical'])
            for epoch,step in enumerate(d.STEPS,1):
                with np.load(root/f'output/epoch-{epoch}-outputs.npz',allow_pickle=False) as z:
                    self.assertEqual(z['checkpoint_updates'].tolist(),[step]);self.assertTrue(np.all(z['hq_permuted']==np.float32(epoch)))
    def test_faults_stop_without_retry_or_extra_call(self):
        for fault,maximum in [('stale_epoch',2),('cumulative_error',2),('counter',2),('alias',2),('input_echo',1),('readback',2),('stop',3)]:
            with self.subTest(fault=fault),tempfile.TemporaryDirectory(dir=HERE) as temp:
                root=Path(temp);value=self.session(root,fault)
                self.assertEqual(value['status'],'FAIL_REPEAT_CHECKPOINT_SESSION');self.assertEqual(len(Fake.instances),1)
                self.assertEqual(len(Fake.instances[0].launches),maximum);self.assertTrue(Fake.instances[0].stopped)
                self.assertFalse((root/'output/execution-manifest.json').exists())
    def test_raw_capture_tampering_rejected(self):
        for field in ('operations','calls','extra_output'):
            with self.subTest(field=field),tempfile.TemporaryDirectory(dir=HERE) as temp:
                root=Path(temp);self.session(root)
                if field=='extra_output':(root/'output/hidden-result.json').write_text('{}')
                else:
                    path=root/'output/capture.json';record=d.read(path);record[field]=record[field][:-1];path.write_text(json.dumps(record))
                with self.assertRaises(ValueError):self.replay(root)
    def test_wrong_source_binding_rejected_before_sdk(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            root=Path(temp)
            with self.assertRaises(ValueError):d.verify_build(root/'build',root/'receipt','x'*64,root/'candidate','b'*64)
            self.assertFalse(Fake.instances)
    def test_actual_candidate_sources_and_every_build_member_bound(self):
        candidate=HERE.parent/'source_tools/candidate-v1/manifest.json'
        source=d.read(candidate)
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            root=Path(temp);build=root/'build';build.mkdir()
            files={'candidate-manifest.json':d.identity(candidate)}
            files.update({'source/'+n:v for n,v in source['sources'].items()})
            for i in range(1000):
                path=build/f'{i}.elf';path.write_bytes(b'offline synthetic build member')
                files['build/'+path.name]=d.identity(path)
            receipt=root/'receipt.json';receipt.write_text(json.dumps(dict(returncode=0,files=files)))
            result=d.verify_build(build,receipt,d.sha(receipt),candidate,d.CANDIDATE_SHA)
            self.assertEqual(result['authenticated_original_files'],1000)
            (build/'0.elf').write_bytes(b'changed')
            with self.assertRaises(ValueError):d.verify_build(build,receipt,d.sha(receipt),candidate,d.CANDIDATE_SHA)
            files['source/kernel.csl']={'bytes':0,'sha256':'0'*64}
            receipt.write_text(json.dumps(dict(returncode=0,files=files)))
            with self.assertRaises(ValueError):d.verify_build(build,receipt,d.sha(receipt),candidate,d.CANDIDATE_SHA)
    def test_protocol_rejects_extra_epoch_and_unexpected_mode(self):
        p=self.op._protocol
        for epoch in (0,4,True):
            with self.assertRaises(ValueError):p.expected_fields(self.vectors[0],self.matrix['input_local_nnz'],epoch)

if __name__=='__main__':unittest.main(verbosity=2)
