"""Synthetic-only fixture and saved-output closure tests; no actual evidence."""
import copy
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import numpy as np
import audit_saved as a
import reduction_oracle as r
from binary32 import literal
from test_reduction import Tests as ArithmeticTests,raw_capture

HERE=Path(__file__).resolve().parent


def dump(path,value):
    with path.open('x') as stream:json.dump(value,stream,allow_nan=False)


def fixtures():
    q=np.asarray([literal(((i%5)-2)*.25) for i in range(192)],dtype=np.uint32)
    arrays=a.fixture_arrays(q)
    source=dict(global_rhs_bits=np.column_stack((q,q,q)))
    old=dict(charge_input={'scope':'synthetic'})
    meta=dict(schema=1,status='PASS_OFFLINE_REDUCTION_FIXTURE',primitive_only=True,
        source_pins=a.SOURCE_PINS,source_charge_provenance=old['charge_input'],
        geometry=dict(nrows=192,ncols=192,width=8,height=8,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24),
        capacities=dict(max_local_nnz=200,max_local_nnz_cols=24,max_local_nnz_rows=24),
        call_sequence=[dict(epoch=i+1,mode=m,case=c) for i,(m,c) in enumerate(a.SEQUENCE)],
        arrays={name:dict(shape=list(v.shape),dtype=v.dtype.str,raw_bytes=v.nbytes) for name,v in arrays.items()},
        entrypoint_calls=10,scalar_mode_calls=4,packed_mode_calls=4,wrapper_mode_calls=2,output_scalars=1536,solver_runs=0,SDK_calls=0)
    return meta,arrays,old,source


def saved_capture(root,arrays):
    root.mkdir();(root/'raw').mkdir();records=[];epochs=[];operations=[]
    names=['run_config','input_bits','output_bits','input_echo_bits','lane_status','body_status','wrapper_status',
           'time_words','cumulative_errors','precheck_result','ready_result','done_result',
           'arithmetic_status','directional_history','owner_arrivals','owner_final_state']
    for i,(mode,case) in enumerate(a.SEQUENCE):
        epoch=i+1;label=f'epoch-{epoch:02d}';inputs=arrays['input_'+case]
        raw=raw_capture(inputs,epoch,mode)
        before=dict(run_config=raw['run_config'].copy(),input_bits=inputs.copy(),
                    output_bits=np.full((8,8,3),a.HOST_POISON,dtype=np.uint32))
        for suffix,data in [('-before',before),('',raw)]:
            relative='raw/'+label+suffix+'.npz';path=root/relative
            with path.open('xb') as stream:np.savez_compressed(stream,**data)
            records.append(dict(label=label+suffix,file=relative,complete=True,bytes=path.stat().st_size,sha256=a.sha(path)))
        checked=r.audit_epoch(inputs,raw,epoch,mode)
        verdict=dict(epoch=epoch,mode=mode,case=case,status='PASS_REDUCTION_PROTOCOL_EPOCH',
                     **checked['root_clock'],source_SUM_calls=checked['source_SUM_calls'],output_bits=checked['output_bits'],
                     metric='Instrumented same-root READY release to DONE gather; wrapper not subtracted')
        dump(root/(label+'-validation.json'),verdict);epochs.append(verdict)
        operations.extend(dict(operation='h2d',symbol=n,status='completed') for n in ('run_config','input_bits','output_bits'))
        operations.extend(dict(operation='d2h',symbol=n,status='completed') for n in ('run_config','input_bits','output_bits'))
        operations.append(dict(operation='launch',symbol='start',epoch=epoch,status='completed'))
        operations.extend(dict(operation='d2h',symbol=n,status='completed') for n in names)
    capture=dict(records=records,epochs=epochs,operations=operations,error=None,stop_error=None)
    result=dict(status=a.STATUS,independent_saved_replay_required=True,epochs=epochs,entrypoint_calls=10,
                scalar_mode_calls=4,packed_mode_calls=4,wrapper_mode_calls=2,output_scalars=1536)
    dump(root/'capture.json',capture);dump(root/'result.json',result)
    return capture,result


class SavedTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='synthetic-saved-',dir=HERE)
        self.path=Path(self.temp.name).resolve()
        self.assertEqual(self.path.parent,HERE.resolve());self.addCleanup(self.temp.cleanup)

    def test_independent_fixture_matches_producer_on_synthetic_charges(self):
        meta,arrays,old,source=fixtures()
        spec=importlib.util.spec_from_file_location('synthetic_only_fixture_builder',HERE.parent/'host/build_fixture.py')
        builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
        actual=builder.construct(source['global_rhs_bits'][:,2].copy())
        self.assertEqual(set(actual),set(arrays))
        for key in arrays:np.testing.assert_array_equal(actual[key],arrays[key])
        self.assertEqual(a.check_fixture(meta,arrays,old,source)['source_matrix_products'],0)

    def test_fixture_source_bits_and_provenance_are_not_trusted(self):
        meta,arrays,old,source=fixtures()
        for name in arrays:
            corrupted={k:v.copy() for k,v in arrays.items()};corrupted[name].flat[0]^=np.uint32(1)
            with self.subTest(name=name),self.assertRaises(ValueError):a.check_fixture(meta,corrupted,old,source)
        changed=copy.deepcopy(meta);changed['source_pins']={'manifest':'0'*64,'arrays':'0'*64}
        with self.assertRaises(ValueError):a.check_fixture(changed,arrays,old,source)
        changed=copy.deepcopy(meta);changed['call_sequence'][0]['mode']=1
        with self.assertRaises(ValueError):a.check_fixture(changed,arrays,old,source)

    def test_complete_capture_words_operations_and_cycles(self):
        _,arrays,_,_=fixtures();root=self.path/'complete';capture,result=saved_capture(root,arrays)
        audit=a.check_capture(root,arrays,capture,result)
        self.assertEqual((audit['raw_records'],audit['staging_words'],audit['operation_receipts']),(20,161920,230))
        self.assertEqual((audit['numeric_output_words'],audit['poison_output_words']),(1536,384))

    def test_failed_partial_changed_or_reordered_capture_rejected(self):
        _,arrays,_,_=fixtures();root=self.path/'mutations';capture,result=saved_capture(root,arrays)
        for kind in ('error','stop','partial','hash','path','order','missing','operation'):
            bad=copy.deepcopy(capture)
            if kind=='error':bad['error']='failed'
            if kind=='stop':bad['stop_error']='failed'
            if kind=='partial':bad['records'][1]['complete']=False
            if kind=='hash':bad['records'][1]['sha256']='0'*64
            if kind=='path':bad['records'][1]['file']='../outside.npz'
            if kind=='order':bad['records'][0],bad['records'][1]=bad['records'][1],bad['records'][0]
            if kind=='missing':bad['records'].pop()
            if kind=='operation':bad['operations'][0]['status']='started'
            with self.subTest(kind=kind),self.assertRaises(ValueError):a.check_capture(root,arrays,bad,result)
        dump(root/'unexpected.json',{})
        with self.assertRaises(ValueError):a.check_capture(root,arrays,capture,result)

    def test_prelaunch_poison_echo_and_native_witness(self):
        _,arrays,_,_=fixtures();root=self.path/'poison';capture,result=saved_capture(root,arrays);original=a.load_arrays
        for field in ('input_bits','output_bits','run_config'):
            def altered(path):
                data=original(path)
                if Path(path).name=='epoch-01-before.npz':data[field].flat[0]^=np.uint32(1)
                return data
            with self.subTest(field=field),patch.object(a,'load_arrays',side_effect=altered),self.assertRaises(ValueError):
                a.check_capture(root,arrays,capture,result)

    def test_actual_root_driver_complete_fake_session_custody(self):
        # Executes only the real host driver's orchestration on its fake SDK.
        # No SDK import, source fixture, matrix, network or actual device exists.
        spec=importlib.util.spec_from_file_location('root_fake_packing_tests',HERE.parent/'host/test_driver.py')
        host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
        _,arrays,_,_=fixtures();root=self.path/'root-fake';root.mkdir()
        with contextlib.redirect_stderr(io.StringIO()):
            result=host.d.run_session('fake-only',arrays,root,lambda:(host.Fake,host.Types,host.Types))
        dump(root/'result.json',result)
        capture=json.loads((root/'capture.json').read_bytes())
        verdict=a.check_capture(root,arrays,capture,result)
        self.assertEqual((verdict['raw_records'],verdict['staging_words'],verdict['operation_receipts']),
                         (20,161920,230))
        self.assertTrue(all(e['root_clock']['cycles']==100 for e in verdict['epochs']))


if __name__=='__main__':
    start=time.perf_counter()
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(ArithmeticTests),
                             unittest.defaultTestLoader.loadTestsFromTestCase(SavedTests)])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sources={p.name:a.sha(p) for p in (HERE/'binary32.py',HERE/'reduction_oracle.py',HERE/'audit_saved.py',
                                      HERE/'test_reduction.py',HERE/'test_saved.py',HERE.parent/'host/build_fixture.py',
                                      HERE.parent/'simulator_driver.py')}
    print(json.dumps(dict(passed=result.wasSuccessful(),groups=result.testsRun,wall_seconds=time.perf_counter()-start,
                         cpu_seconds=time.process_time(),source_sha256=sources,scope='Synthetic fixtures/captures only; no actual data read')))
    raise SystemExit(0 if result.wasSuccessful() else 2)
