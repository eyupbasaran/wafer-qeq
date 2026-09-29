"""Focused local-only source/custody regressions; no generation or remote calls."""
import ast,json,unittest
import derive as d

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.outputs=d.outputs()
    def test_actual_closed_failure_and_qualified_disconnect(self):
        p=d.predecessor()
        self.assertEqual(p['receipt_kind'],'diagnostic_failure_bundle')
        self.assertEqual(p['guard_exit_code'],120)
        self.assertEqual(p['disconnect_qualification']['sha256'],d.TOY_SHA)
        with self.assertRaises(ValueError):d.predecessor('0'*64)
    def test_exact_candidate_contract_and_unchanged_data(self):
        directory=d.CANDIDATE/'candidate-v1';raw=d.read(directory/'manifest.json')
        self.assertEqual(d.item(raw)['sha256'],d.CANDIDATE_SHA);m=json.loads(raw)
        scope=dict(need=d.need,INITIALIZER_SHA='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab')
        exec(d.source_contract(),scope)
        scope['verify_sources_contract'](m,json.loads(d.read(directory/'initializer-manifest.json')))
        self.assertEqual(m['sources']['kernel.csl'],d.KERNEL)
        for name,pin in m['sources'].items():self.assertEqual(d.item(d.read(directory/'source'/name)),pin)
        m['online_relative_residual']=1e-6
        with self.assertRaises(ValueError):scope['verify_sources_contract'](m,json.loads(d.read(directory/'initializer-manifest.json')))
    def test_unchanged_compile_and_elf_gates(self):
        text=self.outputs['remote.py'].decode()
        for marker in ('compile_seconds=1200','--max-parallelism=2',"'--fabric-dims=47,27'",'max_low_memory_end\']<=48128',"stored_compute_images']==1000",'data.inspect_build(ROOT/\'build\',initializer)'):
            self.assertIn(marker,text)
        self.assertIn('scientific_entrypoints=0',text)
        self.assertEqual(self.outputs['elf_initializers.py'],d.original('elf_initializers.py'))
    def test_only_remote_contract_inventory_and_names_change(self):
        before=d.original('remote.py').decode();after=self.outputs['remote.py'].decode()
        for name in ('identity','load','interrupt','verify_sources'):
            self.assertEqual(d.function(before,name),d.function(after,name))
        main=d.function(after,'main')
        self.assertEqual(main.count('support.command('),1)
        self.assertIn('detached_initial_transport(ROOT,manifest)',main)
    def test_detached_custody_before_receipt_and_fixed_new_deadline(self):
        text,contract=d.bootstrap_source()
        self.assertEqual(contract['deadline_epoch'],1790190000)
        self.assertIn('child.wait(timeout=1440)',text)
        self.assertLess(text.index('os.setsid()'),text.index('child=subprocess.Popen('))
        self.assertLess(text.index("guard+['finish'"),text.index('sys.stdout.flush();sys.stderr.flush()'))
        self.assertLess(text.index('sys.stdout.flush();sys.stderr.flush()'),text.index('files={};excluded={}'))
        self.assertNotIn("print('EVIDENCE '",text)
        self.assertIn("state['state']['jobs'][prior_job]['exit_code']==120",text)
        self.assertNotIn("old=P(prior_namespace)/'retrieval-manifest.json'",text)
    def test_ack_and_package_gates_preserved(self):
        before=d.common(d.original('control.py'));after=self.outputs['control.py'].decode()
        for name in ('package_paths','ack_query','acknowledge','payload'):
            self.assertEqual(d.function(before,name),d.function(after,name))
        self.assertIn('import lifecycle',after)
        for raw in self.outputs.values():ast.parse(raw)

if __name__=='__main__':unittest.main(verbosity=2)
