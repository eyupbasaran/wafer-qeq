"""Preserve and adapt the pinned fake-SDK suite for both ABI30 policies."""
import hashlib
from pathlib import Path
import re

import derive as d

TEST_SHA='0a7bf0341ca781a6e3400039e2ba57623bd8d3ab6401b1deafd645094229e343'

EXTRA=r'''

class AllCompPortableTests(PortableTests):
    policy = 0


class PolicyIdentityTests(unittest.TestCase):
    def admission(self, policy):
        manifest=json.loads((CANDIDATES[policy]/'manifest.json').read_bytes())
        hashes=dict(compile_receipt_sha256='1'*64,compile_ack_sha256='2'*64,
                    static_audit_sha256='3'*64,source_review_sha256='4'*64)
        return dict(schema='cho105-sdk-selective-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',
                    arm='sdk',abi=30,accumulation_policy=policy,compiler_params=c.params(policy),
                    source_manifest_sha256=c.source_sha(policy),input_archive_sha256=c.INPUT_SHA,
                    matrix_archive_sha256=c.MATRIX_SHA,stored_compute_images=35,initialized_matrix_objects=315,
                    all_initializers_verified=True,all_transpose_plans_verified=True,
                    transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
                    full_runtime_matrix_persistence_verified=False,compile_ack_verified=True,
                    max_low_memory_end=42032,max_low_load_end=42032,**hashes,
                    source_inventory=manifest['sources'],
                    build_inventory={'bin/SYNTHETIC_%02d.elf'%i:dict(bytes=1,sha256='5'*64) for i in range(35)},
                    evidence_files={'SYNTHETIC/'+k+'.json':dict(bytes=1,sha256=v) for k,v in hashes.items()})

    def test_cross_policy_admission_rejected(self):
        for policy in (0,1):
            value=self.admission(policy)
            self.assertIs(c.check_admission(value,policy),value)
            with self.assertRaises(ValueError):c.check_admission(value,1-policy)
            for key,change in (('accumulation_policy',bool(policy)),
                               ('source_manifest_sha256',c.source_sha(1-policy))):
                bad=copy.deepcopy(value);bad[key]=change
                with self.assertRaises(ValueError):c.check_admission(bad,policy)
            bad=copy.deepcopy(value);bad['compiler_params']['accumulation_policy']=bool(policy)
            with self.assertRaises(ValueError):c.check_admission(bad,policy)

    def test_expected_policy_cannot_be_inferred_or_boolean(self):
        for value in (True,False,None,'0',2,-1):
            with self.assertRaises(ValueError):c.source_sha(value)
        with self.assertRaises(TypeError):c.check_admission(self.admission(0))
        with self.assertRaises(TypeError):c.verify_session({})

    def test_source_bytes_same_but_exact_manifest_identities_differ(self):
        manifests=[json.loads((CANDIDATES[p]/'manifest.json').read_bytes()) for p in (0,1)]
        self.assertEqual(manifests[0]['sources'],manifests[1]['sources'])
        self.assertNotEqual(c.source_sha(0),c.source_sha(1))
        self.assertEqual(manifests[0]['compiler_params'],c.params(0))
        self.assertEqual(manifests[1]['compiler_params'],c.params(1))

    def test_cold_arithmetic_status_is_observed(self):
        capture={'initial_'+n:np.zeros((c.H,c.W,size),dtype='<'+kind) for n,(size,kind) in c.DYNAMIC.items()}
        c.check_cold(capture)
        capture['initial_arith_status'][2,3,7]=1
        with self.assertRaisesRegex(ValueError,'arith_status'):c.check_cold(capture)

    def test_no_policy_runtime_H2D_or_extra_entry(self):
        source=(HERE/'driver.py').read_text()
        self.assertEqual(source.count("name = 'pilot_input_bits'"),1)
        self.assertIn('args.accumulation_policy',source)
        self.assertNotIn("name = 'arith_status'",source)
        self.assertEqual(source.count("runner.launch('start'"),1)

'''


def main():
    out=d.HERE/'test_portable.py';d.need(not out.exists(),'Fresh test source')
    raw=(d.PARENT/'test_portable.py').read_bytes();d.need(hashlib.sha256(raw).hexdigest()==TEST_SHA,'Pinned fakeSDK parent')
    code=raw.decode().replace('ABI29','ABI30')
    code=d.once(code,"CANDIDATE = HERE.parent/'cho105_resident_v1/candidate-v1'",
                "FROZEN = json.loads((HERE/'FREEZE.json').read_text())\nCANDIDATES = {int(k):Path(v) for k,v in FROZEN['candidate_paths'].items()}")
    code=d.once(code,'class PortableTests(unittest.TestCase):','class PortableTests(unittest.TestCase):\n    policy = 1')
    code=d.once(code,'    def setUp(self):','    def setUp(self):\n        self.candidate = CANDIDATES[self.policy]')
    code=code.replace('(CANDIDATE/','(self.candidate/')
    code=code.replace('c.load_inputs(self.fixture)','c.load_inputs(self.fixture, self.policy)')
    code=d.once(code,"{'schema':'SYNTHETIC-NONADMITTED-TEST'}, sdk_loader=","{'schema':'SYNTHETIC-NONADMITTED-TEST'}, self.policy, sdk_loader=")
    code=d.once(code,"self.memory['pilot_status'][:,:,23] = 29","self.memory['pilot_status'][:,:,23] = 30")
    code=d.once(code,"c.check_admission({'schema':'SYNTHETIC-NONADMITTED-TEST'})",
                "c.check_admission({'schema':'SYNTHETIC-NONADMITTED-TEST'}, self.policy)")
    code=d.once(code,"'0'*64, 'sdk')","'0'*64, 'sdk', self.policy)")
    code=code.replace('CHO105_RESIDENT_SESSION_ABI30','CHO105_SELECTIVE_SESSION_ABI30')
    for old,new in ((41,42),(83,85),(65520,66080),(89,91),(178,182)):
        code=re.sub(r'\b'+str(old)+r'\b',str(new),code)
    # Check both policies reject the other fixture identity in the existing
    # input-contract test, before adding its forbidden reference extra.
    code=d.once(code,"        self.assertEqual(set(self.inputs), {'pilot_input_bits'})",
                "        with self.assertRaisesRegex(ValueError, 'Exact candidate manifest'):\n            c.load_inputs(self.fixture, 1-self.policy)\n        self.assertEqual(set(self.inputs), {'pilot_input_bits'})")
    code=d.once(code,"if __name__ == '__main__':",EXTRA+"\nif __name__ == '__main__':")
    with out.open('x',newline='\n') as f:f.write(code)
    print(d.ident(out.read_bytes()))


if __name__=='__main__':main()
