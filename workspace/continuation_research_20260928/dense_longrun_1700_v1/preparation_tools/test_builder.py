"""Pure synthetic plans only; never call builder with actual admission bytes."""
import ast
import copy
import json
from pathlib import Path
import socket
import subprocess
import unittest
from unittest.mock import patch
import builder as b


def fake():
    one = dict(bytes=1, sha256='a'*64)
    return dict(schema='geometric-resident-qeq-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION',
        arm='dense', ABI=27, source_manifest_sha256=b.SOURCE_PIN[1], assembler=b.pin(b.ASSEMBLER_PIN),
        producer_identities={n:b.pin(row[1:]) for n,row in b.PRODUCERS.items()},
        runtime_admitted=False, numerical_acceptance=False, future_runtime_authorization_required=True,
        source_inventory={'fake-%04d.csl'%i:dict(one) for i in range(1004)},
        build_inventory={'fake-%04d.elf'%i:dict(one) for i in range(1018)},
        evidence_files={n:dict(one) for n in b.EVIDENCE_NAMES})


def synthetic_plan(value):
    raw=json.dumps(value).encode(); ident=b.identity(raw)
    # This test-scoped fake admission pin cannot pass the actual frozen contract.
    with patch.object(b, 'ADMISSION_PIN', (ident['bytes'],ident['sha256'])):
        return b.build_plan(raw)


class BuilderTests(unittest.TestCase):
    def test_real_pin_rejects_synthetic(self):
        with self.assertRaisesRegex(ValueError, 'Exact independently'):
            b.build_plan(json.dumps(fake()).encode())
        for raw in (None, 'string', bytearray(b'test')):
            with self.assertRaises(ValueError): b.build_plan(raw)

    def test_scoped_synthetic_mapping_and_trust(self):
        plan=synthetic_plan(fake())
        self.assertEqual(len(plan['scientific_pairs']),2047)
        self.assertEqual(len(plan['producer_pairs']),17)
        self.assertEqual(len(plan['expected_scientific']),2047)
        mapping=dict(plan['scientific_pairs']); producers=dict(plan['producer_pairs'])
        self.assertEqual(mapping['source/fake-0000.csl'],b.R+'/source/fake-0000.csl')
        self.assertEqual(mapping['build/fake-0000.elf'],b.R+'/build/fake-0000.elf')
        self.assertEqual(producers['control'],b.V2+'/control.py')
        trust=json.loads(plan['trust_raw'])
        self.assertEqual(set(trust),{'schema','ABI','arm','admission','assembler','source_manifest','portable_freeze','producer_identities'})
        self.assertNotEqual(trust['admission'],b.pin(b.ADMISSION_PIN))
        self.assertEqual(trust['source_manifest'],b.pin(b.SOURCE_PIN))
        self.assertEqual(trust['portable_freeze'],b.pin(b.FREEZE_PIN))
        self.assertEqual(trust['producer_identities'],fake()['producer_identities'])
        self.assertEqual(b.identity(plan['trust_raw'])['sha256'],plan['trust_sha256'])
        self.assertEqual(plan['trust_raw'],synthetic_plan(fake())['trust_raw'])

    def test_bad_type_scope_count_path_and_producer(self):
        bad=[]
        for key,value in [('ABI',True),('runtime_admitted',True),('numerical_acceptance',True),('arm','sparse')]:
            a=fake();a[key]=value;bad.append(a)
        a=fake();a['source_inventory'].pop('fake-0000.csl');bad.append(a)
        a=fake();a['source_inventory']['../escape']=a['source_inventory'].pop('fake-0000.csl');bad.append(a)
        a=fake();a['build_inventory']['fake-0000.elf']['bytes']=True;bad.append(a)
        a=fake();a['producer_identities']['control']['bytes']+=1;bad.append(a)
        a=fake();a['producer_identities']['control']['sha256']='0'*64;bad.append(a)
        for a in bad:
            with self.assertRaises(ValueError):synthetic_plan(a)
        for name in ('.','..','a//b','a/../b','/x','a\\b','NUL','COM1.py'):
            with self.assertRaises(ValueError):b.safe(name)

    def test_all_producer_shas_against_frozen_contract_source(self):
        root=Path(__file__).resolve().parents[3]
        source=(root/b.CONTRACT_PATH).read_bytes()
        self.assertEqual(b.identity(source),b.pin(b.CONTRACT_PIN))
        tree=ast.parse(source)
        node=next(n for n in tree.body if isinstance(n,ast.Assign)
                  and any(isinstance(t,ast.Name) and t.id=='PRODUCER_SHA' for t in n.targets))
        expected=ast.literal_eval(node.value)
        self.assertEqual({n:row[2] for n,row in b.PRODUCERS.items()},expected)
        for row in b.PRODUCERS.values():b.pin(row[1:])

    def test_pure_source_no_filesystem_or_runtime_calls(self):
        tree=ast.parse(Path(b.__file__).read_bytes())
        imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}
        imports|={item.name for n in ast.walk(tree) if isinstance(n,ast.Import) for item in n.names}
        self.assertEqual(imports,{'hashlib','json','pathlib','re'})
        calls={n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)}
        self.assertFalse(calls & {'read_bytes','read_text','write_bytes','write_text','open','mkdir','Popen','run','system'})


if __name__=='__main__':
    with patch.object(socket,'socket',side_effect=AssertionError('No network')), \
         patch.object(subprocess,'Popen',side_effect=AssertionError('No subprocess')):
        unittest.main(verbosity=2)
