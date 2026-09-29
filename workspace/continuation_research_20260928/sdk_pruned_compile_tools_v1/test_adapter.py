"""Local import/AST/mutation tests. No prepare, package, process or network."""
import ast
import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
CANDIDATE=HERE.parent/'sdk_resident_pruned_v1/candidate-v1'
OLD=HERE.parent/'sdk_resident_compile_tools_v1'


class AdapterTests(unittest.TestCase):
    def setUp(self):
        for target in ('subprocess.Popen','subprocess.run','subprocess.check_output','socket.socket'):
            p=patch(target,side_effect=AssertionError('NO PROCESS OR NETWORK'));p.start();self.addCleanup(p.stop)
        def load(name,path):
            s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
        self.a=load('sdk_pruned_adapter_test',HERE/'adapter.py');self.c,self.ack=self.a.dependencies()
        self.old=load('sdk_old_adapter_test',OLD/'adapter.py')
        # These gates ensure no unit test can accidentally create real prepared artifacts.
        for name in ('prepare',):
            p=patch.object(self.a,name,side_effect=AssertionError('PREPARE FORBIDDEN'));p.start();self.addCleanup(p.stop)
        for name in ('package','save','save_bytes','run_once','launch','collect'):
            p=patch.object(self.c,name,side_effect=AssertionError('OUTPUT/TRANSPORT FORBIDDEN'));p.start();self.addCleanup(p.stop)

    def test_controller_byte_identical_and_import_roots(self):
        self.assertEqual((HERE/'control.py').read_bytes(),(OLD/'control.py').read_bytes())
        self.assertEqual(self.c.DEADLINE,1790629200)
        self.assertEqual(self.c.BOOT,'f8e6ec29-0289-483e-b26e-de0fb325fd54')
        self.assertEqual(Path(self.c.__file__).resolve(),HERE/'control.py')
        self.assertEqual(self.c.WORKSPACE,HERE.parents[1])
        self.assertEqual(Path(self.ack.__file__).resolve(),self.a.BASE/'acknowledge.py')

    def test_candidate_closed1009_sources_and_no_runtime_payload(self):
        cm,raw,files=self.a.validate_candidate(self.c,CANDIDATE)
        self.assertEqual(self.c.ident(raw)['sha256'],self.a.CANDIDATE_SHA)
        self.assertEqual(len(files),1011)
        self.assertEqual(cm['compiler_params'],self.a.PARAMS)
        self.assertEqual(sum(n.startswith('source/matrix/') for n in files),1000)
        self.assertEqual(set(files),{'candidate-manifest.json','remote_compile.py'}|{'source/'+n for n in cm['sources']})
        self.assertFalse(any(n.endswith(('.npz','.npy')) for n in files))
        self.assertEqual(cm['source_edit']['deleted_bytes'],434)
        self.assertEqual(cm['max_h'],400);self.assertEqual(cm['max_updates'],200)
        self.assertEqual(cm['online_tolerance'],5e-7);self.assertEqual(cm['neutrality_tolerance'],2**-24)

    def test_remote_compiler_exactly_unchanged(self):
        raw=self.a.remote_source(self.c)
        self.assertEqual(raw,self.old.remote_source(self.c))
        source=raw.decode();tree=ast.parse(source)
        for s in ("m['compile_seconds']==1200","support.command('compile',args,1200",
                  "'--fabric-dims=47,27'","'--fabric-offsets=4,1'",'max(ends)<=48128',
                  'runtime_sessions_requested=0','compile_invocations=1'):
            self.assertIn(s,source)
        self.assertNotIn('SdkRuntime',source);self.assertNotIn('Simulator',source)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0].value,'compile')

    def test_adapter_AST_fresh_namespace_and_whole_bound(self):
        code=self.a.adapted_source();ast.parse(code)
        self.assertIn("time.time()+1680<c.DEADLINE",code)
        self.assertNotIn('1680+4020',code)
        self.assertIn("namespace='/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-'+version",code)
        self.assertIn("job='qeq-sdkresident3000-pruned-compile-'+version+'-20260928'",code)
        self.assertNotIn('fixture_input_sha256=',code)
        self.assertIn('runtime_inputs_packaged=False',code)
        self.assertIn('automatic_retry=False',code)
        self.assertIn("'ConnectionAttempts=1'",self.c._code)

    def mock_prepared(self):
        pin=self.c.ident((HERE/'adapter.py').read_bytes())
        return dict(adapter=pin,dependencies=self.a.PINS,manifest=dict(adapter=pin,arm='sdk',
            params=copy.deepcopy(self.a.PARAMS),execution_policy=self.a.POLICY,fault_model=self.a.FAULT,
            runtime_inputs_packaged=False,candidate_manifest_sha256=self.a.CANDIDATE_SHA,
            namespace='/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v1',
            files={'remote_compile.py':self.c.ident(self.a.remote_source(self.c))}))

    def test_prepared_gate_synthetic_metadata_only(self):
        p=self.mock_prepared()
        with patch.object(self.c,'prepared',return_value=p):
            self.assertIs(self.a.prepared(self.c,HERE/'NOT_CREATED'),p)
        self.assertFalse((HERE/'NOT_CREATED').exists())

    def test_reject_old_namespace_in_prepared_gate(self):
        p=self.mock_prepared();p['manifest']['namespace']='/home/ubuntu/qeq-sdkresident3000-20260928-compile-v1'
        with patch.object(self.c,'prepared',return_value=p),self.assertRaisesRegex(ValueError,'Separate SDK namespace'):
            self.a.prepared(self.c,HERE/'NOT_CREATED')

    def test_reject_old_candidate_pin_and_runtime_claim(self):
        for key,value in (('candidate_manifest_sha256',self.old.CANDIDATE_SHA),('runtime_inputs_packaged',True)):
            p=self.mock_prepared();p['manifest'][key]=value
            with patch.object(self.c,'prepared',return_value=p),self.assertRaisesRegex(ValueError,'SDK manifest scope'):
                self.a.prepared(self.c,HERE/'NOT_CREATED')

    def test_reject_geometry_mutation(self):
        p=self.mock_prepared();p['manifest']['params']['nrows']=2999
        with patch.object(self.c,'prepared',return_value=p),self.assertRaisesRegex(ValueError,'SDK manifest scope'):
            self.a.prepared(self.c,HERE/'NOT_CREATED')

    def test_reject_manifest_bitflip(self):
        regular=self.c.regular
        with patch.object(self.c,'regular',side_effect=lambda p:regular(p)+(b' ' if p==CANDIDATE/'manifest.json' else b'')):
            with self.assertRaisesRegex(ValueError,'Exact independently reviewed pruned'):
                self.a.validate_candidate(self.c,CANDIDATE)

    def test_reject_source_bitflip(self):
        regular=self.c.regular
        with patch.object(self.c,'regular',side_effect=lambda p:regular(p)+(b' ' if p==CANDIDATE/'source/kernel.csl' else b'')):
            with self.assertRaisesRegex(ValueError,'Exact resident source kernel'):
                self.a.validate_candidate(self.c,CANDIDATE)

    def test_pinned_bootstrap_ack_and_collection_inherited(self):
        for n,sha in self.a.PINS.items():
            self.assertEqual(self.c.ident((self.a.BASE/n).read_bytes())['sha256'],sha)
        self.assertEqual(self.a.PINS,self.old.PINS)
        self.assertIn("operation['runtime_sessions_requested']==0",self.ack.REMOTE)
        self.assertIn("guard+['cancel']",self.ack.REMOTE)
        bootstrap=(self.a.BASE/'bootstrap.py').read_text()
        self.assertIn("time.time()+1680<manifest['deadline_epoch']",bootstrap)
        self.assertIn('child.wait(timeout=1440)',bootstrap)


if __name__=='__main__':unittest.main(verbosity=2)
