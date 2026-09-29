"""Tiny compiler-source/custody tests. No processes or network."""
import ast,copy,json,types,unittest
from pathlib import Path
import derive as d
SHA='883656d3a91b9a0f2b40d37cb25135deb69e918a0a18b47fe9d1852ea509183b'

def module(raw,path):
    m=types.ModuleType('packing_test_'+Path(path).stem);m.__file__=str(path)
    exec(compile(raw,str(path),'exec'),m.__dict__);return m

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.made=d.outputs(SHA)
    def test_exact_geometry_and_unix_identity(self):
        r=module(self.made['remote.py'],d.HERE/'remote.py')
        self.assertEqual(r.PARAMS,dict(cases=14,capacity=1276))
        self.assertEqual((r.BOUNDS['compile_seconds'],r.BOUNDS['runner_seconds'],r.BOUNDS['outer_seconds']),(600,780,840))
        self.assertEqual((r.JOB,r.NAMESPACE),(d.JOB,d.NAMESPACE))
        s=self.made['remote.py'].decode()
        for expected in ("os.getuid()==1000","'--fabric-dims=8,3'","'--max-parallelism=2'",
             "memory['stored_compute_images']==1","memory['max_low_memory_end']<=48128"):
            self.assertIn(expected,s)
        self.assertNotIn('elf_initializers',s);self.assertNotIn('sdk_runtime',s)
    def test_closed_candidate_abi_and_false_claims(self):
        r=module(self.made['remote.py'],d.HERE/'remote.py');cm=d.read(d.CANDIDATE/'manifest.json')
        r.verify_sources_contract(cm)
        for key,value in (('params',dict(cases=14,capacity=1280)),('geometry',dict(width=2,height=1)),
            ('SDK_calls',349),('oracle_remote',True),('entrypoints',['start'])):
            bad=copy.deepcopy(cm);bad[key]=value
            with self.assertRaises(ValueError):r.verify_sources_contract(bad)
        bad=copy.deepcopy(cm);bad['source_files']['oracle-local-only.npz']={'bytes':0,'sha256':'0'*64}
        with self.assertRaises(ValueError):r.verify_sources_contract(bad)
    def test_detachment_deadline_and_custody(self):
        raw,c=d.bootstrap_source(SHA)
        self.assertEqual(c['deadline_utc'],'2026-09-23T19:00:00+00:00')
        self.assertEqual(c['outer_seconds'],840)
        self.assertFalse(c['automatic_retry'] or c['arm_shutdown'] or c['acknowledge_guard'])
        self.assertIn(d.STATUS,raw);self.assertIn('child.wait(timeout=840)',raw)
        tree=ast.parse(self.made['control.py'].decode())
        literal=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='CUSTODY_SOURCE' for v in n.targets))
        scope={'need':d.need};exec(literal,scope)
        status=dict(known_terminated=True,returncode=0,status='PASS_COMMAND',termination=None,
            **{k:False for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')})
        op=dict(compile_invocations=1,runtime_sessions_requested=0,status=d.STATUS)
        scope['validate_custody'](op,lambda _:status)
        for mutation in ({'compile_invocations':2},{'runtime_sessions_requested':1},{'status':'PASS_SOLVER'}):
            with self.assertRaises(ValueError):scope['validate_custody'](op|mutation,lambda _:status)
        with self.assertRaises(ValueError):scope['validate_custody'](op,lambda _:status|{'known_terminated':False})
    def test_only_named_geometry_adaptation(self):
        parent=d.pin(d.PARENT/'remote.py',d.PINS['remote.py']).decode();new=self.made['remote.py'].decode()
        # Critical low-level source functions remain byte-identical.
        for name in ('identity','load','interrupt','detached_initial_transport'):
            self.assertEqual(d.function(parent,name),d.function(new,name))
        self.assertEqual(self.made['collector.py'],d.pin(d.PARENT/'collector.py',d.PINS['collector.py']))
        self.assertIn("'source/kernel.csl','source/layout.csl','candidate-manifest.json','remote.py','process_support.py','elf_gate.py'",self.made['control.py'].decode())
    def test_actual_preserved_failed_predecessor(self):
        proof=d.predecessor(d.PRIOR_RECEIPT)
        self.assertEqual((proof['operation_status'],proof['operation_returncode']),('FAIL_INITIALIZERS',2))
        self.assertTrue(proof['known_terminated'] and proof['exact_ACK_verified'])
        self.assertFalse(proof['scientific_success_required'])
        with self.assertRaises(ValueError):d.predecessor(None)
    def test_actual_source_and_export_names(self):
        cm=d.read(d.CANDIDATE/'manifest.json')
        for name,p in cm['source_files'].items():self.assertEqual(d.ident((d.CANDIDATE/name).read_bytes()),p)
        kernel=(d.CANDIDATE/'source/kernel.csl').read_text();layout=(d.CANDIDATE/'source/layout.csl').read_text()
        for name in cm['exports']:
            self.assertIn('"'+name+'"',kernel);self.assertIn('"'+name+'"',layout)
        self.assertNotIn('oracle',kernel.lower());self.assertEqual(d.candidate_sha(SHA),SHA)
        with self.assertRaises(ValueError):d.candidate_sha('0'*64)

if __name__=='__main__':unittest.main()
