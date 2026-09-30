"""Local negative tests. Synthetic mutations never modify historical evidence."""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import numpy as np
import verify as v


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=v.strict_json(v.read(BUNDLE/'MANIFEST.json'))
        cls.raws={p:v.read(BUNDLE/p) for p in cls.manifest['files']}
        cls.problems={n:v.load_problem(n,f,cls.raws) for n,f in cls.manifest['problems'].items()}
        cls.cases={c['id']:c for c in cls.manifest['cases']}
        cls.result=v.verify(BUNDLE,PIN)

    def test_all_seven_raw_endpoints(self):
        self.assertEqual(len(self.result['cases']),7)
        self.assertEqual(self.result['selected_raw_transfers_decoded'],35)
        self.assertTrue(all(x['accepted'] for x in self.result['cases'].values()))

    def test_wrong_manifest_anchor(self):
        with self.assertRaisesRegex(ValueError,'manifest SHA256'):v.verify(BUNDLE,'0'*64)

    def test_manifest_file_corruption(self):
        # Minimal synthetic bundle fails file identity before reaching numerical work.
        with tempfile.TemporaryDirectory(prefix='qeq-reader-hash-') as t:
            root=Path(t);m=copy.deepcopy(self.manifest)
            key=next(iter(m['files']));m['files']={key:m['files'][key]}
            target=root/key;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b'corrupted')
            data=json.dumps(m).encode();(root/'MANIFEST.json').write_bytes(data)
            with self.assertRaisesRegex(ValueError,'Manifest identity'):
                v.verify(root,hashlib.sha256(data).hexdigest())

    def test_path_traversal(self):
        for path in ('../escape.npz','/absolute','C:/absolute','foo\\bar','foo/../bar'):
            with self.subTest(path=path),self.assertRaises(ValueError):v.confined(BUNDLE,path)

    def test_duplicate_json(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):v.strict_json(b'{"a":1,"a":2}')

    def test_nonfinite_json(self):
        with self.assertRaisesRegex(ValueError,'Nonfinite'):v.strict_json(b'{"a":NaN}')

    def test_invalid_npz_member(self):
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as z:z.writestr('../escape.npy',b'bad')
        with self.assertRaisesRegex(ValueError,'Flat'):v.archive(data.getvalue())

    def test_nonbijective_permutation(self):
        p=np.array([0,0,2],dtype='<i8')
        with self.assertRaisesRegex(ValueError,'Bijection'):v.permutation(p,p,3)

    def test_inconsistent_inverse(self):
        with self.assertRaisesRegex(ValueError,'inverse'):
            v.permutation(np.array([1,0,2],dtype='<i8'),np.arange(3,dtype='<i8'),3)

    def test_wrong_but_bijective_mapping_rejected_by_fixture(self):
        files=self.manifest['problems']['water3000'];raws=dict(self.raws)
        a=v.archive(raws[files['fixture']]);p=a['permutation_new_to_old'];p[[0,1]]=p[[1,0]]
        a['permutation_old_to_new'][p]=np.arange(len(p));buf=io.BytesIO();np.savez_compressed(buf,**a)
        raws[files['fixture']]=buf.getvalue()
        with self.assertRaisesRegex(ValueError,'mapped'):
            v.load_problem('water3000',files,raws)

    def test_wrong_operator_rejected_by_fixture(self):
        files=self.manifest['problems']['cho105'];raws=dict(self.raws)
        a=v.archive(raws[files['reference']]);a['H32'][0,0]+=np.float32(1)
        buf=io.BytesIO();np.savez_compressed(buf,**a);raws[files['reference']]=buf.getvalue()
        with self.assertRaisesRegex(ValueError,'fixture identity'):v.load_problem('cho105',files,raws)

    def test_charge_perturbation_fails_fixed_gates(self):
        p=self.problems['cho105'];q=p['reference'].copy();q[0]+=1e-3;q[1]-=1e-3
        self.assertFalse(v.endpoint(p,q)['endpoint_joint_pass'])

    def test_nonfinite_charge_rejected(self):
        p=self.problems['cho105'];q=p['reference'].copy();q[0]=np.nan
        with self.assertRaisesRegex(ValueError,'Finite'):v.endpoint(p,q)

    def selected_raw(self,key):
        c=self.cases['ordinary_abi32'];meta=v.strict_json(self.raws[c['prefix']+'capture.json'])
        row=next(x for x in meta['records'] if x['key']=='final_'+key)
        pair=v.archive(self.raws[c['raw'][key]])
        return pair,row

    def test_wrong_wire_layout_rejected(self):
        pair,row=self.selected_raw('pilot_vectors')
        pair['values']=pair['wire_u32'].reshape(7,5,12,order='C').copy()
        with self.assertRaisesRegex(ValueError,'wire decoding'):v.decode(pair,row,5,7,12,'u4')

    def test_wire_geometry_rejected(self):
        pair,row=self.selected_raw('pilot_vectors');row['width']=7
        with self.assertRaisesRegex(ValueError,'geometry'):v.decode(pair,row,5,7,12,'u4')

    def test_online_nonacceptance_cannot_pass(self):
        s,_=self.selected_raw('pilot_status');a,_=self.selected_raw('pilot_scalars')
        status=s['values'].reshape(35,24).copy();status[:,6]=2
        with self.assertRaisesRegex(ValueError,'status field 6'):v.ledger(status,a['values'].reshape(35,12),32)

    def test_online_gate_not_replaced_by_offline(self):
        s,_=self.selected_raw('pilot_status');a,_=self.selected_raw('pilot_scalars')
        scalars=a['values'].reshape(35,12).copy();scalars.view('<f4')[:,4]=np.float32(1e-3)
        with self.assertRaisesRegex(ValueError,'online gates'):v.ledger(s['values'].reshape(35,24),scalars,32)

    def test_clock_nonroot_rejected(self):
        a,_=self.selected_raw('root_time');words=a['values'].reshape(35,6).copy();words[0,0]=1
        with self.assertRaisesRegex(ValueError,'Root-only'):v.root_cycles(words)

    def test_clock_zero_span_rejected(self):
        with self.assertRaisesRegex(ValueError,'modular clock'):v.root_cycles(np.zeros((2,6),dtype='<u2'))

    def test_clock_modular_wrap(self):
        a=np.zeros((2,6),dtype='<u2');a[-1]=[65530,65535,65535,4,0,0]
        self.assertEqual(v.root_cycles(a),10)

    def test_comparison_rejects_ineligible_denominators(self):
        good=self.result['cases']['ordinary_abi32'];candidate=self.result['cases']['selective_abi30_first']
        for key,value in [('accepted',False),('problem','water3000'),('problem_identity','wrong'),
                          ('unit','seconds'),('timing_scope','two H products'),('gates',{}),
                          ('cycles',0),('cycles',True)]:
            a=copy.deepcopy(good);a[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):v.compare(a,candidate)

    def test_no_full_size_or_publication_claim(self):
        self.assertFalse(self.result['full_size_speedup_established'])
        self.assertFalse(self.result['publication_claim'])
        self.assertFalse(self.result['full_native_custody_reaudited'])
        self.assertEqual(self.result['comparisons']['selective_vs_ordinary']['cycles_saved'],30)

    def test_accepted_flag_cannot_override_bad_endpoint(self):
        a=copy.deepcopy(self.result['cases']['ordinary_abi32'])
        b=self.result['cases']['selective_abi30_first']
        a['endpoint']['charge_max_abs_error']=0.001
        with self.assertRaisesRegex(ValueError,'Fixed accepted'):v.compare(a,b)

    def test_shared_relaxed_gates_cannot_pass(self):
        a=copy.deepcopy(self.result['cases']['ordinary_abi32'])
        b=copy.deepcopy(self.result['cases']['selective_abi30_first'])
        a['gates']['residual']=b['gates']['residual']=0.1
        with self.assertRaisesRegex(ValueError,'Fixed accepted'):v.compare(a,b)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--manifest-sha256',required=True)
    args=p.parse_args();BUNDLE=args.bundle.resolve();PIN=args.manifest_sha256
    unittest.main(argv=['test_verify.py'],verbosity=2)
