"""Bounded in-memory compile control regressions; no prepare or remote action."""
import ast,copy,json,types,unittest
from unittest.mock import patch
import derive as d

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.outputs=d.outputs()
    def test_fixed_candidate_closed_sources(self):
        raw=(d.CANDIDATE/'candidate-v1/manifest.json').read_bytes()
        self.assertEqual(d.ident(raw)['sha256'],d.CANDIDATE_SHA)
        c=json.loads(raw);scope={'need':d.need};exec(d.CONTRACT,scope)
        scope['verify_sources_contract'](c)
        for n,p in c['sources'].items():self.assertEqual(d.ident((d.CANDIDATE/'candidate-v1/source'/n).read_bytes()),p)
        for key,value in [('parameters',dict(pcols=8,prows=8)),('total_collectives',38),('body_collectives',11),('native_fit_proven',True)]:
            bad=copy.deepcopy(c);bad[key]=value
            with self.assertRaises(ValueError):scope['verify_sources_contract'](bad)
    def test_remote_one_compile_no_matrix_or_runtime(self):
        text=self.outputs['remote.py'].decode();scope={}
        for node in ast.parse(text).body:
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('BOUNDS','PARAMS') for t in node.targets):exec(compile(ast.Module([node],[]),'selected','exec'),scope)
        self.assertEqual(scope['PARAMS'],dict(pcols=40,prows=25))
        self.assertEqual(scope['BOUNDS']['compile_seconds'],600)
        self.assertEqual(scope['BOUNDS']['runner_seconds'],780)
        self.assertEqual(scope['BOUNDS']['outer_seconds'],840)
        main=d.function(text,'main');self.assertEqual(main.count('support.command('),1)
        self.assertIn("memory['stored_compute_images']==1000",main)
        self.assertIn("memory['max_low_memory_end']<=48128",main)
        self.assertIn("'--max-parallelism=2'",main)
        self.assertIn('matrix_operations=0',main)
        self.assertNotIn('elf_initializers',main);self.assertNotIn('runtime.status',main)
        self.assertIn(d.STATUS,main)
    def test_bootstrap_detached_closed_publication_and_deadline(self):
        text,contract=d.bootstrap_source()
        self.assertEqual(contract['deadline_epoch'],1790190000)
        self.assertIn('child.wait(timeout=840)',text)
        self.assertLess(text.index('os.setsid()'),text.index('child=subprocess.Popen('))
        self.assertLess(text.index('sys.stdout.flush();sys.stderr.flush()'),text.index('files={};excluded={}'))
        self.assertIn("old=P(prior_namespace)/'retrieval-manifest.json'",text)
        self.assertNotIn("print('EVIDENCE '",text)
        self.assertNotIn("exit_code']==120",text)
    def test_custody_rejects_extra_compile_runtime_and_unresolved(self):
        s=self.outputs['control.py'].decode()
        raw=next(n.value for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='CUSTODY_SOURCE' for v in n.targets))
        scope={'need':d.need};exec(ast.literal_eval(raw),scope);check=scope['validate_custody']
        status=dict(known_terminated=True,returncode=0,status='PASS_COMMAND',termination=None,
            timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
            monitor_error=None,spawn_error=None,descendants_after_leader_exit=False)
        op=dict(status=d.STATUS,compile_invocations=1,runtime_sessions_requested=0)
        check(op,lambda n:status)
        for key,value in [('compile_invocations',2),('runtime_sessions_requested',1),('status','PASS_UNKNOWN')]:
            with self.assertRaises(ValueError):check(op|{key:value},lambda n:status)
        with self.assertRaises(ValueError):check(op,lambda n:status|{'known_terminated':False})
        check(op|{'status':'FAIL_COMPILE'},lambda n:status|{'returncode':1,'status':'FAIL_COMMAND'})
    def test_qualification_lookups_and_source_preservation(self):
        q=d.qualification_paths();s=self.outputs['control.py'].decode()
        fn=d.function(s,'prepare');tree=ast.parse(fn)
        loops=[n for n in ast.walk(tree) if isinstance(n,ast.For) and isinstance(n.iter,ast.Tuple)]
        for n in loops:
            for key in ast.literal_eval(n.iter):self.assertIn(key,q)
        for name in ('ack_query','acknowledge','payload'):
            self.assertEqual(d.function(d.common(d.readpin(d.BASE/'control.py',d.PINS['control.py'])),name),d.function(s,name))
        self.assertIn(d.NAMESPACE,self.outputs['remote.py'].decode())
        self.assertNotIn('prior_preserved=',self.outputs['lifecycle.py'].decode())
        self.assertEqual(self.outputs['collector.py'],d.readpin(d.DETACHED/'collector.py',d.DETACHED_PINS['collector.py']))
    def test_no_predecessor_default_or_ack_bypass(self):
        for value in (None,'', 'placeholder','0'*63):
            with self.assertRaises(ValueError):d.predecessor(value)
        body=d.function((d.HERE/'derive.py').read_text(),'predecessor')
        self.assertIn('verify_local(receipt)',body)
        self.assertIn("shutdown_timer_cancelled=True",body)
        self.assertIn("'known_terminated'",body)
        self.assertIn("'FAIL_RUNTIME':1",body)
    def test_no_operational_generation_in_tests(self):
        for raw in self.outputs.values():ast.parse(raw)
        self.assertFalse((d.HERE/'preparation.json').exists())

if __name__=='__main__':unittest.main(verbosity=2)
