"""Offline source, guard truth-table and complete-copy checks; no SDK/network."""
import json
import re
import unittest
import derive as d

class RepeatSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest,cls.source=d.authenticated_sources();cls.new=d.transform(cls.source)
        cls.kernel=cls.new['kernel.csl'].decode();cls.native=cls.new['hypersparse_spmv/pe.csl'].decode()

    def test_change_whitelist_and_exact_roundtrip(self):
        self.assertEqual({n for n in self.source if self.source[n]!=self.new[n]},set(d.EDITS))
        for name,edits in d.EDITS.items():
            raw=self.new[name]
            for before,after in reversed(edits):
                self.assertEqual(raw.count(after.encode()),1);raw=raw.replace(after.encode(),before.encode(),1)
            self.assertEqual(raw,self.source[name])

    def test_every_other_source_and_initializer_unchanged(self):
        self.assertEqual(len(self.new),1009)
        self.assertEqual(sum(n.startswith('matrix/') for n in self.new),1000)
        for n in self.source:
            if n not in d.EDITS:self.assertEqual(self.source[n],self.new[n],n)

    def test_wrapper_actual_guard_truth_table(self):
        body=self.kernel.split('fn local_wrapper_errors() u32 {',1)[1]
        guard=body.split('if (',1)[1].split(') { bad += 1; }',1)[0]
        expression=guard.replace('run_config[0]','epoch').replace('run_config[1]','mode').replace('last_completed_epoch','last')
        expression=' '.join(expression.split());compiled=compile(expression,'wrapper-admission','eval')
        for epoch in (0,1,2,3,4,65535,4294967295):
            for mode in (0,1,2,4294967295):
                for last in (0,1,2,3,4,4294967295):
                    bad=eval(compiled,{'__builtins__':{}},dict(epoch=epoch,mode=mode,last=last))
                    self.assertEqual(not bad,mode==0 and 1<=epoch<=3 and epoch==last+1)

    def test_native_actual_guard_truth_table(self):
        body=self.native.split('fn start_h(',1)[1]
        guard=body.split('if (',1)[1].split('or\n        (native_status',1)[0]
        compiled=compile(guard.strip(),'native-admission','eval')
        for epoch in (0,1,2,3,4,65535,4294967295):
            for mode in (0,1,2,4294967295):
                self.assertEqual(not eval(compiled,{'__builtins__':{}},dict(epoch=epoch,mode=mode)),
                    mode==0 and 1<=epoch<=3)
        for check in ('(native_status.*)[0] != epoch','(native_status.*)[1] != 1',
                      '(native_status.*)[2] != 0','hq_phase != HQ_RESET'):
            self.assertIn(check,body)

    def test_mode_zero_and_no_carry_or_new_arrays(self):
        self.assertIn('const h_mode: u32 = 0;',self.native);self.assertNotIn('h_mode = mode;',self.native)
        old=self.source['hypersparse_spmv/pe.csl'].decode()
        self.assertEqual(re.findall(r'^var .+$',old,re.M),re.findall(r'^var .+$',self.native,re.M))
        carry=self.native.split('fn begin_carry() void {',1)[1].split('fn compute_block()',1)[0]
        self.assertIn('hq_error();',carry)
        self.assertNotIn('@mov',carry);self.assertNotIn('@load_to_dsr',carry)

    def test_reset_finalization_arithmetic_and_callbacks_byte_identical(self):
        old=self.source['hypersparse_spmv/pe.csl'].decode()
        for start,end in (('fn compensated_abs(', '// COMPENSATED-ORDINARY-END'),
                          ('fn compute_north_fn(', '// if something to do after reduction is finished'),
                          ('fn post_processing()', '\nfn rx_north_done()'),
                          ('fn zero_out_flags_and_data()', '\ntask init_task()'),
                          ('fn reset_hq(', '\nfn gather_chunk(')):
            def block(text):return text[text.index(start):text.index(end,text.index(start))]
            self.assertEqual(block(old),block(self.native),start)
        oldkernel=self.source['kernel.csl'].decode()
        for start,end in (('fn native_complete()', '\nfn native_q_ready()'),
                          ('fn prepare_body()', '\nfn '),('fn barrier_done()', '\nconst reduce_mod'),
                          ('fn start()','\ncomptime')):
            def block(text):
                a=text.index(start);return text[a:text.index(end,a+len(start))]
            self.assertEqual(block(oldkernel),block(self.kernel),start)

    def test_generated_complete_inventory_and_hashes(self):
        target=d.HERE/'candidate-v1';m=json.loads((target/'manifest.json').read_bytes())
        self.assertEqual(m['parent_manifest_sha256'],d.BASE_SHA)
        actual={p.relative_to(target/'source').as_posix() for p in (target/'source').rglob('*') if p.is_file()}
        self.assertEqual(actual,set(self.new))
        for name,raw in self.new.items():
            self.assertEqual((target/'source'/name).read_bytes(),raw,name)
            self.assertEqual(m['sources'][name],d.identity(raw),name)
        self.assertEqual(m['extra_declared_data_bytes'],0)
        self.assertFalse(m['compiler_invoked']);self.assertFalse(m['native_execution'])
        self.assertEqual(m['sequence'],[dict(epoch=e,mode=0,input=q) for e,q in enumerate(('q55','q48','q55'),1)])

    def test_refuses_clobber_and_mutated_anchor(self):
        with self.assertRaises(ValueError):d.derive(d.HERE/'candidate-v1')
        altered=dict(self.source);altered['kernel.csl']=altered['kernel.csl'].replace(b'last_completed_epoch != 0',b'last_completed_epoch != 1')
        with self.assertRaises(ValueError):d.transform(altered)

if __name__=='__main__':unittest.main(verbosity=2)
