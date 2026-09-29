"""Synthetic returned-record tests; no source reads or SDK invocation."""
import time
START=time.perf_counter()
import argparse
import copy
import json
from pathlib import Path
import unittest
import numpy as np
from independent_model import row_model
from audit_actual import captured, protocol, EXTENTS, sha

OUT=None


def expected():
    inputs={k:np.zeros((2,2,512),dtype=np.uint32) for k in ('coefficient_bits','q_bits')}
    outputs={k:np.zeros((2,2,v),dtype=np.uint32) for k,v in EXTENTS.items() if k!='status'}
    configs={e:np.zeros((2,2,4),dtype=np.uint32) for e in (1,2)}
    statuses={e:np.zeros((2,2,12),dtype=np.uint32) for e in (1,2)}
    for owner,n in enumerate((1,2,3,512)):
        y,x=divmod(owner,2);w=1<<(n-1).bit_length();row=owner+10
        inputs['coefficient_bits'][y,x,:n]=(np.arange(1,n+1,dtype=np.float32)/512).view(np.uint32)
        inputs['q_bits'][y,x,:n]=np.full(n,0.5,dtype=np.float32).view(np.uint32)
        for k,v in row_model(inputs['coefficient_bits'][y,x],inputs['q_bits'][y,x],n,w).items():outputs[k][y,x]=v
        for e in (1,2):
            configs[e][y,x]=[e,row,n,w];statuses[e][y,x]=[1,e,owner,row,n,w,512,w-1,512,2*w-2,0,e]
    return dict(inputs=inputs,outputs=outputs,configs=configs,statuses=statuses)


def write(path,data):
    with path.open('x',encoding='utf8') as f:json.dump(data,f,indent=2)


def make_capture(path,expect,mutator=None):
    path.mkdir();(path/'raw').mkdir();ops,rec=protocol();records=[];words=0
    for label,symbol,extent in rec:
        if symbol in expect['inputs']:a=expect['inputs'][symbol].copy()
        else:
            epoch=int(label.split('-')[1])
            a=(expect['configs'][epoch] if symbol=='row_config' else expect['statuses'][epoch] if symbol=='status' else expect['outputs'][symbol]).copy()
        if mutator is not None:a=mutator(label,a)
        relative='raw/'+label+'.npz';file=path/relative
        with file.open('xb') as f:np.savez_compressed(f,**{symbol:a})
        records.append(dict(label=label,symbol=symbol,file=relative,complete=True,bytes=file.stat().st_size,
                            sha256=sha(file),shape=list(a.shape),dtype=a.dtype.str));words+=a.size
    epochs=[dict(status='PASS_DEVICE_ROW_TREE_EPOCH',epoch=e,owners=4,checked_output_words=8240,active_and_padding_bits_checked=True) for e in (1,2)]
    cap=dict(records=records,operations=ops,epochs=epochs,error=None,stop_error=None)
    for e in (1,2):write(path/f'epoch-{e}-validation.json',epochs[e-1])
    write(path/'capture.json',cap)
    write(path/'result.json',dict(status='PASS_DEVICE_ROW_TREE_TWO_EPOCHS',entrypoint_calls=2,owners=4,output_words=16480,
        raw_record_count=24,raw_words=words,operation_count=38,epochs=epochs))
    return cap


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.expected=expected()

    def test_exact_complete_capture(self):
        path=OUT/'valid';make_capture(path,self.expected)
        result=captured(path,self.expected)
        self.assertEqual((result['raw_records'],result['raw_words'],result['operations']),(24,41120,38))

    def test_independently_wrong_numbers_with_consistent_file_hashes_rejected(self):
        for label in ('epoch-1-products','epoch-1-tree_nodes','epoch-2-prefix','epoch-2-status','epoch-1-q_bits-after'):
            def mutate(name,a):
                if name==label:a.flat[-1]^=1
                return a
            path=OUT/label;make_capture(path,self.expected,mutate)
            with self.assertRaises(AssertionError):captured(path,self.expected)

    def test_dtype_and_poison_rejected(self):
        for name in ('dtype','poison'):
            def mutate(label,a):
                if label=='epoch-1-products':
                    if name=='dtype':a=a.astype(np.int32)
                    else:a.fill(0xdeadbeef)
                return a
            path=OUT/name;make_capture(path,self.expected,mutate)
            with self.assertRaises(AssertionError):captured(path,self.expected)

    def test_protocol_and_partial_capture_rejected(self):
        for name in ('duplicate-call','missing-record','partial'):
            path=OUT/name;cap=make_capture(path,self.expected)
            if name=='duplicate-call':cap['operations'][0]=dict(operation='launch',symbol='fmain',epoch=3,status='completed')
            elif name=='missing-record':cap['records'].pop()
            else:cap['records'][0]['complete']=False
            # A test-mutated JSON record is generated, not a preserved real capture.
            with (path/'capture.json').open('w',encoding='utf8') as f:json.dump(cap,f)
            with self.assertRaises(AssertionError):captured(path,self.expected)


def main():
    global OUT
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();OUT=a.output;OUT.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=[(str(t),v) for t,v in r.failures+r.errors],scope='Synthetic returned records; no source/SDK/network',
        wall_seconds=time.perf_counter()-START,whole_process_cpu_seconds=time.process_time(),
        scripts={q.name:sha(q) for q in [Path(__file__),Path(__file__).with_name('audit_actual.py'),Path(__file__).with_name('audit_fixture.py'),Path(__file__).with_name('independent_model.py')]})
    write(OUT/'result.json',record);print(json.dumps(record));return 0 if r.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
