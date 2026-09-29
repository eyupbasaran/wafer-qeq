"""Synthetic local tests only; no candidate preparation or remote operations."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('compensated_compile_test',HERE/'compile_adapter.py')
a=importlib.util.module_from_spec(s);s.loader.exec_module(a)

class Tests(unittest.TestCase):
    def test_deadline_and_original_identities(self):
        c,ack=a.dependencies()
        self.assertEqual(c.DEADLINE,1790456400)
        self.assertEqual(c.BOOT,'f8e6ec29-0289-483e-b26e-de0fb325fd54')
        self.assertIn("guard+['cancel']",ack.REMOTE)
        self.assertIn('DEADLINE=1790449200',(a.BASE/'control.py').read_text())
        self.assertEqual(Path(c.__file__).resolve(),HERE/'control.py')

    def test_compiler_and_budget_unchanged(self):
        c,_=a.dependencies();text=a.remote_source(c).decode()
        self.assertIn("support.command('compile',args,1200",text)
        self.assertIn("elf.inspect_build(ROOT/'build',m['params']",text)
        self.assertIn("'--max-parallelism=2'",text)
        self.assertIn('time.time()+1680+4020<c.DEADLINE',a.adapted_source())
        self.assertEqual(len(a.PARAMS),10)
        self.assertNotIn('qeq-sdkbridge3000',a.adapted_source())

    def test_actual_prepare_and_prepared_signature(self):
        c,_=a.dependencies()
        cm={'sources':{'kernel.csl':{'bytes':1,'sha256':'0'*64}}}
        raw=json.dumps(cm).encode()
        files={'candidate-manifest.json':raw,'remote_compile.py':a.remote_source(c)}
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            out=Path(td)/'synthetic'
            with patch.object(a,'validate_candidate',return_value=(cm,raw,files)):
                value=a.prepare(c,Path(td)/'candidate',out,'v1')
            prepared=a.prepared(c,out);m=prepared['manifest']
            self.assertEqual(m['deadline_epoch'],1790456400)
            self.assertEqual(m['compile_seconds'],1200)
            self.assertEqual(m['params'],a.PARAMS)
            self.assertEqual(m['namespace'],'/home/ubuntu/qeq-sdkcomp3000-20260926-compile-v1')
            self.assertEqual(value['remote_writes'],0)
            self.assertIn("time.time()+1680<manifest['deadline_epoch']",(out/'bootstrap.py').read_text())
            prepared['manifest']['deadline_epoch']=1790449200
            with patch.object(c,'regular',side_effect=lambda p: json.dumps(prepared).encode() if p.name=='preparation.json' else p.read_bytes()):
                with self.assertRaisesRegex(ValueError,'research window'):a.prepared(c,out)

    def test_changed_manifest_rejected(self):
        c,_=a.dependencies()
        with patch.object(a,'_base_validate_candidate',return_value=({},b'wrong',{})):
            with self.assertRaisesRegex(ValueError,'Frozen compensated source'):a.validate_candidate(c,Path('unused'))

    def test_policy_and_parameter_rejection(self):
        c,_=a.dependencies()
        m=dict(arm='sdk',params=dict(pcols=40,prows=25),compiler_params=a.PARAMS,
            execution_policy='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1',fault_model=a.FAULT,
            fixture=dict(bytes=15917,sha256=a.INPUT_SHA),sources={})
        with patch.object(c,'regular',return_value=json.dumps(m).encode()):
            with self.assertRaisesRegex(ValueError,'policy'):a.validate_candidate(c,Path('unused'))
        m['execution_policy']=a.POLICY;m['compiler_params']=dict(a.PARAMS,max_local_nnz=1379)
        with patch.object(c,'regular',return_value=json.dumps(m).encode()):
            with self.assertRaisesRegex(ValueError,'parameters'):a.validate_candidate(c,Path('unused'))

    def test_changed_new_controller_rejected(self):
        class Bad:
            def hexdigest(self):return '0'*64
        with patch.object(a.hashlib,'sha256',return_value=Bad()):
            with self.assertRaisesRegex(ValueError,'extended-window controller'):a.dependencies()

if __name__=='__main__':unittest.main(verbosity=2)
