"""Local-only lineage and single-compile scope regressions."""
import ast
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import launch_once as launch
import remote_once as remote

class FakePath:
    def __init__(self,files,name=''):self.files,self.name=files,name
    def __truediv__(self,other):return FakePath(self.files,(self.name+'/'+str(other)).strip('/'))
    def read_bytes(self):return self.files[self.name]
    def read_text(self):return self.read_bytes().decode()

def source_fixture():
    old=(launch.PRIOR/'retrieved/pilot/source/kernel.csl').read_bytes()
    current=old.replace(remote.BEFORE,remote.AFTER,1)
    originals={'kernel.csl':old,**{f'matrix-{i}.csl':b'unchanged' for i in range(1009)}}
    parent={n:remote.item(v) for n,v in originals.items()}
    values=dict(originals,**{'kernel.csl':current})
    source={n:remote.item(v) for n,v in values.items()}
    assertions={n:True for n in ('only_kernel_changed','reverse_keyword_restores_parent','kernel_restored_byte_identical',
        'layout_and_stubs_unchanged','all_1000_matrix_modules_unchanged','selected_owners_unchanged','abi_unchanged','protocol_hooks_unchanged')}
    generated=dict(schema='resident-pcg-outline-reduce-source-v1',status='PASS_SOURCE_ONLY_ONE_KEYWORD_ABLATION_NOT_COMPILED',
        assertions=assertions,source_files=source,output_kernel=source['kernel.csl'],
        lineage=dict(paired_receipt=dict(sha256=remote.PRIOR_RECEIPT)),compiler_invocations=0,runtime_sessions=0,network_connections=0)
    files={'pilot/source/'+n:v for n,v in values.items()}
    files['parent-source-inventory.json']=json.dumps(parent).encode()
    files['generation-manifest.json']=json.dumps(generated).encode()
    return dict(files={'pilot/source/'+n:pin for n,pin in source.items()}),files,generated

class SourceTests(unittest.TestCase):
    def setUp(self):self.m,self.files,self.g=source_fixture()
    def check(self):return remote.validate_source(self.m,FakePath(self.files))
    def manifest(self):self.files['generation-manifest.json']=json.dumps(self.g).encode()
    def test_exact_one_keyword_passes(self):self.check()
    def test_changed_matrix_rejected(self):
        self.files['pilot/source/matrix-1.csl']=b'changed'
        with self.assertRaises(ValueError):self.check()
    def test_second_kernel_change_rejected(self):
        name='pilot/source/kernel.csl';self.files[name]+=b'\n// extra change\n'
        pin=remote.item(self.files[name]);self.m['files'][name]=pin;self.g['source_files']['kernel.csl']=pin;self.g['output_kernel']=pin;self.manifest()
        with self.assertRaises(ValueError):self.check()
    def test_missing_noinline_rejected(self):
        name='pilot/source/kernel.csl';self.files[name]=self.files[name].replace(remote.AFTER,remote.BEFORE)
        with self.assertRaises(ValueError):self.check()
    def test_missing_source_rejected(self):
        del self.m['files']['pilot/source/matrix-1.csl']
        with self.assertRaises(ValueError):self.check()
    def test_false_preservation_assertion_rejected(self):
        self.g['assertions']['abi_unchanged']=False;self.manifest()
        with self.assertRaises(ValueError):self.check()
    def test_wrong_parent_receipt_rejected(self):
        self.g['lineage']['paired_receipt']['sha256']='0'*64;self.manifest()
        with self.assertRaises(ValueError):self.check()
    def test_claimed_remote_generation_rejected(self):
        self.g['network_connections']=1;self.manifest()
        with self.assertRaises(ValueError):self.check()

class ScopeTests(unittest.TestCase):
    def test_bootstrap_one_compile_and_handoff(self):
        code=launch.bootstrap()
        self.assertIn("labels in ([],['pilot'])",code)
        self.assertIn("operation['runtime_sessions_requested']==0",code)
        self.assertIn('child.wait(timeout=480)',code)
        self.assertIn('len(files)<=4096',code)
        self.assertLess(code.index("guard+['begin',job]"),code.index("guard+['received',prior_job"))
    def test_remote_has_one_compiler_and_no_runtime_call(self):
        source=(HERE/'remote_once.py').read_text();tree=ast.parse(source)
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and isinstance(n.func.value,ast.Name) and n.func.value.id=='support' and n.func.attr=='command']
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[2].value,240)
        self.assertNotIn('SdkRuntime',source);self.assertNotIn('subprocess.',source)
    def test_prior_full_receipt_readonly(self):
        with patch.object(launch.subprocess,'run',side_effect=AssertionError('Network forbidden in review')):
            old,_=launch.prior()
        self.assertEqual(old['receipt'],remote.PRIOR_RECEIPT)
    def test_exact_budgets(self):
        self.assertEqual(remote.BOUNDS,dict(compile_seconds=240,runner_seconds=420,outer_seconds=480,transport_seconds=660))

if __name__=='__main__':unittest.main()
