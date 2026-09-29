"""Offline control contracts and all35 initialized payload identities; no native call."""
import ast,copy,json,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import derive as d

def module(raw,name):
    m=types.ModuleType(name);exec(compile(raw,name,'exec'),m.__dict__);return m
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.made={a:d.outputs(a) for a in (5,6)}
    def test_both_syntax_identities_bounds_and_gate(self):
        for abi,files in self.made.items():
            c=d.config(abi);s=files['remote.py'].decode();scope={'__file__':str(c['output']/'remote.py'),'__name__':'remote_review'}
            exec(compile(s,'remote.py','exec'),scope)
            self.assertEqual(scope['PARAMS'],d.PARAMS);self.assertEqual(scope['NAMESPACE'],c['namespace']);self.assertEqual(scope['JOB'],c['job'])
            self.assertEqual(scope['BOUNDS']['compile_seconds'],600);self.assertEqual(scope['BOUNDS']['outer_seconds'],840)
            self.assertIn('--fabric-dims=14,7',s);self.assertIn('fabric_width=14',s)
            self.assertIn("memory['stored_compute_images']==35 and memory['max_low_memory_end']<=48128",s)
            self.assertIn("data.inspect_build(ROOT/'build',initializer)",s)
            self.assertIn(c['status'],s);self.assertNotIn('SDKRuntime',s)
            control=files['control.py'].decode();self.assertIn('ROOT=HERE.parents[4]',control)
            self.assertIn('initializer_manifest_sha256=INITIALIZER_SHA',control)
            self.assertIn('initializer_manifest_sha256=c.INITIALIZER_SHA',files['lifecycle.py'].decode())
    def test_source_contract_every_arm_and_wrong_policy(self):
        for abi,files in self.made.items():
            scope=dict(need=d.need,INITIALIZER_SHA=d.INITIALIZER_SHA);exec(d.contract(abi),scope)
            cm=json.loads((d.config(abi)['directory']/'manifest.json').read_bytes());im=json.loads((d.config(abi)['directory']/'initializer-manifest.json').read_bytes())
            scope['verify_sources_contract'](cm,im)
            for key,value in [('abi_version',11-abi),('maximum_completed_updates',201),('online_relative_residual',1e-6),('complete_system',False)]:
                bad=copy.deepcopy(cm);bad[key]=value
                with self.assertRaises(ValueError):scope['verify_sources_contract'](bad,im)
            self.assertEqual(d.identity((d.config(abi)['directory']/'manifest.json').read_bytes())['sha256'],d.CANDIDATES[abi])
            for name,w in cm['sources'].items():self.assertEqual(d.identity((d.config(abi)['directory']/'source'/name).read_bytes()),w)
    def test_initializer_manifest_all35_and_mutations(self):
        m=module(d.initializer_source(),'initializers');im=json.loads((d.config(5)['directory']/'initializer-manifest.json').read_bytes())
        proof=m.verify_manifest(im);self.assertEqual(len(proof),35);self.assertEqual(m.MATRIX['csr_values'],(196,'f4'))
        for key,value in [('width',40),('tile_count',34),('nnz',4238),('matrix_bytes_checked',41719)]:
            bad=copy.deepcopy(im);bad[key]=value
            with self.assertRaises(ValueError):m.verify_manifest(bad)
        bad=copy.deepcopy(im);bad['tiles'][1]['payload_sha256']=bad['tiles'][0]['payload_sha256']
        with self.assertRaises(ValueError):m.verify_manifest(bad)
    def test_synthetic_all35_elf_payload_coverage(self):
        m=module(d.initializer_source(),'initializers');im=json.loads((d.config(5)['directory']/'initializer-manifest.json').read_bytes())
        by={str(i).encode():dict(objects={n:dict(bytes=v['bytes'],sha256=v['sha256'],extent=v['extent']) for n,v in t['arrays'].items()},
            payload_sha256=t['payload_sha256'],load_destination_tokens=[],candidate_fabric_coordinates=[]) for i,t in enumerate(im['tiles'])}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'bin').mkdir()
            for i in range(35):(p/'bin'/('%d.elf'%i)).write_bytes(str(i).encode())
            with mock.patch.object(m,'initialized_objects',side_effect=lambda raw:by[raw]):
                r=m.inspect_build(p,im);self.assertEqual(r['compute_images'],35);self.assertEqual(r['logical_elements_checked'],13860)
                self.assertEqual(r['matrix_bytes_checked'],41720);self.assertEqual(r['status'],'PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS')
                self.assertFalse(r['runtime_placement_verified']);(p/'bin'/'34.elf').write_bytes(b'0')
                with self.assertRaises(ValueError):m.inspect_build(p,im)
    def test_custody_and_ack_keep_exact_outcome(self):
        for abi,files in self.made.items():
            s=files['control.py'].decode();tree=ast.parse(s)
            raw=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CUSTODY_SOURCE' for t in n.targets)))
            scope={'need':d.need};exec(raw,scope);validate=scope['validate_custody']
            st=dict(known_terminated=True,returncode=0,status='PASS_COMMAND',timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,
                hostlog_limit_exceeded=False,monitor_error=None,spawn_error=None,descendants_after_leader_exit=False,termination=None)
            op=dict(status=d.config(abi)['status'],compile_invocations=1,runtime_sessions_requested=0);validate(op,lambda _:st)
            for key,value in [('compile_invocations',2),('runtime_sessions_requested',1),('status','PASS_OTHER')]:
                with self.assertRaises(ValueError):validate(op|{key:value},lambda _:st)
            self.assertIn(d.config(abi)['status'],d.parent(abi).function(s,'ack_query'))
            self.assertIn("shutdown_timer_cancelled",s)
    def test_predecessor_explicit_and_queue(self):
        for abi in (5,6):
            for receipt in (None,'','0'*63,'G'*64):
                with self.assertRaises(ValueError):d.predecessor(receipt,abi)
        self.assertEqual(d.config(5)['prior'][1],'qeq-scalar-sum40x25-runtime-v1-20260923')
        self.assertEqual(d.config(6)['prior'][1],'qeq-cho105-abi5-full-runtime-v1-20260923')
    def test_all_qualification_gate_lookups(self):
        for abi,files in self.made.items():
            paths=d.qualification_paths(abi)
            node=next(n for n in ast.walk(ast.parse(files['control.py'])) if isinstance(n,ast.For) and isinstance(n.target,ast.Name)
                and n.target.id=='name' and isinstance(n.iter,ast.Tuple) and any(isinstance(v,ast.Constant) and v.value=='tests-v1/result.json' for v in n.iter.elts))
            for name in ast.literal_eval(node.iter):
                self.assertIn(name,paths)
                if name!='tests-v1/result.json':
                    result=json.loads(paths[name].read_bytes());self.assertTrue(result['passed']);self.assertEqual(result['returncode'],0)
            self.assertEqual(paths['candidate-prepare-tests'].parent.name,'prepare-tests-v2')
    def test_bootstrap_detaches_and_has_only_compile(self):
        for abi in (5,6):
            source,transport=d.bootstrap_source(abi);compile(source,'bootstrap','exec')
            self.assertIn(d.config(abi)['status'],source);self.assertIn('child.wait(timeout=840)',source)
            self.assertIn('start_new_session=True',source);self.assertNotIn('SDKRuntime',source)
            self.assertTrue(transport['deadline_epoch']>0)

if __name__=='__main__':unittest.main(verbosity=2)
