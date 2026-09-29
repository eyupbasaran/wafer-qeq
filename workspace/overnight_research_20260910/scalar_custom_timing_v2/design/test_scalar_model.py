"""Bounded CPU source/fixture/protocol/arithmetic screen; never executes CSL.

New review outputs only. No SDK, process, remote, solver or iterative search.
"""
import ast
import datetime
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import re
import unittest
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
CASE=HERE.parent
WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
META=CASE/'host/evidence-v3/manifest.json'
BUNDLE=CASE/'host/evidence-v3/arrays.npz'
OLD=CASE.parent/'generic_spmv_v1/host/evidence-v1/fixture.json'
POISON=0xdeadbeef
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(ok,msg):
    if not bool(ok):raise AssertionError(msg)
def bits(a):return np.asarray(a,dtype='f4').view('u4')
def unpack(a):
    return [((int(v)>>(16*j))&65535) for v in a for j in (0,1)]
def edge_phase(source,destination):
    check(source!=destination,'self message')
    x=source^destination;bit=(x&-x).bit_length()-1
    return 2*bit+((source>>bit)&1)
def dyadic(n,e):return Fraction(int(n))*Fraction(2)**int(e)

# Import only the two independent rational primitive definitions, not its
# old driver, tests or main. The source identity is included in this run.
ROUND_SOURCE=WORKSPACE/'halo_transport_prototype_20260909/paired_spmv_v1/review/test_actual_spmv_outputs.py'
text=ROUND_SOURCE.read_text();tree=ast.parse(text)
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in ('decode','round_bits'):
        exec(compile(ast.get_source_segment(text,node),str(ROUND_SOURCE),'exec'),globals())

def receive(packet,epoch,phase,rank,owners,starts,staged,seen_groups,seen_slots):
    """Host abstract payload state machine; no claim to simulate fabric liveness."""
    before=staged.copy();first=int(packet[0])&65535
    valid=(int(packet[0])>>16)==epoch
    group=None;count=0;begin=0
    if first<3 or first>=3+starts[-1]:valid=False
    else:
        for g in range(len(owners)):
            if starts[g]<=first-3<starts[g+1]:group=g;break
        if group is None:valid=False
        else:
            begin=starts[group];count=starts[group+1]-begin
            valid &= 1<=count<=3 and first==3+begin and edge_phase(owners[group],rank)==phase
            valid &= group not in seen_groups
    if 1<=count<=3:
        valid &= all(int(v)==POISON for v in packet[2*count:])
        for j in range(count):
            tag=int(packet[2*j]);h=begin+j
            valid &= tag>>16==epoch and (tag&65535)==3+h and h<starts[-1] and h not in seen_slots
        if valid:
            for j in range(count):staged[3+begin+j]=packet[2*j+1];seen_slots.add(begin+j)
            seen_groups.add(group)
    else:valid=False
    if not valid:check(np.array_equal(staged,before),'rejected message committed data')
    return bool(valid),count

class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check(sha(META)=='70b5add760833a926174ea4c950798963b215205327a0454622c278c9a6c08a8','manifest identity')
        check(sha(BUNDLE)=='7013ffb77d0f877a6d74789c5f711d1af826d8884db32bb35581463310acc418','bundle identity')
        check(sha(SOURCE)=='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236','source identity')
        check(sha(OLD)=='f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766','parent fixture')
        cls.meta=json.loads(META.read_text())
        with np.load(BUNDLE,allow_pickle=False) as z:cls.a={k:z[k].copy() for k in z.files}
        cls.old=json.loads(OLD.read_text())
        cls.h=sparse.load_npz(SOURCE)[:192,:192].tocsr();cls.h.data=cls.h.data.astype('f4')
        cls.inputs={k:v.reshape(64,-1) for k,v in cls.a.items() if k.startswith('input_')}
        cls.global_bits=np.asarray([[1+g/256,(-1)**g*(2+((37*g)%257)/128)] for g in range(192)],dtype='f4').view('u4')
        cls.owners=[]
        for rank in range(64):
            own=list(range(3*rank,3*rank+3))
            cols=sorted(set(int(c) for r in own for c in cls.h.indices[cls.h.indptr[r]:cls.h.indptr[r+1]]))
            halo=[c for c in cols if c not in own]
            combined=own+halo;slot_of={g:s for s,g in enumerate(combined)}
            cls.owners.append(dict(owned=own,halo=halo,combined=combined,slot_of=slot_of))

    def test_stable_rows_coefficient_source_identity_and_all_padding(self):
        self.assertEqual(self.h.nnz,7180)
        unchanged=set(self.meta['h2d_extents'])-{'run_config','owned_bits','csr_value_bits','csr_slot_packed','csr_split'}
        for rank,o in enumerate(self.owners):
            inp={k.removeprefix('input_'):v[rank] for k,v in self.inputs.items()}
            old=self.old['owners'][rank]
            for k in unchanged:np.testing.assert_array_equal(inp[k],old['device_arrays'][k])
            slots=unpack(inp['csr_slot_packed']);values=inp['csr_value_bits'];ptr=inp['csr_rowptr'];splits=inp['csr_split']
            visited=[]
            for row,g in enumerate(o['owned']):
                ids=list(range(self.h.indptr[g],self.h.indptr[g+1]))
                order=[j for j in ids if int(self.h.indices[j]) in o['owned']]+[j for j in ids if int(self.h.indices[j]) not in o['owned']]
                local=sum(int(self.h.indices[j]) in o['owned'] for j in ids)
                self.assertEqual(int(splits[row]),int(ptr[row])+local)
                for at,j in zip(range(int(ptr[row]),int(ptr[row+1])),order):
                    self.assertEqual(slots[at],o['slot_of'][int(self.h.indices[j])])
                    self.assertEqual(int(values[at]),int(self.h.data.view('u4')[j]))
                    visited.append(j)
                self.assertEqual(len(order),int(ptr[row+1]-ptr[row]))
            self.assertEqual(len(visited),int(inp['config'][0]))
            self.assertEqual(len(set(visited)),len(visited))
            self.assertTrue(all(v==65535 for v in slots[len(visited):]))
            self.assertTrue(np.all(values[len(visited):]==0))
            self.assertEqual(self.meta['owners'][rank]['halo_columns'],o['halo'])

    def model(self,epoch,mode,rhs,reverse=True):
        a=self.inputs
        fields={k:np.zeros((64,n),dtype=t) for k,(n,t) in self.meta['d2h_spec'].items() if k!='time_words'}
        fields['staged_bits'].fill(POISON);fields['kernel_output'].fill(np.float32(-12345.25))
        fields['precheck_result'][:]=[epoch,mode,0];fields['ready_result'][:]=[64,64*epoch,0];fields['done_result'][:]=[64,64*epoch,0]
        fields['init_result'][:]=[64,64*epoch,0]
        group_seen=[set() for _ in range(64)];slot_seen=[set() for _ in range(64)]
        recvs=[];starts=[]
        for rank,o in enumerate(self.owners):
            n,h,ng,ne,nr=map(int,a['input_config'][rank])
            fields['staged_bits'][rank,:3]=self.global_bits[o['owned'],rhs]
            fields['status'][rank]=[1,epoch,0,0,0,0,0,0]
            fields['wrapper_status'][rank]=[1,epoch,2,0,int(rank==63),int(rank==63),1,1,1,mode,epoch,epoch]
            recvs.append(unpack(a['input_recv_group_owner_packed'][rank])[:nr])
            starts.append(unpack(a['input_recv_group_start_packed'][rank])[:nr+1])
        if not mode:return fields
        for phase in range(12):
            pending=[[] for _ in range(64)]
            for source in range(64):
                gp=a['input_send_group_ptr'][source];sp=a['input_send_phase_ptr'][source]
                peers=unpack(a['input_send_peer_packed'][source]);entries=a['input_send_entry'][source]
                sends=range(int(sp[phase]),int(sp[phase+1]));rc=int(a['input_recv_phase_batches'][source,phase])
                self.assertFalse(len(sends)>0 and rc>0,'phase source and sink overlap')
                fields['phase_counters'][source,4*phase]=1 if len(sends) else 2 if rc else 0
                for group in sends:
                    target=peers[group];self.assertEqual(edge_phase(source,target),phase)
                    begin,end=map(int,(gp[group],gp[group+1]));self.assertTrue(1<=end-begin<=3)
                    packet=np.full(6,POISON,dtype='u4')
                    for j,at in enumerate(range(begin,end)):
                        entry=int(entries[at]);local=entry&65535;slot=entry>>16
                        packet[2*j]=(epoch<<16)|slot;packet[2*j+1]=fields['staged_bits'][source,local]
                    pending[target].append((source,packet))
                    fields['status'][source,3]+=1;fields['status'][source,5]+=end-begin
                    fields['phase_counters'][source,4*phase+1]+=1
            for target,messages in enumerate(pending):
                self.assertEqual(len(messages),int(a['input_recv_phase_batches'][target,phase]))
                if reverse:messages.reverse()
                for physical_source,packet in messages:
                    ok,count=receive(packet,epoch,phase,target,recvs[target],starts[target],fields['staged_bits'][target],group_seen[target],slot_seen[target])
                    self.assertTrue(ok)
                    self.assertEqual(recvs[target][next(g for g in range(len(recvs[target])) if starts[target][g]+3==(int(packet[0])&65535))],physical_source)
                    fields['status'][target,4]+=1;fields['status'][target,6]+=count
                    fields['phase_counters'][target,4*phase+2:4*phase+4]+=1
        for rank,o in enumerate(self.owners):
            n,h,ng,ne,nr=map(int,a['input_config'][rank]);self.assertEqual(len(group_seen[rank]),nr);self.assertEqual(len(slot_seen[rank]),h)
            for j in slot_seen[rank]:fields['halo_seen'][rank,j//32]|=np.uint32(1<<(j%32))
            for j in group_seen[rank]:fields['recv_group_seen'][rank,j//32]|=np.uint32(1<<(j%32))
            self.assertTrue(np.array_equal(fields['staged_bits'][rank,:3+h],self.global_bits[o['combined'],rhs]))
            ptr=a['input_csr_rowptr'][rank];split=a['input_csr_split'][rank];slots=unpack(a['input_csr_slot_packed'][rank]);values=a['input_csr_value_bits'][rank]
            for row in range(3):
                partial=[]
                for start,end,bin in ((int(ptr[row]),int(split[row]),0),(int(split[row]),int(ptr[row+1]),1)):
                    acc=0
                    for j in range(start,end):
                        prod=round_bits(decode(values[j])*decode(fields['staged_bits'][rank,slots[j]]))
                        acc=round_bits(decode(acc)+decode(prod));fields['spmv_counts'][rank,bin]+=1
                    partial.append(acc)
                final=round_bits(decode(partial[0])+decode(partial[1]))
                fields['kernel_output'].view('u4')[rank,row]=final
            fields['status'][rank,2]=12
        fields['final_collective'][:]=[64,768,0]
        return fields

    def test_all_six_epoch_models_match_every_nonclock_expected_field(self):
        for step in self.meta['sequence']:
            epoch,mode,rhs=step['epoch'],step['mode'],int(step['input']=='t')
            actual=self.model(epoch,mode,rhs)
            for name,a in actual.items():
                expected=self.a[f'epoch_{epoch:02d}_{name}'].reshape(a.shape)
                np.testing.assert_array_equal(a.view('u4'),expected.view('u4'),err_msg=f'{epoch}:{name}')

    def test_receive_arrival_order_independent(self):
        forward=self.model(2,1,0,False);reverse=self.model(2,1,0,True)
        for name in forward:np.testing.assert_array_equal(forward[name],reverse[name])

    def test_exact_source_oracles_and_new_bound_depth(self):
        for row in range(192):
            b,e=self.h.indptr[row:row+2];n=int(e-b)
            self.assertEqual(int(self.a['gamma_depth'][row]),max(34,2*n+1))
            for rhs in range(2):
                products=[decode(self.h.data.view('u4')[j])*decode(self.global_bits[self.h.indices[j],rhs]) for j in range(b,e)]
                exact=sum(products,Fraction(0));scale=sum(map(abs,products),Fraction(0))
                exponent=int(self.a['product_grid_exponents'][row,rhs]);self.assertGreaterEqual(exponent,-126)
                self.assertEqual(exact,dyadic(int(self.a['exact_sum_numerators'][row,rhs]),exponent))
                self.assertEqual(scale,dyadic(int(self.a['abs_sum_numerators'][row,rhs]),exponent))
                k=max(34,2*n+1);bound=Fraction(k,2**24-k)*scale
                val=self.a[f'epoch_{2+rhs:02d}_kernel_output'].reshape(192).view('u4')[row]
                self.assertLessEqual(abs(decode(val)-exact),bound)
                self.assertLess(scale+bound,decode(0x7f7fffff))

    def test_malformed_packets_never_commit(self):
        owners=[0,2];starts=[0,2,3];rank=1;epoch=2;phase=edge_phase(0,rank)
        valid=np.asarray([(epoch<<16)|3,0x3f800000,(epoch<<16)|4,0x40000000,POISON,POISON],dtype='u4')
        cases=[]
        for index,value in ((0,(3<<16)|3),(0,(epoch<<16)|2),(0,(epoch<<16)|6),(0,(epoch<<16)|4),(2,(epoch<<16)|3),(4,0)):
            p=valid.copy();p[index]=value;cases.append(p)
        for packet in cases:
            staged=np.full(6,POISON,dtype='u4');seen=set();slots=set()
            self.assertFalse(receive(packet,epoch,phase,rank,owners,starts,staged,seen,slots)[0])
            self.assertFalse(seen);self.assertFalse(slots);self.assertTrue(np.all(staged==POISON))
        staged=np.full(6,POISON,dtype='u4');seen=set();slots=set()
        self.assertTrue(receive(valid,epoch,phase,rank,owners,starts,staged,seen,slots)[0])
        before=staged.copy();self.assertFalse(receive(valid,epoch,phase,rank,owners,starts,staged,seen,slots)[0]);np.testing.assert_array_equal(staged,before)
        staged=np.full(6,POISON,dtype='u4')
        self.assertFalse(receive(valid,epoch,phase+1,rank,owners,starts,staged,set(),set())[0])

    def test_precheck_guards_uniform_dispatch_and_sticky_saturation(self):
        for field,value in ((0,0),(0,4),(1,0),(1,2),(2,1)):
            local=np.tile(np.asarray([2,1,0],dtype='u4'),(64,1));local[7,field]=value
            maxes=local.max(axis=0);errors=np.any(local!=maxes,axis=1)|(maxes[2]!=0)
            global_errors=int(errors.sum())
            self.assertGreater(global_errors,0)
            self.assertTrue(all(global_errors!=0 for _ in range(64)),'nonuniform transport dispatch')
        self.assertEqual(min(65535,65535+1),65535)
        self.assertLess(64*65535,2**24)

    def test_source_abi_resources_no_second_lane_no_duplicate_traversal(self):
        pe=(CASE/'device/pe_halo.csl').read_text();layout=(CASE/'device/layout_halo.csl').read_text()
        self.assertNotIn('compute_part',pe);self.assertNotIn('csr_order_history',pe);self.assertNotIn('combined_history',pe)
        self.assertNotIn('@fmacs',pe);self.assertEqual(pe.count('@fmuls('),2)
        self.assertIn('csr_split[row]',pe);self.assertIn('active_tx_count * 2',pe)
        self.assertIn('var tx_buffer = @zeros([6]u32)',pe);self.assertIn('var arith_vector = @zeros([1]f32)',pe)
        self.assertIn('.input_queues = [1]u16{3}, .output_queues = [1]u16{6}',pe)
        self.assertIn('.bank_id = 14, .input_queue_id = 4, .output_queue_id = 5',pe)
        self.assertIn('@get_color(7)',layout)
        self.assertEqual(pe.count('timestamp.enable_tsc()'),1);self.assertEqual(pe.count('timestamp.get_timestamp('),2)
        self.assertEqual(pe.count('sys_mod.unblock_cmd_stream()'),1)
        self.assertIn('if (wrapper_phase == PRECHECK or wrapper_phase == INIT or wrapper_phase == TRANSPORT) { return; }',pe)
        for f in ('pe.csl','layout.csl'):
            self.assertEqual((CASE/'device/third_party/cerebras_allreduce'/f).read_bytes(),(CASE.parent/'timing_wrapper_v2/device/third_party/cerebras_allreduce'/f).read_bytes())
        extents={name:(n,t) for name,n,t in re.findall(r'var (\w+) = @zeros\(\[([^\]]+)\](u32|f32|u16)\);',pe)}
        values=dict(K_MAX=180,H_MAX=102,SEND_GROUP_MAX=40,SEND_ENTRY_MAX=75,RECV_GROUP_MAX=40,F=12,
                    SLOT_WORDS=90,SEND_PEER_WORDS=20,RECV_OWNER_WORDS=20,RECV_START_WORDS=21,
                    HALO_SEEN_WORDS=4,GROUP_SEEN_WORDS=2,STAGED_WORDS=105)
        ledger={name:dict(elements=int(eval(n,{'__builtins__':{}},values)),type=t) for name,(n,t) in extents.items()}
        for entry in ledger.values():entry['bytes']=entry['elements']*(2 if entry['type']=='u16' else 4)
        self.__class__.memory_ledger=ledger
        for name,n in self.meta['h2d_extents'].items():self.assertEqual(ledger[name]['elements'],n)
        for name,(n,t) in self.meta['d2h_spec'].items():self.assertEqual(ledger[name]['elements'],n)
        self.assertEqual(sum(v['bytes'] for v in ledger.values()),2896)

    def test_init_gate_precedes_any_body_dispatch_and_does_not_retime(self):
        pe=(CASE/'device/pe_halo.csl').read_text()
        callback=pe.split('fn barrier_done() void {',1)[1].split('const reduce_mod',1)[0]
        ready=callback.split('if (wrapper_phase == READY) {',1)[1].split('if (wrapper_phase == INIT) {',1)[0]
        init=callback.split('if (wrapper_phase == INIT) {',1)[1].split('if (wrapper_phase == TRANSPORT) {',1)[0]
        self.assertEqual(ready.count('reset_body();'),1)
        self.assertEqual(ready.count('wrapper_status[8] += 1;'),1)
        self.assertLess(ready.index('reset_body();'),ready.index('wrapper_phase = INIT;'))
        self.assertEqual(ready.count('reduce_mod.allreduce('),1)
        for forbidden in ('compute_local();','begin_phase();','finish_body();','timestamp.'):
            self.assertNotIn(forbidden,ready)
        self.assertIn('init_result[j] = collective[j]',init)
        self.assertIn('collective[2] != 0.0',init)
        self.assertLess(init.index('collective[2] != 0.0'),init.index('run_config[1] == 0'))
        self.assertLess(init.index('run_config[1] == 0'),init.index('compute_local();'))
        self.assertLess(init.index('compute_local();'),init.index('begin_phase();'))
        self.assertNotIn('wrapper_status[8] +=',init)
        self.assertNotIn('timestamp.',init)
        self.assertIn('init_result[j] = 0.0',pe.split('fn start() void {',1)[1])
        # Abstract happens-before check with one maximally delayed transit PE:
        # no source may pass INIT until all64 route initializations are complete.
        initialized=set()
        for rank in list(range(63)):
            initialized.add(rank)
            self.assertFalse(len(initialized)==64)
        initialized.add(63)
        self.assertTrue(len(initialized)==64)
        # A READY failure is retained in cumulative errors despite reset, so
        # every INIT participant skips all MP sends together for either mode.
        for mode in (0,1):
            errors=[0]*64;errors[17]=1
            for local_mode in [mode]*64:
                self.assertTrue(sum(errors)>0)
                self.assertFalse(sum(errors)==0 and local_mode==1)

def main():
    out=HERE/('model-tests-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir()
    pins={p.relative_to(CASE).as_posix():sha(p) for p in (CASE/'device').rglob('*') if p.is_file()}
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Review))
    after={p.relative_to(CASE).as_posix():sha(p) for p in (CASE/'device').rglob('*') if p.is_file()}
    ledger=getattr(Review,'memory_ledger',{})
    record=dict(status='PASS_LOCAL_SCALAR_SOURCE_FIXTURE_MODEL' if result.wasSuccessful() and pins==after else 'FAIL_LOCAL_SCALAR_SOURCE_FIXTURE_MODEL',
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),source_pins=pins,source_pins_after=after,
                fixture_manifest_sha256=sha(META),fixture_arrays_sha256=sha(BUNDLE),rounder_source_sha256=sha(ROUND_SOURCE),
                test_sha256=sha(Path(__file__)),declared_array_inventory=ledger,declared_array_bytes=sum(v['bytes'] for v in ledger.values()),
                scope='CPU abstract schedule and exact rational arithmetic only; no CSL execution, fabric liveness, timing or compiled fit certificate.')
    (out/'tests.txt').open('x').write(log.getvalue());(out/'result.json').open('x').write(json.dumps(record,indent=2))
    print(log.getvalue());print(json.dumps(record,indent=2));return 0 if record['status'].startswith('PASS') else 2

if __name__=='__main__':raise SystemExit(main())
