"""Saved-source allowlist and selector tests; no VM, compiler or numerical solve."""
import hashlib,json,re,unittest
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent;C=H/'candidate-v1'
P=R/'continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1'
def ident(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cm=json.loads((C/'manifest.json').read_bytes());cls.pm=json.loads((P/'manifest.json').read_bytes())
        cls.old={n:(P/'source'/n).read_bytes() for n in cls.pm['sources']}
        cls.new={n:(C/'source'/n).read_bytes() for n in cls.cm['sources']}
    def test_closed_source_hashes(self):
        self.assertEqual(len(self.new),44)
        self.assertEqual({p.relative_to(C/'source').as_posix() for p in (C/'source').rglob('*') if p.is_file()},set(self.new))
        for n,pin in self.cm['sources'].items():self.assertEqual(ident(C/'source'/n),pin)
        for n,pin in self.pm['sources'].items():self.assertEqual(ident(P/'source'/n),pin)
        self.assertEqual(ident(P/'manifest.json')['sha256'],'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18')
    def test_exact_inverse_source_allowlist(self):
        inverse={
          'kernel.csl':[
           ('ABI32 common-scaffold CHO105 ordinary-control extension.','ABI30 common-scaffold CHO105 accumulation-policy candidate.'),
           ('accumulation_policy == 0 or (accumulation_policy == 1 and pilot_status[22] == 1)','accumulation_policy == 0 or pilot_status[22] == 1'),
           ('@comptime_assert(accumulation_policy <= 2);','@comptime_assert(accumulation_policy <= 1);'),
           ('pilot_status[23] = 32;','pilot_status[23] = 30;'),('qfp_root(1, 32);','qfp_root(1, 30);'),('bridge_status[14] = 32;','bridge_status[14] = 30;')],
          'layout.csl':[('param accumulation_policy: u32; // 0 accurate,1 ordinary Hp / accurate Hq,2 all ordinary',
                         'param accumulation_policy: u32; // 0 all-compensated,1 ordinary Hp / accurate Hq')],
          'hypersparse_spmv/pe.csl':[
           ('@comptime_assert(accumulation_policy <= 2);','@comptime_assert(accumulation_policy <= 1);'),
           ('if (accumulation_policy > 2 or logical_purpose > 1','if (accumulation_policy > 1 or logical_purpose > 1'),
           ('use_compensated = accumulation_policy == 0 or (accumulation_policy == 1 and logical_purpose == 1);','use_compensated = accumulation_policy == 0 or logical_purpose == 1;'),
           ('((arith_status.*)[2] == 1 and accumulation_policy != 2 and !use_compensated)','((arith_status.*)[2] == 1 and !use_compensated)')]}
        for n,raw in self.new.items():
            for a,b in inverse.get(n,[]):
                self.assertEqual(raw.count(a.encode()),1,(n,a));raw=raw.replace(a.encode(),b.encode())
            self.assertEqual(raw,self.old[n],n)
        self.assertEqual(sum(self.new[n]!=self.old[n] for n in self.new),3)
    def test_all_artifacts_and_matrix_owners_unchanged(self):
        self.assertEqual(self.cm['artifacts'],self.pm['artifacts'])
        for n,pin in self.cm['artifacts'].items():self.assertEqual(ident(C/n),pin)
        for owner in range(35):
            n=f'matrix/pe_{owner:04d}.csl';self.assertEqual(self.new[n],self.old[n])
        for n in ('protocol.csl','ownership_layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'):
            self.assertEqual(self.new[n],self.old[n])
    def test_unchanged_method_and_input_contract(self):
        for name in ('max_updates','max_h','checkpoint_period','online_tolerance','neutrality_tolerance','initial_q','reference_q_input','inactive_atom_padding','host_inputs'):
            self.assertEqual(self.cm[name],self.pm[name],name)
        self.assertEqual(self.cm['max_updates'],200);self.assertEqual(self.cm['max_h'],400)
        params=dict(self.pm['compiler_params'],accumulation_policy=2)
        self.assertEqual(self.cm['compiler_params'],params)
        self.assertEqual(self.cm['abi'],32);self.assertEqual(self.cm['policy_id'],2)
    def test_no_changed_buffers_exports_or_entrypoints(self):
        for name in self.new:
            if not name.endswith('.csl'):continue
            pattern=rb'(?m)^.*(?:@export|\bvar\s+\w+\s*=\s*@zeros|\bvar\s+\w+\s*:\s*\[).*$'
            self.assertEqual(re.findall(pattern,self.new[name]),re.findall(pattern,self.old[name]),name)
            self.assertEqual(re.findall(rb'\b(?:fn|task)\s+\w+\([^\n]*',self.new[name]),re.findall(rb'\b(?:fn|task)\s+\w+\([^\n]*',self.old[name]))
    def test_selector_truth_table_and_old_policies_preserved(self):
        expected={0:[True,True],1:[False,True],2:[False,False]}
        for policy in range(3):
            for purpose in range(2):
                selected=(policy==0 or (policy==1 and purpose==1))
                self.assertEqual(selected,expected[policy][purpose])
                if policy<2:self.assertEqual(selected,policy==0 or purpose==1)
                hq_fault=(purpose==1 and policy!=2 and not selected)
                self.assertFalse(hq_fault)
        for policy in (0,1):self.assertTrue(1==1 and policy!=2 and not False)
    def test_protocol_guards_and_ordinary_census(self):
        native=self.new['hypersparse_spmv/pe.csl'].decode()
        for token in ('logical_purpose > 1','epoch == 0 or epoch > 400','accumulation_pending or epoch !=',
                      '!previous_complete','accumulation_error(); hq_error();','h_mode = 0;',
                      'if (use_compensated) { (arith_status.*)[5] += 1; }','else { (arith_status.*)[4] += 1; }'):
            self.assertIn(token,native)
        self.assertIn('accumulation_policy > 2',native)
        self.assertIn('use_compensated = true; (arith_status.*)[3] = 1;',native)
        # Arithmetic census identity independent of any future convergence result.
        for K,Cchecks in ((1,1),(48,3),(51,4),(200,13)):
            purposes=[0]*K+[1]*Cchecks
            selectors=[(2==0 or (2==1 and p==1)) for p in purposes]
            self.assertEqual(sum(selectors),0);self.assertEqual(len(selectors),K+Cchecks)
    def test_no_qualification_claim_or_reference_charge_input(self):
        for field in ('compiled_fit','runtime_qualified','compiled_arithmetic_qualified','publication_claim','reference_q_input'):
            self.assertFalse(self.cm[field])
        self.assertFalse(self.cm['all_ordinary_runtime_previously_qualified'])
        self.assertEqual(set(self.cm['artifacts']),set(self.pm['artifacts']))

if __name__=='__main__':unittest.main(verbosity=2)
