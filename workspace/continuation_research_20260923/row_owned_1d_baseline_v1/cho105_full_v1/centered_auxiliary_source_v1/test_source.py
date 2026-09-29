"""Source/startup-only regressions; existing saved predictor readback, no solve."""
import json
from pathlib import Path
import re
import unittest
import numpy as np
import derive as d
import startup_model as m


class Source(unittest.TestCase):
    def test_full_parent_and_exact_inverse(self):
        meta,sources,kernel,plan=d.collect()
        self.assertEqual(d.reverse(kernel),sources['kernel.csl'])
        self.assertEqual(len(meta['sources']),39)
        self.assertEqual(plan['sha256'],d.PLAN_SHA)

    def test_all_clocks_exports_and_call_sites_preserved(self):
        _,sources,kernel,_=d.collect();old=sources['kernel.csl']
        for token in (b'timestamp.',b'aux_clock_at(',b'@export_symbol(',b'aux_reduce(',b'aux_launch_h(',b'aux_finish('):
            pattern=rb'[^\n]*'+re.escape(token)+rb'[^\n]*'
            # Reduction phase 1 is merely moved onto its own line by the cache block.
            if token==b'aux_reduce(':
                pattern=rb'aux_reduce\([^;]+;'
            self.assertEqual(re.findall(pattern,old),re.findall(pattern,kernel))
        self.assertEqual(kernel.count(b'aux_centered_chi[j] ='),1)
        self.assertEqual(kernel.count(b'aux_centered_chi'),3)
        self.assertIn(b'aux_g[j] = fp_add(aux_raw_hq[j], @bitcast(f32, aux_input_bits[j]));',kernel)
        self.assertIn(b'aux_rhs[k] = fp_sub(aux_rhs_value(lane, j), checked(@bitcast(f32, output_bits[k])));',kernel)

    def test_only_rhs_and_startup_function_bodies_change(self):
        _,sources,kernel,_=d.collect()
        pattern=rb'(?:noinline )?fn ([a-zA-Z_0-9]+)\([^\n]*\n.*?\n}'
        old={n:v for n,v in ((x.group(1),x.group(0)) for x in re.finditer(pattern,sources['kernel.csl'],re.S))}
        new={n:v for n,v in ((x.group(1),x.group(0)) for x in re.finditer(pattern,kernel,re.S))}
        self.assertEqual(old.keys(),new.keys())
        self.assertEqual({n for n in old if old[n]!=new[n]},{b'aux_rhs_value',b'aux_sum_done'})

    def test_cache_precedes_rhs_and_has_no_second_write(self):
        _,_,kernel,_=d.collect()
        phase0=kernel.index(b'if (s == 0 or s == 1)')
        projection=kernel.index(b'aux_project(&aux_g, a, 24);',phase0)
        copy=kernel.index(b'aux_centered_chi[j] = aux_g[j];',projection)
        reduction=kernel.index(b'aux_reduce(1, aux_sum(&aux_g, 0), 0.0);',copy)
        initial=kernel.index(b'if (s == 2)',reduction)
        self.assertTrue(phase0<projection<copy<reduction<initial)
        self.assertIn(b'if (s == 0) {',kernel[projection:copy])

    def test_missing_or_duplicate_anchor_rejected(self):
        raw=(d.PARENT/'source/kernel.csl').read_bytes()
        for corrupted in (raw.replace(d.EDITS[0][0],b''),raw+d.EDITS[0][0]):
            with self.assertRaises(ValueError):d.transform(corrupted)


class Startup(unittest.TestCase):
    def test_two_projection_cache_isolation(self):
        chi=np.linspace(-17.25,22.75,105,dtype='f4');before=chi.copy()
        out=m.startup(chi)
        ref=np.subtract(chi,out['center'],dtype='f4')
        np.testing.assert_array_equal(out['centered_chi'].view('u4'),ref.view('u4'))
        np.testing.assert_array_equal(chi.view('u4'),before.view('u4'))
        out['den_rhs'][:]=np.float32(200)
        np.testing.assert_array_equal(out['centered_chi'].view('u4'),ref.view('u4'))
        np.testing.assert_array_equal(m.fresh_rhs(out['centered_chi'],0,np.ones(105,dtype='f4')),
                                      np.subtract(m.neg(ref),np.float32(1),dtype='f4'))
        np.testing.assert_array_equal(m.fresh_rhs(out['centered_chi'],1,np.ones(105,dtype='f4')),
                                      np.full(105,-2,dtype='f4'))

    def test_sign_bits_and_invalid_inputs(self):
        words=np.array([0,0x80000000,0x3f800000,0xbf800000],dtype='u4')
        np.testing.assert_array_equal(m.neg(words.view('f4')).view('u4'),words^np.uint32(0x80000000))
        for value in (np.float32(np.nan),np.float32(np.inf),np.nextafter(np.float32(0),np.float32(1))):
            chi=np.zeros(105,dtype='f4');chi[0]=value
            with self.assertRaises(ValueError):m.startup(chi)
        with self.assertRaises(ValueError):m.startup(np.zeros(104,dtype='f4'))

    def test_saved_centered_predictor_exact_bits(self):
        screen=d.HERE.parent/'centering_screen_v1'
        plan_path=screen/'plan.json';result_path=screen/'case-v1/result.json'
        plan=json.loads(d.pinned(plan_path,'dd2906813a86356cbb2aa362dfc54b6bbca5a5ce503dde28c1e2d165e3791b17'))
        result_raw=d.pinned(result_path,'f606dbf10cc71e282232ea48dc20a147af0ea43b5b0c060a0e07b05ef0b0453a')
        result=json.loads(result_raw)
        self.assertEqual(result['plan'],d.identity(plan_path.read_bytes()))
        old_path=d.HERE.parent/'auxiliary_baseline_v1/plan.json'
        self.assertEqual(d.identity(old_path.read_bytes()),plan['parent_plan'])
        old=json.loads(old_path.read_bytes());record=old['inputs']['solver-inputs.npz']
        inputs=Path(record['path']);input_raw=d.pinned(inputs,record['sha256'])
        self.assertEqual(len(input_raw),record['bytes'])
        event=[e for e in result['events'] if e['kind']=='prediction']
        self.assertEqual(len(event),1);event=event[0]
        event_path=screen/'case-v1'/event['path'];event_raw=d.pinned(event_path,event['identity']['sha256'])
        self.assertEqual(d.identity(event_raw),event['identity'])
        with np.load(inputs,allow_pickle=False) as z:chi=z['chi'].copy()
        out=m.startup(chi)
        with np.load(event_path,allow_pickle=False) as z:
            for saved,actual in (('center_sum','center_sum'),('center','center'),('centered_chi','centered_chi'),('b_s','rhs_s'),('b_t','rhs_t')):
                np.testing.assert_array_equal(z[saved].view('u4'),np.asarray(out[actual],dtype='f4').view('u4'))
        self.assertEqual(inputs.read_bytes(),input_raw)
        self.assertEqual(event_path.read_bytes(),event_raw)
        self.assertEqual(result_path.read_bytes(),result_raw)


if __name__=='__main__':unittest.main()
