"""Offline source/ABI tests. No SDK, compiler, simulator or scientific replay."""
import hashlib
import importlib.util
from pathlib import Path
import re
import unittest

HERE = Path(__file__).resolve().parent
SRC = HERE/'source'
DEPENDENCIES = {
    'pe.csl':'9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
    'layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3',
}


def code(text):
    return re.sub(r'//[^\n]*','',text)


def functions(text):
    text = code(text); out = {}
    for match in re.finditer(r'\bfn\s+(\w+)\s*\(',text):
        start = text.index('{',match.end()); end=start+1; depth=1
        while depth:
            depth += (text[end]=='{')-(text[end]=='}'); end+=1
        out[match.group(1)] = text[start+1:end-1]
    return out


def returning_guard(body):
    first=body.index('if ('); start=body.index('{',first); end=body.index('}',start)
    if not re.fullmatch(r'\s*(?:body_error|wrapper_error)\(\);\s*return;\s*',body[start+1:end]):
        raise AssertionError('Guard must return before resource reuse')


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kernel=(SRC/'kernel.csl').read_text(encoding='utf8')
        cls.layout=(SRC/'layout.csl').read_text(encoding='utf8')
        cls.fn=functions(cls.kernel)
        spec=importlib.util.spec_from_file_location('scalar_driver_source_test',HERE/'simulator_driver.py')
        cls.driver=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.driver)

    def test_pinned_common_dependencies(self):
        for name,expected in DEPENDENCIES.items():
            self.assertEqual(hashlib.sha256((SRC/'third_party/cerebras_allreduce'/name).read_bytes()).hexdigest(),expected)

    def test_exact_driver_layout_kernel_exports(self):
        le=set(re.findall(r'@export_name\("([^"]+)"',self.layout))
        ke=set(re.findall(r'@export_symbol\([^;]*,\s*"([^"]+)"\)',self.kernel))|{'start'}
        self.assertEqual(le,ke)
        self.assertEqual(le,set(self.driver.SPEC)|{'start'})
        for name,(extent,dtype) in self.driver.SPEC.items():
            typ={'u4':'u32','f4':'f32'}[dtype]
            self.assertIn(f'var {name} = @zeros([{extent}]{typ});',self.kernel)
        self.assertEqual(self.driver.PARAMS,dict(nrows=3000,pcols=8,prows=8,local_size=47))
        self.assertEqual(self.driver.SEQUENCE,('A','B','A'))

    def test_uniform_linear_geometry_and_only_last_padding(self):
        indices=[]; lengths=[]
        for y in range(8):
            for x in range(8):
                valid=39 if 8*y+x==63 else 47
                lengths.append(valid)
                indices.extend(47*(8*y+x)+j for j in range(valid))
        self.assertEqual(indices,list(range(3000)))
        self.assertEqual(lengths,[47]*63+[39])
        self.assertIn('const OWNER: u16 = 8 * py + px;',self.kernel)
        self.assertIn('if (OWNER == 63) @as(u16, 39) else @as(u16, 47)',self.kernel)
        self.assertIn('@comptime_assert(nrows == 3000 and local_size == 47',self.kernel)

    def test_input_readonly_zero_pads_and_excluded_math(self):
        self.assertNotRegex(code(self.kernel),r'input_bits\s*\[[^\]]+\]\s*=(?!=)')
        self.assertIn('if (bits != 0) { bad += 1; }',self.fn['local_errors'])
        self.assertIn('if (!regular(bits)) { bad += 1; }',self.fn['local_errors'])
        for name in ('first_phase','second_phase','third_phase'):
            self.assertIn('for (@range(u16, VALID)) |j|',self.fn[name])
            self.assertNotIn('@range(u16, 47)',self.fn[name])

    def test_phase_packet_order_and_positive_zero_folds(self):
        self.assertIn('work[j] = 0.0;',self.fn['prepare_body'])
        for name in ('second_phase','third_phase'):
            self.assertIn('work[k] = 0.0;',self.fn[name])
        self.assertIn('work[0] = add32(work[0], g);',self.fn['first_phase'])
        self.assertIn('work[1] = add32(work[1], chi);',self.fn['first_phase'])
        self.assertIn('work[2] = add32(work[2], q);',self.fn['first_phase'])
        self.assertIn('work[1] = add32(work[1], c);',self.fn['second_phase'])
        self.assertIn('abs32(@bitcast(f32, input_bits[j]))',self.fn['second_phase'])
        self.assertIn('work[0] = add32(work[0], gs);',self.fn['third_phase'])
        self.assertIn('work[1] = add32(work[1], cs);',self.fn['third_phase'])
        self.assertNotRegex(self.fn['third_phase'],r'work\[2\]\s*=')
        for phase,name in enumerate(('first_phase','second_phase','third_phase'),1):
            self.assertIn(f'body_phase = {phase};',self.fn[name])
            self.assertEqual(self.fn[name].count('begin_sum();'),1)
        self.assertEqual(self.fn['begin_sum'].count('reduce_mod.allreduce(3, &work,'),1)

    def test_all_intermediate_blocks_and_mean_scalar_slots(self):
        combined=''.join(self.fn[name] for name in ('first_phase','second_phase','third_phase'))
        blocks=sorted(int(x) for x in re.findall(r'put_vector\((\d), j,',combined))
        self.assertEqual(blocks,list(range(9)))
        self.assertEqual(re.findall(r'put_scalar\((\d),',combined),['0','1','2','3'])
        self.assertIn('put_vector(5, j, neg32(g));',combined)
        self.assertIn('put_vector(6, j, neg32(c));',combined)
        self.assertIn('const gs: f32 = mul32(g, g);',combined)
        self.assertIn('const cs: f32 = mul32(c, c);',combined)

    def test_final_zero_branches_original_gate_and_saved_q_sums(self):
        final=self.fn['final_scalars']
        self.assertIn('var eta: f32 = num;',final)
        self.assertIn('if (den != 0.0) { eta = div32(num, den); }',final)
        self.assertIn('global_sum_bits[2]',final); self.assertIn('global_sum_bits[5]',final)
        self.assertIn('var xi: f32 = 0.0;',final)
        self.assertIn('if ((input_bits[j] & 0x7fffffff) != 0) { body_error(); }',final)
        self.assertIn('xi = div32(abs32(sq), l1);',final)
        self.assertIn('eta <= 5.0e-7',final)
        self.assertIn('xi <= 0.000000059604644775390625',final)
        self.assertIn('gate_status[0] & gate_status[1] & gate_status[2]',final)

    def test_scalar_helpers_explicit_rounding_no_alternative_norm(self):
        self.assertIn('@fadds(arithmetic_dest, arithmetic_src0, arithmetic_src1);',self.fn['add32'])
        self.assertIn('@fmuls(arithmetic_dest, left_snapshot, arithmetic_src1);',self.fn['mul32'])
        self.assertIn('arith_left[0] / arith_right[0]',self.fn['div32'])
        self.assertIn('math_lib.sqrt(value)',self.fn['sqrt32'])
        self.assertNotIn('allreduce_nrm2',code(self.kernel))
        self.assertNotIn('fmac',code(self.kernel))
        self.assertIn('divisor_n[0] = @as(f32, nrows);',self.fn['prepare_body'])

    def test_resource_handoff_guards_and_negative_mutants(self):
        for name in ('begin_sum','finish_body','start'):
            body=self.fn[name]; returning_guard(body)
            with self.assertRaises(AssertionError):
                returning_guard(body.replace('return;','',1))
        callback=self.fn['barrier_done']
        self.assertLess(callback.index('reduction_armed = false;'),callback.index('second_phase();'))
        self.assertLess(self.fn['begin_sum'].index('reduction_armed = true;'),self.fn['begin_sum'].index('reduce_mod.allreduce'))
        callers={name for name,body in self.fn.items() if 'begin_sum();' in body}
        self.assertEqual(callers,{'first_phase','second_phase','third_phase'})

    def test_reset_status_epoch_and_same_root_clock_contract(self):
        prep=self.fn['prepare_body']
        for name in ('vector_bits','local_sum_bits','global_sum_bits','scalar_bits'):
            self.assertIn(name+'[j] = POISON;',prep)
        self.assertIn('input_echo_bits[j] = input_bits[j];',prep)
        self.assertIn('run_config[0] > 3',self.fn['local_errors'])
        self.assertIn('run_config[0] != last_epoch + 1',self.fn['local_errors'])
        self.assertEqual(self.fn['before_root_broadcast'].count('timestamp.get_timestamp'),2)
        self.assertIn('if (phase == PRECHECK or phase == BODY) { return; }',self.fn['before_root_broadcast'])
        self.assertIn('body_status[7] != 9 * @as(u32, VALID)',self.fn['barrier_done'])
        self.assertIn('body_status[8] != 8',self.fn['barrier_done'])

    def test_exact_source_level_math_census(self):
        stages=[self.fn[n] for n in ('first_phase','second_phase','third_phase')]
        adds=sum(len(re.findall(r'\badd32\(',s))+len(re.findall(r'\bsub32\(',s)) for s in stages)
        muls=sum(len(re.findall(r'\bmul32\(',s)) for s in stages)
        divs=sum(len(re.findall(r'\bdiv32\(',s)) for s in stages)
        self.assertEqual((adds,muls,divs),(13,2,4))
        self.assertEqual(self.fn['final_scalars'].count('sqrt32('),2)
        self.assertEqual(self.fn['final_scalars'].count('div32('),2)
        self.assertEqual((13*3000,2*3000,9*112,9*63),(39000,6000,1008,567))

    def test_slim_resource_namespace_and_absent_H_transport(self):
        self.assertIn('.input_queues = [1]u16{3}, .output_queues = [1]u16{6}',self.kernel)
        self.assertIn('@get_color(7)',self.layout)
        self.assertEqual(re.findall(r'@get_local_task_id\((\d+)\)',self.layout),['8','9','22','23'])
        for forbidden in ('spmv_mod','hypersparse_spmv','message_passing','mp.init','Q_READY'):
            self.assertNotIn(forbidden,code(self.kernel)+code(self.layout))
        self.assertEqual(self.fn['external_completion'].strip(),'return false;')


if __name__ == '__main__':
    unittest.main()
