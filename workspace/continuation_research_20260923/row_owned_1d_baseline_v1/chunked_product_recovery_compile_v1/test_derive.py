"""Synthetic in-memory successor-control tests; no production generation or network."""
import ast
import copy
import json
from pathlib import Path
import types
import unittest
from unittest import mock
import derive as d

RECEIPT='a'*64
p=d.parent()
FIXTURE=p.HERE/'test_derive.py'
FIXTURE_SHA='c2c491386f24a321f7e0fea71f3d22ced1b3dd8af6ff62d7ed33c4cf9824aa05'


def fixture_helpers():
    raw=d.read(FIXTURE);d.need(d.item(raw)['sha256']==FIXTURE_SHA,'Pinned prior synthetic tests')
    nodes={n.name:ast.get_source_segment(raw.decode(),n) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
    code=nodes['synthetic_prior']
    code=d.once(code,"result = dict(status='PASS_COMPLETE_RETRIEVAL'","result = dict(status='PASS_RECOVERED_COMPLETE_RETRIEVAL'")
    for a,b in [("d.PRIOR/'runtime-v1/result.json'","new.RECOVERY/'recovery-v1/result.json'"),
                ("d.PRIOR/'acknowledgement-v1/result.json'","new.RECOVERY/'acknowledgement-v1/result.json'"),
                ("d.PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'","new.RECOVERY/'recovery-v1/retrieved/retrieval-manifest.json'"),
                ("d.PRIOR/'runtime-v1/retrieved/logs/runtime.status.json'","new.RECOVERY/'recovery-v1/retrieved/logs/runtime.status.json'")]:code=d.once(code,a,b)
    code=d.once(code,"TRANSPORT=d.TRANSPORT,load=lambda *args:verifier)",
        "TRANSPORT=d.TRANSPORT,load=lambda *args:verifier,RECOVERY=new.RECOVERY,\n"
        "        recovery_helpers=lambda:types.SimpleNamespace(admit=lambda receipt:dict(recovery_provenance=dict(original_transport_status='FAIL_TRANSPORT')),\n"
        "            require_ack=lambda receipt,proof:dict(receipt_sha256=receipt)))")
    proxy=types.SimpleNamespace(**p.__dict__);proxy.prior_function=d.prior_function
    scope=dict(d=proxy,new=d,RECEIPT=RECEIPT,json=json,Path=Path,types=types,mock=mock)
    exec(compile(code,'recovered-synthetic-predecessor','exec'),scope)
    return scope['synthetic_prior']


synthetic_prior=fixture_helpers()


def scopes(outputs):
    remote=types.ModuleType('synthetic_recovered_chunk_remote');remote.__file__=str(d.HERE/'remote.py')
    exec(compile(outputs['remote.py'],'in-memory-remote','exec'),remote.__dict__)
    control=dict(__name__='synthetic_recovery_control',__file__=str(d.HERE/'control.py'),SUPPLIED_REMOTE=remote)
    text=d.once(outputs['control.py'].decode(),"r=load(HERE/'remote.py','micro_remote')",'r=SUPPLIED_REMOTE')
    exec(compile(text,'in-memory-control','exec'),control)
    return remote,control


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=p.outputs(RECEIPT);cls.out=d.outputs(RECEIPT);cls.remote,cls.control=scopes(cls.out)

    def test_parent_pins_and_generated_source_syntax_only(self):
        self.assertEqual(d.item(d.read(d.PARENT))['sha256'],d.PARENT_SHA)
        for name,value in self.out.items():compile(value,name,'exec')
        for name in ('elf_initializers.py','test_initializers.py'):self.assertEqual(self.out[name],self.old[name])
        for name,pin in d.RECOVERY_PINS.items():self.assertEqual(d.item(d.read(d.RECOVERY/name))['sha256'],pin)

    def test_remote_compile_exactly_renamed_no_gate_change(self):
        normalized=self.out['remote.py'].decode().replace('row-owned1d-chunked-product-recovery-compile-v1','row-owned1d-chunked-product-compile-v1')
        normalized=normalized.replace(d.NAMESPACE,p.NAMESPACE)
        self.assertEqual(normalized.encode(),self.old['remote.py'])
        self.assertEqual(self.remote.JOB,d.JOB);self.assertEqual(self.remote.NAMESPACE,d.NAMESPACE)
        self.assertEqual(self.remote.CANDIDATE_SHA,p.CANDIDATE_SHA)
        self.assertEqual(self.remote.BOUNDS['compile_seconds'],1200)
        source=self.out['remote.py'].decode()
        for item in ("'--max-parallelism=2'","memory['stored_compute_images']==1000","memory['max_low_memory_end']<=48128",
                     "data.inspect_build(ROOT/'build',initializer)",'runtime_sessions_requested=0',p.STATUS):self.assertIn(item,source)

    def test_local_compilation_custody_and_bootstrap_functions_unchanged(self):
        def functions(raw):return {n.name:ast.get_source_segment(raw.decode(),n) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
        old=functions(self.old['control.py']);new=functions(self.out['control.py'])
        for name,body in old.items():
            normalized=new[name].replace('row-owned1d-chunked-product-recovery-compile-v1','row-owned1d-chunked-product-compile-v1')
            normalized=normalized.replace("'tests-v2/result.json'","'tests-v1/result.json'")
            if name not in ('prior','qualification_paths'):self.assertEqual(body,normalized,name)
        self.assertEqual(set(new)-set(old),{'recovery_helpers'})
        bootstrap=self.control['bootstrap']();compile(bootstrap,'bootstrap','exec')
        for text in ("all(v['phase']=='received'", "get('receipt_sha256')==prior_receipt",'digest(old)==prior_receipt',"('cslc','ld.lld','simfab','simulator','apptainer','singularity')"):
            self.assertIn(text,bootstrap)
        compile(self.control['ack_query']('b'*64),'successor-ACK','exec')

    def test_actual_candidate_source_gates_unchanged(self):
        candidate=json.loads(d.read(p.CANDIDATE/'candidate-v1/manifest.json'))
        initializer=json.loads(d.read(p.CANDIDATE/'candidate-v1/initializer-manifest.json'))
        for fn in (self.remote.verify_sources_contract,self.control['verify_sources_contract']):fn(candidate,initializer)
        for key,value in [('product_chunk_words',32),('accumulation_association_unchanged',False),('epoch',2),('native_arithmetic_equivalence_proven',True)]:
            bad=copy.deepcopy(candidate);bad[key]=value
            with self.assertRaises(ValueError):self.remote.verify_sources_contract(bad,initializer)

    def test_recovered_success_and_all_classified_failures(self):
        for status in (p.PRIOR_STATUS,'FAIL_PREFLIGHT','FAIL_RUNTIME','FAIL_POSTRUNTIME_CUSTODY'):
            result=synthetic_prior(status)
            self.assertEqual(result['operation_status'],status)
            self.assertEqual(result['original_transport_status'],'FAIL_TRANSPORT')
            self.assertTrue(result['original_failed_capture_preserved'])
            self.assertEqual(result['recovery_acknowledgement']['receipt_sha256'],RECEIPT)
        self.assertEqual(synthetic_prior('FAIL_RUNTIME',lambda x:x['command'].update(timeout=True,termination=dict(known_terminated=True)))['operation_returncode'],2)

    def test_unresolved_wrong_ack_or_unclean_success_rejected(self):
        faults=[lambda x:x['result'].update(status='FAIL_TRANSPORT'),
            lambda x:x['ack'].update(receipt_sha256='b'*64),lambda x:x['ack'].update(all_jobs_received=False),
            lambda x:x['ack'].update(live_compiler_linker_container_simulator=[{'pid':1}]),
            lambda x:x['command'].update(known_terminated=False),lambda x:x['command'].update(timeout=True),
            lambda x:x['command'].update(termination=dict(known_terminated=False)),
            lambda x:x['intent']['manifest'].update(files={'bad':dict(bytes=1,sha256='b'*64)}),
            lambda x:x['operation'].update(compile_invocations=1),lambda x:x['ack'].update(acknowledged_operation_status='FAIL_RUNTIME')]
        for index,fault in enumerate(faults):
            with self.subTest(index=index),self.assertRaises(ValueError):synthetic_prior(mutation=fault)
        with self.assertRaises(ValueError):synthetic_prior('FAIL_TRANSPORT')

    def test_exact_receipt_recovery_and_ACK_called_before_old_read_paths(self):
        text=d.prior_function()
        self.assertLess(text.index('recovered_helpers.admit(receipt)'),text.index('paths={'))
        self.assertLess(text.index('recovered_helpers.require_ack(receipt,recovered)'),text.index('paths={'))
        self.assertIn("PRIOR/'runtime-v1/intent.json'",text)
        self.assertIn("RECOVERY/'recovery-v1/result.json'",text)
        self.assertIn("RECOVERY/'recovery-v1/retrieved/logs/runtime.status.json'",text)
        scope=dict(PRIOR_EXPECTED_RECEIPT=RECEIPT,need=d.need,recovery_helpers=mock.Mock(side_effect=ValueError('Recovery not authenticated')))
        exec(compile(text,'early-recovery-gate','exec'),scope)
        with self.assertRaisesRegex(ValueError,'Recovery not authenticated'):scope['prior'](RECEIPT)
        scope['recovery_helpers'].assert_called_once()

    def test_qualification_paths_and_production_absence(self):
        paths=self.control['qualification_paths']()
        self.assertEqual(paths['recovery-source'],d.RECOVERY/'recover.py')
        self.assertEqual(paths['recovery-evidence-helper'],d.RECOVERY/'recovered_evidence.py')
        self.assertEqual(paths['unchanged-chunked-deriver'],d.PARENT)
        self.assertEqual(paths['tests-v2/result.json'],d.HERE/'tests-v2/result.json')
        for name in (*p.PINS,'changes.diff','derivation.json','preparation.json','attempt-v1'):
            self.assertFalse((d.HERE/name).exists(),name)

    def test_generation_requires_actual_complete_custody_before_outputs(self):
        with mock.patch.object(d,'admit_actual',side_effect=ValueError('No completed recovered ACK')),mock.patch.object(d,'outputs') as output:
            with self.assertRaisesRegex(ValueError,'No completed recovered ACK'):d.generate(RECEIPT)
            output.assert_not_called()
        for bad in (None,'a'*63,'A'*64):
            with self.assertRaises(ValueError):d.outputs(bad)


if __name__=='__main__':unittest.main(verbosity=2)
