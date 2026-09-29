"""Read-only source/ELF regressions and in-memory negative tests."""
import copy
import importlib.util
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('tested_bridge_elf_audit',HERE/'audit.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init=a.module('test_bridge_initializer',a.INIT,a.INIT_SHA)
        cls.mem=a.module('test_bridge_memory',a.MEM,a.MEM_SHA)
        cls.parent=json.loads(a.pinned(a.PARENT/'initializer-manifest.json',a.PARENT_SHA))
        cls.path=a.OLD/'permutation-compile-v1/retrieved/build/bin/out_0_0.elf'
        cls.data=a.raw(cls.path)

    def test_01_all_matrix_inputs_bound(self):
        parent, proof=a.parent_and_matrix(self.init)
        self.assertEqual(parent,self.parent)
        self.assertEqual(proof['array_payloads_checked'],9000)

    def test_02_payload_owner_and_mutated_coefficient(self):
        by_payload=self.init.verify_manifest(self.parent)
        parsed=self.init.initialized_objects(self.data)
        self.assertIn(parsed['payload_sha256'],by_payload)
        self.assertEqual(len(parsed['objects']),9)
        changed=bytearray(self.data)
        position=parsed['objects']['mat_vals_buf']['file_offset']
        changed[position]^=1
        mutant=self.init.initialized_objects(bytes(changed))
        self.assertNotIn(mutant['payload_sha256'],by_payload)
        self.assertNotEqual(mutant['objects']['mat_vals_buf']['sha256'],parsed['objects']['mat_vals_buf']['sha256'])

    def test_03_symbol_extent_mutation_rejected(self):
        d=bytearray(self.data);h=struct.unpack_from('<HHIQQQIHHHHHH',d,16)
        sections=[struct.unpack_from('<IIQQQQIIQQ',d,h[5]+h[10]*i) for i in range(h[11])]
        mutated=0
        for table in sections:
            if table[1]!=2:continue
            strings=sections[table[6]];names=d[strings[4]:strings[4]+strings[5]]
            for offset in range(table[4],table[4]+table[5],24):
                ni,info,other,section,address,size=struct.unpack_from('<IBBHQQ',d,offset)
                name=bytes(names[ni:]).split(b'\0',1)[0].decode()
                if self.init.canonical_matrix_symbol(name)=='mat_vals_buf':
                    struct.pack_into('<Q',d,offset+16,size-4);mutated+=1
        self.assertEqual(mutated,1)
        with self.assertRaisesRegex(ValueError,'object size'):
            self.init.initialized_objects(bytes(d))

    def test_04_missing_duplicate_manifest_owner_rejected(self):
        for modifier in ('missing','duplicate','wrong_capacity'):
            m=copy.deepcopy(self.parent)
            if modifier=='missing':m['tiles'].pop()
            elif modifier=='duplicate':m['tiles'][1]=copy.deepcopy(m['tiles'][0])
            else:m['capacities']['max_local_nnz']=1381
            with self.assertRaises(ValueError):self.init.verify_manifest(m)

    def test_05_all_owner_transpose_source(self):
        result=a.source_plan(a.CANDIDATE/'source',self.parent)
        self.assertEqual(result['owners'],1000)
        self.assertFalse(result['direct_compiled_transpose_initializer_proof'])
        self.assertEqual(result['local_copies'],4)
        self.assertEqual(len(result['plan']),1000)

    def test_06_transpose_formula_and_phase_mutations(self):
        path=a.CANDIDATE/'source/ownership_layout.csl';original=a.raw(path).decode();real_raw=a.raw
        for text in (original.replace('const target: u16 = WIDTH * (owner % HEIGHT) + owner / HEIGHT;',
                                      'const target: u16 = owner;'),
                     original.replace('return 3;', 'return 0;',1)):
            parent=copy.deepcopy(self.parent);parent['sources']['ownership_layout.csl']=a.ident(text.encode())
            def reading(p):return text.encode() if Path(p)==path else real_raw(p)
            with patch.object(a,'raw',side_effect=reading):
                with self.assertRaises(ValueError):a.source_plan(a.CANDIDATE/'source',parent)

    def test_07_exact_parameter_echo(self):
        self.mem.check_params({k:str(v) for k,v in a.PARAMS.items()},a.PARAMS)
        for actual in (dict(a.PARAMS,max_local_nnz=1381),dict(a.PARAMS,extra=1),dict(a.PARAMS,pcols=True)):
            with self.assertRaises(ValueError):self.mem.check_params(actual,a.PARAMS)

    def test_08_current_candidate_joins_only_its_sources(self):
        candidate=a.candidate_join(a.CANDIDATE/'source',self.parent)
        self.assertEqual(len(candidate['sources']),1009)
        with self.assertRaisesRegex(ValueError,'retrieved candidate sources'):
            a.candidate_join(a.PARENT/'source',self.parent)


if __name__=='__main__':unittest.main(verbosity=2)
