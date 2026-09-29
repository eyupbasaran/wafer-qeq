import ast
import json
import re
import unittest

import derive as d


class PruneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.oldfiles=d.read_base()
        cls.out=d.HERE/'candidate-v1'
        cls.raw=(cls.out/'manifest.json').read_bytes();cls.manifest=json.loads(cls.raw)
        cls.old=cls.oldfiles['kernel.csl'];cls.new=(cls.out/'source/kernel.csl').read_bytes()

    def test_frozen_manifest(self):
        self.assertEqual(d.ident(self.raw)['sha256'],'316811350f0bdc109ab1a5a5a204e633ff8810e80ffd20d00453cbd30990f566')

    def test_exact_one_block_deletion(self):
        self.assertEqual(self.new,self.old.replace(d.BLOCK.encode(),b'',1))
        self.assertEqual(len(self.old)-len(self.new),434)

    def test_closed_source_and_all_other_bytes(self):
        names={p.relative_to(self.out/'source').as_posix() for p in (self.out/'source').rglob('*') if p.is_file()}
        self.assertEqual(names,set(self.parent['sources']))
        self.assertEqual(len(names),1009)
        changed=[]
        for n in names:
            raw=(self.out/'source'/n).read_bytes()
            self.assertEqual(d.ident(raw),self.manifest['sources'][n])
            if raw!=self.oldfiles[n]:changed.append(n)
        self.assertEqual(changed,['kernel.csl'])

    def test_full_controller_byte_identical(self):
        for marker in (b'// QFP-BEGIN',b'fn pilot_start()',b'fn start_operator()',b'comptime {'):
            self.assertEqual(self.old[self.old.index(marker):],self.new[self.new.index(marker):])

    def test_numerical_manifest_and_compiler_params_unchanged(self):
        for key in self.parent:
            if key not in ('schema','sources'):
                self.assertEqual(self.parent[key],self.manifest[key],key)
        self.assertEqual(self.manifest['abi'],28)
        self.assertEqual(self.manifest['max_h'],400)
        self.assertEqual(self.manifest['max_updates'],200)
        self.assertEqual(self.manifest['checkpoint_period'],16)

    def test_export_statements_unchanged(self):
        pattern=rb'@export_symbol\([^;]+;'
        self.assertEqual(re.findall(pattern,self.old),re.findall(pattern,self.new))

    def test_complete_reachability_enumeration(self):
        proof=d.phase_proof(self.new.decode())
        self.assertEqual(proof['assigned_values'],[0,1,2,3,5,6,7,9,10])
        self.assertNotIn(8,proof['assigned_values'])

    def test_reject_reachable_q_ready(self):
        bad=self.old.decode().replace('wrapper_phase = READY;','wrapper_phase = Q_READY;',1)
        with self.assertRaisesRegex(ValueError,'Phase8 unreachable'):d.phase_proof(bad)

    def test_reject_address_alias(self):
        with self.assertRaises(ValueError):d.phase_proof(self.old.decode()+'\nvar p = &wrapper_phase;\n')

    def test_reject_external_export(self):
        with self.assertRaises(ValueError):d.phase_proof(self.old.decode()+'\ncomptime { @export_symbol(wrapper_phase, "phase"); }\n')

    def test_reject_arbitrary_mutation(self):
        with self.assertRaises(ValueError):d.phase_proof(self.old.decode()+'\nwrapper_phase += 1;\n')

    def test_no_dispatch_capability_or_input_payload(self):
        tree=ast.parse((d.HERE/'derive.py').read_text())
        imports={n.name.split('.')[0] for node in ast.walk(tree) if isinstance(node,ast.Import) for n in node.names}
        self.assertTrue(imports.isdisjoint({'socket','subprocess','paramiko','requests','boto3'}))
        self.assertEqual({p.name for p in self.out.iterdir()},{'source','manifest.json','kernel.diff'})
        self.assertFalse(any(p.suffix in ('.npz','.npy') for p in self.out.rglob('*')))


if __name__=='__main__':unittest.main(verbosity=2)
