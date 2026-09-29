"""In-memory source adaptation checks; no generated files or native activity."""
import ast
from pathlib import Path
import unittest
from unittest.mock import patch

import derive as d


class DerivationTests(unittest.TestCase):
    def setUp(self):
        for target in ('subprocess.Popen','subprocess.run','subprocess.check_output','socket.socket'):
            p=patch(target,side_effect=AssertionError('NO NATIVE OR NETWORK'));p.start();self.addCleanup(p.stop)
        self.raw={n:(d.PARENT/n).read_bytes() for n in d.PINS}
        for n,v in self.raw.items():self.assertEqual(d.ident(v)['sha256'],d.PINS[n])

    def test_contract_adapts_only_required_interface(self):
        source=d.adapt_contract(self.raw['contract.py'].decode(),{0:'0'*64,1:'1'*64})
        ns={};exec(compile(source,'IN-MEMORY-ABI30-CONTRACT','exec'),ns)
        self.assertEqual(len(ns['DYNAMIC'])+len(ns['MATRIX']),42)
        self.assertEqual(len(ns['plan']()),85)
        self.assertEqual(sum(35*r['extent'] for r in ns['plan']()),66080)
        self.assertEqual(ns['source_sha'](0),'0'*64);self.assertEqual(ns['source_sha'](1),'1'*64)
        for value in (True,False,None,'0',2,-1):
            with self.assertRaises(ValueError):ns['source_sha'](value)
        self.assertEqual(ns['params'](1),dict(d.BASE_PARAMS,accumulation_policy=1))
        for name in ('static_arrays','plan','decode','check_static','check_cold','check_capture'):
            before=next(x for x in ast.parse(self.raw['contract.py'].decode()).body if isinstance(x,ast.FunctionDef) and x.name==name)
            after=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef) and x.name==name)
            self.assertEqual(ast.dump(before),ast.dump(after),name)

    def test_driver_single_native_entry_and_no_policy_upload(self):
        source=d.adapt_driver(self.raw['driver.py'].decode());tree=ast.parse(source)
        calls=[n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
        self.assertEqual(calls.count('launch'),1);self.assertEqual(calls.count('memcpy_h2d'),1)
        self.assertIn("name = 'pilot_input_bits'",source)
        self.assertIn("parser.add_argument('--accumulation-policy', type=int, choices=(0, 1), required=True)",source)
        self.assertIn("accumulation_policy=policy",source)
        self.assertIn('c.check_admission(c.closed_json(raw), policy)',source)
        self.assertNotIn('runtime_policy_input',source)

    def test_every_adaptation_anchor_is_unique(self):
        with self.assertRaises(ValueError):d.adapt_driver(self.raw['driver.py'].decode().replace("arm='sdk',","arm='other',"))
        with self.assertRaises(ValueError):d.adapt_contract(self.raw['contract.py'].decode().replace('def check_admission(a):','def changed(a):'),{0:'0'*64,1:'1'*64})


if __name__=='__main__':unittest.main(verbosity=2)
