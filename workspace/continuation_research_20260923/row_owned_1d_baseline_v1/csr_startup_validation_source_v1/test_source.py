"""Source identities and tiny control-flow reasoning only; no solver/SDK execution."""
import re
import unittest
import derive as d


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,cls.raw,cls.kernel,cls.layout,cls.diff=d.derive()
        cls.old=cls.raw.decode();cls.new=cls.kernel.decode()

    def test_exact_parent_and_strict_policy(self):
        self.assertEqual(d.identity(self.raw)['sha256'],d.KERNEL_SHA)
        self.assertIn('const PILOT_ONLINE_TOL: f32 = 5.0e-7;',self.new)
        self.assertNotIn('const PILOT_ONLINE_TOL: f32 = 1.0e-6;',self.new)
        self.assertEqual(d.identity(self.layout),self.parent['sources']['layout.csl'])
        self.assertEqual(len(self.parent['sources']),1004)

    def test_only_two_transformations_reverse_exactly(self):
        old,dynamic,csr,startup=d.split_validation(self.old)
        restored=d.replace(d.replace(self.new,d.STARTUP_NEW,d.STARTUP_OLD),dynamic+'\n\n'+startup,old)
        self.assertEqual(restored.encode(),self.raw)
        with self.assertRaises(ValueError):d.transform(self.raw+b'\n')

    def test_CSR_loop_preserved_exactly_except_error_sink(self):
        old,dynamic,csr,startup=d.split_validation(self.old)
        body=d.function(self.new,'validate_csr_once')
        self.assertEqual(body,'fn validate_csr_once() void {\n'+csr.replace('error();','pilot_error();')+'\n}')
        self.assertEqual(body.count('pilot_error();'),4)
        self.assertNotIn('run_config',body);self.assertNotIn('input_bits',body)
        self.assertNotIn('csr_',d.function(self.new,'validate_input_matrix'))

    def test_per_H_dynamic_checks_byte_identical(self):
        _,dynamic,_,_=d.split_validation(self.old)
        self.assertEqual(d.function(self.new,'validate_input_matrix'),dynamic)
        for text in ('run_config[0] == 0','run_config[0] > 400','run_config[1] != 0',
                     'run_config[0] != operator_lifecycle[0]','!regular(@bitcast(f32, input_bits[r]))'):
            self.assertIn(text,dynamic)
        self.assertEqual(d.function(self.old,'start_operator'),d.function(self.new,'start_operator'))

    def test_all_other_functions_and_storage_unchanged(self):
        names=re.findall(r'\bfn\s+(\w+)\(',self.old)
        for name in names:
            if name not in ('validate_input_matrix','pilot_start'):
                self.assertEqual(d.function(self.old,name),d.function(self.new,name),name)
        self.assertEqual(set(re.findall(r'\bfn\s+(\w+)\(',self.new))-set(names),{'validate_csr_once'})
        self.assertEqual([x for x in self.old.splitlines() if x.startswith(('var ','const ','param '))],
                         [x for x in self.new.splitlines() if x.startswith(('var ','const ','param '))])

    def test_startup_error_census_and_timing_order(self):
        start=d.function(self.new,'pilot_start')
        self.assertEqual(start.count('validate_csr_once();'),1)
        self.assertLess(start.index('pilot_status[j] = 0'),start.index('validate_csr_once();'))
        self.assertLess(start.index('pilot_clock_at(0);'),start.index('validate_csr_once();'))
        self.assertLess(start.index('validate_csr_once();'),start.index('pilot_reduce(100, 0.0);'))
        self.assertEqual(d.function(self.new,'pilot_error'),d.function(self.old,'pilot_error'))
        reduce=d.function(self.new,'pilot_reduce')
        self.assertIn('collective[2] = if (pilot_status[7] == 0)',reduce)
        callback=d.function(self.new,'pilot_barrier_done')
        self.assertLess(callback.index('if (bad) { pilot_error(); pilot_finish(3); return true; }'),callback.index('if (s == 100)'))
        # Abstract the existing positive error census, not a CSL/simulator emulation.
        for failures in (0,1,4,1000,65535):
            local_errors=min(failures,65535)
            census=0.0 if local_errors==0 else 1.0
            terminal_reason=3 if census!=0.0 else None
            self.assertEqual(terminal_reason,3 if failures else None)
        self.assertNotIn('status[2]',d.function(self.new,'validate_csr_once'))

    def test_work_counts_and_no_cycle_prediction(self):
        for h in (0,1,2,57,400):
            w=d.work_counts(h)
            self.assertEqual(w['active_entry_iterations_removed'],(h-1)*1259670)
            self.assertEqual(w['row_boundary_iterations_removed'],(h-1)*3000)
            self.assertEqual(w['old_active_entry_iterations']-w['new_active_entry_iterations'],w['active_entry_iterations_removed'])
        self.assertEqual(d.work_counts(1)['active_entry_iterations_removed'],0)
        self.assertLess(d.work_counts(0)['active_entry_iterations_removed'],0)
        for value in (-1,401,True,1.0):
            with self.assertRaises(ValueError):d.work_counts(value)

    def test_preview_cannot_overwrite_or_be_candidate(self):
        for path in (d.HERE/'candidate-v1',d.PARENT,d.HERE/'test_source.py'):
            with self.assertRaises(ValueError):d.preview(path)


if __name__=='__main__':unittest.main(verbosity=2)
