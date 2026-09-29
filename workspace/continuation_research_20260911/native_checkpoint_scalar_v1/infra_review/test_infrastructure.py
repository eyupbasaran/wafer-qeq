"""Small infrastructure-adapter tests; no actual evidence, SDK or array loads."""
import ast
import copy
import datetime
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import inspect_infrastructure as audit

HERE=Path(__file__).resolve().parent


class Tests(unittest.TestCase):
    def test_process_predicates_fail_closed_and_wait_allowance_is_explicit(self):
        record=dict(status='PASS_COMMAND',returncode=0,known_terminated=True,termination=None,
            timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,monitor_error=None,
            spawn_error=None,descendants_after_leader_exit=[],wall_seconds=180.)
        self.assertTrue(audit.clean_command(record,180))
        for key,value in [('returncode',2),('known_terminated',False),('termination',{}),('timeout',True),
            ('trace_limit_exceeded',True),('simlog_limit_exceeded',True),('monitor_error','x'),
            ('spawn_error','x'),('descendants_after_leader_exit',[9]),('wall_seconds',202),('wall_seconds',True)]:
            changed=dict(record);changed[key]=value
            self.assertFalse(audit.clean_command(changed,180),key)

    def test_exact_operation_and_host_stage_order(self):
        operations=audit.expected_operations()
        self.assertEqual(len(operations),96)
        self.assertEqual(sum(o['operation']=='h2d' for o in operations),24)
        self.assertEqual(sum(o['operation']=='d2h' for o in operations),69)
        self.assertEqual(sum(o['operation']=='launch' for o in operations),3)
        values=[(n,None,None) for n in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
        for op in operations:
            name='entrypoint' if op['operation']=='launch' else op['operation']
            values.extend((name+'_'+part,op['symbol'],op['epoch']) for part in ('begin','end'))
        values.extend((n,None,None) for n in ('stop_begin','stop_end'))
        start=datetime.datetime(2026,9,11,tzinfo=datetime.timezone.utc)
        stages=[dict(host_stage=n,field=f,epoch=e,utc=(start+datetime.timedelta(milliseconds=i)).isoformat())
                for i,(n,f,e) in enumerate(values)]
        self.assertEqual(len(stages),200)
        audit.stage_contract(stages,operations,1.)
        for mutation in ('missing','field','time','zone'):
            changed=copy.deepcopy(stages)
            if mutation=='missing':changed.pop()
            if mutation=='field':changed[7]['field']='not-the-input'
            if mutation=='time':changed[-1]['utc']=start.isoformat()
            if mutation=='zone':changed[-1]['utc']='2026-09-11T00:00:01'
            with self.assertRaises(ValueError,msg=mutation):audit.stage_contract(changed,operations,1.)

    def test_component_clock_and_count_contract_without_arithmetic(self):
        call=dict(epoch=1,input='A',status='PASS_CHECKPOINT_SCALAR_PROTOCOL_CALL',start=100,end=200,cycles=100,
            body_SUM_calls=3,wrapper_allreduce_calls=3,total_allreduce_calls=6,native_H_calls=0,
            independent_exact_bit_audit_required=True)
        audit.call_contract(call,1,'A')
        for key,value in [('epoch',2),('input','B'),('start',0),('end',100),('cycles',99),('end',2**48),
                          ('body_SUM_calls',4),('native_H_calls',1),('independent_exact_bit_audit_required',False)]:
            changed=dict(call);changed[key]=value
            with self.assertRaises(ValueError,msg=key):audit.call_contract(changed,1,'A')

    def test_hash_canonical_json_and_source_scope(self):
        self.assertEqual(audit.canonical('runtime-output/raw/epoch-01.npz'),'runtime-output/raw/epoch-01.npz')
        for value in ('../outside','/outside','C:outside','x\\y','./x','x//y','.',None):
            with self.assertRaises(ValueError):audit.canonical(value)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'test.json'
            path.write_bytes(b'{"value":1}')
            self.assertEqual(audit.identity(path),dict(bytes=11,sha256=hashlib.sha256(b'{"value":1}').hexdigest()))
            self.assertEqual(audit.read(path),dict(value=1))
            for value in (b'{"x":1,"x":2}',b'{"x":NaN}'):
                path.write_bytes(value)
                with self.assertRaises(ValueError):audit.read(path)
            with self.assertRaises(ValueError):audit.identity(root)
        with patch.object(audit.time,'monotonic',return_value=audit.START+56):
            with self.assertRaises(ValueError):audit.guard()
        source=Path(audit.__file__).read_text();tree=ast.parse(source)
        imported={name.name for node in ast.walk(tree) if isinstance(node,ast.Import) for name in node.names}
        self.assertFalse(imported&{'numpy','scipy','subprocess','socket','requests'})
        self.assertNotIn('SdkRuntime',source)
        self.assertEqual(audit.BOUNDS,dict(compile_seconds=180,runtime_seconds=480,runner_seconds=780,
            transport_seconds=1020,evidence_seconds=90,reap_seconds=5,term_seconds=10,kill_seconds=10))


if __name__=='__main__':
    sources={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
             for name in ('inspect_infrastructure.py','test_infrastructure.py')}
    tested=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    unchanged=sources=={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in sources}
    print(json.dumps(dict(tests=tested.testsRun,passed=tested.wasSuccessful() and unchanged,
        sources=sources,unchanged_tested_sources=unchanged,actual_evidence_reads=0,numerical_array_loads=0,
        SDK_sessions=0,network_actions=0)))
    raise SystemExit(0 if tested.wasSuccessful() and unchanged else 2)
