"""Independent local source-serialization checks; no solver or simulator."""
import hashlib,json,re,unittest
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
R=H.parent
C=H/'candidate-v1'
P=R/'continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1'
D=R/'fsai_native_transport_design_20260929_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def arrays(p):
    return {n:[int(v) for v in body.split(',') if v] for n,t,body in re.findall(r'const (\w+) = \[\d+\](u16|u32)\{([^}]*)\};',p.read_text())}
class SourceTests(unittest.TestCase):
    def test_closed_hashes(self):
        m=json.loads((C/'manifest.json').read_text())
        actual={p.relative_to(C/'source').as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in (C/'source').rglob('*') if p.is_file()}
        self.assertEqual(actual,m['sources']);self.assertEqual(len(actual),80)
    def test_exact_factors(self):
        f=R/'fsai_cho_feasibility_20260929_v1/evidence-v1/r0/fixed-cold/frame-0/factor.npz'
        self.assertEqual(sha(f),'701ada4f4c3cf123571f13a696011c707656cef849e2a960f420eeb7e907db6a')
        with np.load(f,allow_pickle=False) as z:
            vals=z['G_data'].view(np.uint32);idx=z['G_indices'];ptr=z['G_indptr']
            pairs={(row,int(idx[k])):int(vals[k]) for row in range(105) for k in range(ptr[row],ptr[row+1])}
        reconstructed={}
        for kind in ('g','gt'):
            out={}
            for o in range(35):
                a=arrays(C/f'source/factor/pe_{o:04d}.csl')
                for row in range(3):
                    for k in range(a[kind+'_ptr'][row],a[kind+'_ptr'][row+1]):
                        key=(o*3+row,a[kind+'_cols'][k]);self.assertNotIn(key,out)
                        out[key]=a[kind+'_bits'][k]
            reconstructed[kind]=out
        self.assertEqual(reconstructed['g'],pairs)
        self.assertEqual(reconstructed['gt'],{(j,i):b for (i,j),b in pairs.items()})
    def test_unchanged_parent_and_reversible_hooks(self):
        for p in (P/'source').rglob('*'):
            if p.is_file() and p.name not in ('kernel.csl','layout.csl'):
                self.assertEqual(p.read_bytes(),(C/'source'/p.relative_to(P/'source')).read_bytes())
        old=(P/'source/kernel.csl').read_text();new=(C/'source/kernel.csl').read_text()
        new=re.sub(r'// FSAI-QUALIFICATION-BEGIN\n.*?// FSAI-QUALIFICATION-END\n\n','',new,flags=re.S)
        new=new[:new.index('\nvar export_fsai_status:')]
        for hook in ('\n    if (fsai_external_completion()) { return true; }',
                     '\n    if (fsai_barrier_done()) { return; }',
                     '\n    if (fsai_status[0] == 1 or fsai_status[0] == 3 or fsai_status[0] == 4) { return; }',
                     '\n    if (fsai_status[0] != 0) { record_wrapper_error(); return; }'):
            self.assertEqual(new.count(hook),1);new=new.replace(hook,'')
        new=new.replace('pilot_status[23] = 31','pilot_status[23] = 30').replace('qfp_root(1, 31)','qfp_root(1, 30)').replace('bridge_status[14] = 31','bridge_status[14] = 30')
        new=new.replace('ABI31 additive factor qualification; original Jacobi solver retained, NOT FSAI-PCG.','ABI30 common-scaffold CHO105 accumulation-policy candidate.')
        self.assertEqual(new,old)
    def test_schedule_masks(self):
        s=json.loads((D/'SCHEDULES.json').read_text())['variants']['endpoint']
        raw=(C/'source/factor_schedule_layout.csl').read_text()
        rows=re.findall(r'\.roles = \[21\]u16\{([^}]*)\}, \.counts = \[21\]u16\{([^}]*)\}, \.expected = \[4\]u32\{([^}]*)\}',raw)
        self.assertEqual(len(rows),35)
        for o,(r,c,m) in enumerate(rows):
            self.assertEqual(list(map(int,r.split(','))),s['per_owner_G_role_peer_u16'][o])
            self.assertEqual(list(map(int,c.split(','))),s['phase_expected_pairs_u16'])
            a=arrays(C/f'source/factor/pe_{o:04d}.csl');mask=[]
            for kind in ('g','gt'):
                demands={o}|{i//3 for i in a[kind+'_cols']};n=sum(1<<x for x in demands)
                mask += [n & 0xffffffff,n>>32]
            self.assertEqual(list(map(int,m.split(','))),mask)
    def test_all_old_exports_retained(self):
        for name in ('kernel.csl','layout.csl'):
            old=set(re.findall(r'@export_(?:name|symbol)\([^\n]+',(P/'source'/name).read_text()))
            new=set(re.findall(r'@export_(?:name|symbol)\([^\n]+',(C/'source'/name).read_text()))
            self.assertTrue(old<=new)
    def test_ready_code_unique(self):
        codes={e*32+k*4+p*2+m for e in range(1,5) for k in (4,5) for p in (0,1) for m in (0,1)}
        self.assertEqual(len(codes),32)
        for c in codes:self.assertEqual(float(np.float32(c)),float(c))
if __name__=='__main__':unittest.main(verbosity=2)
