"""Full-grid host replay plus source invariants, not native liveness/performance."""
import io, json, unittest
from pathlib import Path
import numpy as np
import derive
HERE=Path(__file__).resolve().parent
FIX=HERE.parent/'operator_harness_v1/fixture-v1'

def arrays(path):
    with np.load(io.BytesIO(path.read_bytes()),allow_pickle=False) as f:return {n:f[n].copy() for n in f.files}

def copy_group(z,owner,group,source,target,source_base=0,dest_base=0,valid=None):
    base=int(z['owner_descriptor_base'][owner]);lo,hi=map(int,z['descriptor_offsets'][owner,group:group+2])
    copied=0
    for src,dst,count in z['descriptors'][base+lo:base+hi].astype('i8'):
        if not (0<count<=120 and copied+count<=120 and source_base+src+count<=len(source) and dest_base+dst+count<=len(target)):
            raise ValueError('descriptor bounds')
        if valid is not None:
            if valid[dst:dst+count].any():raise ValueError('duplicate store')
            valid[dst:dst+count]=True
        target[dest_base+dst:dest_base+dst+count]=source[source_base+src:source_base+src+count]
        copied+=int(count)
    return copied

def replay(z,q,epoch):
    q=q.copy();q[(q & 0x7fffffff)==0]=0
    row=np.full((1000,120),0x7fc00000,dtype='u4'); row_valid=np.zeros((1000,120),bool)
    compact=[np.full(int(n),0x7fc00000,dtype='u4') for n in z['compact_slots']]
    valid=[np.zeros(len(x),bool) for x in compact]
    rx=[[None,None] for _ in range(1000)]
    sendcounts=np.zeros(1000,dtype='i8');recvcounts=sendcounts.copy();words=sendcounts.copy()
    for o in range(1000):
        x=o%40;row[o,3*x:3*x+3]=q[3*o:3*o+3];row_valid[o,3*x:3*x+3]=True
    for stage in range(39):
        sent={}
        for o in range(1000):
            y,x=divmod(o,40)
            for d,good,sx,peer in ((0,x<39 and stage<=x,x-stage,o+1),(1,x>0 and x+stage<40,x+stage,o-1)):
                if good:
                    assert row_valid[o,3*sx:3*sx+3].all();sent[(o,peer)]=row[o,3*sx:3*sx+3].copy();sendcounts[o]+=1;words[o]+=3
        for o in range(1000):
            y,x=divmod(o,40)
            for good,sx,peer in ((x>stage,x-stage-1,o-1),(x+stage+1<40,x+stage+1,o+1)):
                if good:
                    assert not row_valid[o,3*sx:3*sx+3].any();row[o,3*sx:3*sx+3]=sent.pop((peer,o));row_valid[o,3*sx:3*sx+3]=True;recvcounts[o]+=1
        assert not sent
    assert row_valid.all()
    for o in range(1000):copy_group(z,o,0,row[o],compact[o],valid=valid[o])
    def count(o,sy):
        y=o//40;return int(z['incoming_counts'][o,sy if sy<y else sy-1])
    def header(sy,n):return np.uint32(0x80000000|(epoch<<14)|(sy<<8)|n)
    for stage in range(24):
        sent={}
        for o in range(1000):
            y,x=divmod(o,40)
            for d,good,sy,peer in ((0,y<24 and stage<=y,y-stage,o+40),(1,y>0 and y+stage<25,y+stage,o-40)):
                if not good:continue
                index=25 if d==1 and stage==0 else sy;n=int(z['outgoing_counts'][o,index])
                if not n:continue
                packet=np.empty(n+1,dtype='u4');packet[0]=header(sy,n)
                if stage==0:copied=copy_group(z,o,1+d,row[o],packet,dest_base=1)
                else:
                    source=rx[o][d];assert source is not None and source[0]==header(sy,count(o,sy))
                    copied=copy_group(z,o,28+sy,source,packet,source_base=1,dest_base=1)
                assert copied==n;sent[(o,peer)]=packet;sendcounts[o]+=1;words[o]+=n+1
        next_rx=[[None,None] for _ in range(1000)]
        for o in range(1000):
            y,x=divmod(o,40)
            for d,good,sy,peer in ((0,y>stage,y-stage-1,o-40),(1,y+stage+1<25,y+stage+1,o+40)):
                if not good:continue
                n=count(o,sy)
                if not n:continue
                packet=sent.pop((peer,o));assert len(packet)==n+1 and packet[0]==header(sy,n)
                next_rx[o][d]=packet;recvcounts[o]+=1
                copied=copy_group(z,o,3+sy,packet,compact[o],source_base=1,valid=valid[o])
                assert copied==int(z['local_rank_prefix'][o,sy+1])-int(z['local_rank_prefix'][o,sy])
        assert not sent;rx=next_rx
    for o in range(1000):
        columns=z['compact_global_columns'][o,:len(compact[o])]
        assert valid[o].all() and np.array_equal(compact[o],q[columns])
    return int(words.sum()),int(sendcounts.sum()),int(recvcounts.sum())

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.z=arrays(FIX/'initialization.npz');cls.inputs=arrays(FIX/'inputs.npz')
    def test_two_changing_fullgrid_exact_transport_replays(self):
        q=self.inputs['input_bits'].reshape(1000,6)
        self.assertFalse(np.array_equal(q[:,:3],q[:,3:]))
        for epoch in (1,2):
            words,sent,received=replay(self.z,q[:,3*(epoch-1):3*epoch].reshape(-1),epoch)
            self.assertEqual(words,1165210);self.assertEqual(sent,received)
    def test_descriptor_duplicate_guard(self):
        z=self.z;o=0;src=np.zeros(120,dtype='u4');dst=np.zeros(int(z['compact_slots'][o]),dtype='u4');valid=np.zeros(len(dst),bool)
        copy_group(z,o,0,src,dst,valid=valid)
        with self.assertRaisesRegex(ValueError,'duplicate'):copy_group(z,o,0,src,dst,valid=valid)
    def test_every_initializer_and_manifest_file_authenticated(self):
        for arm in ('dense','sparse'):
            target=HERE/'candidate-v1'/arm;m=json.loads((target/'manifest.json').read_text())
            self.assertEqual(len(m['sources']),1004)
            for name,pin in m['sources'].items():self.assertEqual(derive.ident((target/'source'/name).read_bytes()),pin)
            self.assertEqual(len({r['owner'] for r in m['initializers']}),1000)
    def test_source_global_root_bracket_and_lifecycle(self):
        for arm in ('dense','sparse'):
            source=(HERE/'candidate-v1'/arm/'source/kernel.csl').read_text()
            self.assertIn('phase == BOOT or (phase == DONE and epoch == 1)',source)
            self.assertIn('if (active or lifecycle[0] != 0)',source)
            self.assertIn('if (epoch == 0 and status[2] == 0)',source)
            self.assertIn('const exchange_in_ut = @get_ut_id(4);',source)
            self.assertIn('const POISON: u32 = 0x7fc00000;',source)
            self.assertNotIn('rhs',source)
            self.assertEqual(source.count('.activate = RECV_TASK, .ut_id = exchange_in_ut'),4)
    def test_all_rows_preserve_order_and_term_bits(self):
        z=self.z
        for o in range(1000):
            n=int(z['csr_rowptr'][o,3]);compact=z['csr_columns_compact'][o,:n];globalcols=z['csr_columns_global'][o,:n]
            self.assertTrue(np.array_equal(z['compact_global_columns'][o,compact],globalcols))
            for r in range(3):
                a,b=map(int,z['csr_rowptr'][o,r:r+2]);self.assertTrue(np.all(np.diff(globalcols[a:b].astype('i4'))>0))

if __name__=='__main__':unittest.main(verbosity=2)
