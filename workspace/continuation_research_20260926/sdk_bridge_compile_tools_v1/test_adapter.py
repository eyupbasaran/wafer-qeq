"""Offline tests; no preparation, SSH, compiler, runtime or external writes."""
import ast
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('tested_sdk_compile_adapter',HERE/'adapter.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

class AdapterTests(unittest.TestCase):
    def test_authenticated_dependencies(self):
        c,ack=a.dependencies()
        self.assertEqual(c.DEADLINE,1790449200)
        self.assertEqual(c.BOOT,'f8e6ec29-0289-483e-b26e-de0fb325fd54')
        self.assertIn("guard+['cancel']",ack.REMOTE)
        self.assertIn("before['requested'] is False",ack.REMOTE)

    def test_exactly_three_remote_changes(self):
        c,_=a.dependencies();changed=a.remote_source(c).decode()
        restored=changed.replace("m['params']=="+repr(a.PARAMS),"m['params']==dict(pcols=40,prows=25)",1)
        restored=restored.replace("candidate['params']==dict(pcols=40,prows=25) and candidate['compiler_params']==m['params'] and candidate['arm']==m['arm']=='sdk'",
                                  "candidate['params']==m['params'] and candidate['arm']==m['arm']",1)
        restored=restored.replace("'--params='+','.join(str(k)+':'+str(v) for k,v in m['params'].items())",
                                  "'--params=pcols:40,prows:25'",1)
        self.assertEqual(restored,c.regular(a.BASE/'remote_compile.py').decode())
        ast.parse(changed)

    def test_full_sdk_parameter_signature(self):
        self.assertEqual(a.PARAMS,dict(nrows=3000,ncols=3000,pcols=40,prows=25,
            max_local_nnz=1380,max_local_nnz_cols=75,max_local_nnz_rows=120,
            local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=120))
        c,_=a.dependencies();text=a.remote_source(c).decode()
        self.assertIn("elf.inspect_build(ROOT/'build',m['params']",text)
        self.assertIn("'--max-parallelism=2'",text)
        self.assertIn("support.command('compile',args,1200",text)

    def test_anchor_mutation_rejected(self):
        with self.assertRaises(ValueError):a.replace_once('abc','absent','x')
        with self.assertRaises(ValueError):a.replace_once('abcabc','abc','x')

    def test_policy_and_parameter_mutations_rejected(self):
        c,_=a.dependencies()
        template=dict(arm='sdk',params=dict(pcols=40,prows=25),compiler_params=a.PARAMS,
            execution_policy='WRONG',fault_model=a.FAULT,fixture=dict(bytes=15917,sha256=a.INPUT_SHA),sources={})
        with patch.object(c,'regular',return_value=json.dumps(template).encode()):
            with self.assertRaisesRegex(ValueError,'policy'):
                a.validate_candidate(c,Path('never-created'))
        template['execution_policy']=a.POLICY;template['compiler_params']=dict(a.PARAMS,max_local_nnz=1381)
        with patch.object(c,'regular',return_value=json.dumps(template).encode()):
            with self.assertRaisesRegex(ValueError,'parameters'):
                a.validate_candidate(c,Path('never-created'))

    def test_scope_custody_and_time_reservations_retained(self):
        c,_=a.dependencies();text=a.remote_source(c).decode()
        for fragment in ("compile_invocations=0,runtime_sessions_requested=0", "signal.alarm(1380)",
                         "not support.trace_inventory(ROOT)['files']", "max(ends)<=48128"):
            self.assertIn(fragment,text)
        own=(HERE/'adapter.py').read_text()
        self.assertIn('time.time()+1680+5820<c.DEADLINE',own)
        self.assertIn('qeq-sdkbridge3000-20260926-compile-',own)
        boot=(a.BASE/'bootstrap.py').read_text()
        self.assertIn("all(v['phase']=='received' for v in state['jobs'].values())",boot)
        self.assertIn("not state['requested'] and state['deadline_uptime'] is None",boot)

if __name__=='__main__':unittest.main(verbosity=2)
