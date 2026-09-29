"""Host-only paired-FP32 tagged halo fixture and saved-subscription audit.

No SDK imports, remote access, solver iterations, or physical runtime.
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
COUNTS_DIR = WORKSPACE / 'water3000_memory_feasibility_20260909/v1/counts-v1'
COUNTS_SHA = '3261b9aafa9ebde226944be935770d947f9e7a12bedf150470b9ee19064760f1'
REMOTE_EDGES = [(0,3),(1,3),(2,4),(0,9),(1,10),(2,11),(3,6),(4,7),(5,8),
                (6,9),(7,10),(8,11),(0,6),(1,7),(2,8)]
LOCAL_EDGES = [(0,1),(3,4),(6,7),(9,10)]


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def words(value):
    a = np.asarray(value)
    require(a.ndim == 1 and a.dtype.kind in 'ui', 'words must be a flat integer array')
    require(not np.any(a < 0) and not np.any(a > 0xffffffff), 'word outside u32')
    return a.astype(np.uint32, copy=False)


def pack(epoch, slots, s_bits, t_bits):
    require(type(epoch) is int and 1 <= epoch <= 65535, 'epoch outside nonwrapping u16 contract')
    slots = words(slots)
    s_bits, t_bits = words(s_bits), words(t_bits)
    require(len(slots) == len(s_bits) == len(t_bits) and len(slots)>0, 'unequal or empty payload arrays')
    require(np.all(slots <= 65535), 'slot outside u16')
    out = np.empty((len(slots),3), dtype=np.uint32)
    out[:,0] = np.uint32(epoch << 16) | slots
    out[:,1], out[:,2] = s_bits, t_bits
    return out.ravel()


class Receiver:
    """Validated transactional receive and explicit epoch-completion lifecycle."""
    def __init__(self, owner, rows, halo_columns, expected_source):
        self.owner, self.rows = int(owner), int(rows)
        self.halo_columns = np.asarray(halo_columns, dtype=np.int64)
        self.expected_source = np.asarray(expected_source, dtype=np.int64)
        require(self.rows>0 and len(self.expected_source)==len(self.halo_columns), 'bad receiver shape')
        require(len(np.unique(self.halo_columns))==len(self.halo_columns), 'duplicate expected halo')
        self.active = False
        self.last_epoch = 0

    def begin(self, epoch, owned_s, owned_t):
        require(not self.active, 'cannot reuse active receive staging')
        require(type(epoch) is int and self.last_epoch<epoch<=65535, 'nonincreasing or invalid epoch')
        a,b = words(owned_s),words(owned_t)
        require(len(a)==self.rows and len(b)==self.rows, 'owned payload shape')
        self.epoch = epoch
        self.s = np.zeros(self.rows+len(self.halo_columns), dtype=np.uint32)
        self.t = np.zeros_like(self.s)
        self.s[:self.rows],self.t[:self.rows] = a,b
        self.seen = np.zeros(len(self.halo_columns), dtype=bool)
        self.active = True

    def receive(self, source_owner, payload):
        require(self.active, 'receive outside active epoch')
        p = words(payload)
        require(len(p)>0 and len(p)%3==0, 'truncated or empty packet')
        p = p.reshape(-1,3)
        tags = p[:,0]
        require(np.all(tags>>np.uint32(16)==self.epoch), 'wrong epoch')
        slots = (tags & np.uint32(65535)).astype(np.int64)
        require(np.all((slots>=self.rows)&(slots<len(self.s))), 'slot outside halo region')
        h = slots-self.rows
        require(len(np.unique(h))==len(h) and not np.any(self.seen[h]), 'duplicate slot arrival')
        require(np.all(self.expected_source[h]==source_owner), 'slot delivered by wrong source owner')
        # Commit only after the entire message has passed checks.
        self.s[slots], self.t[slots], self.seen[h] = p[:,1],p[:,2],True

    def finish(self):
        require(self.active and np.all(self.seen), 'missing halo arrivals or inactive epoch')
        self.active = False
        self.last_epoch = self.epoch
        return self.s.copy(), self.t.copy()


class TxBuffer:
    """Model a single immutable asynchronous payload until completion."""
    def __init__(self):
        self.pending = False

    def begin(self, payload):
        require(not self.pending, 'TX buffer reuse before completion')
        p = words(payload)
        require(len(p)>0 and len(p)%3==0, 'bad TX payload size')
        self.payload = p.copy()
        self.payload.flags.writeable = False
        self.pending = True
        return self.payload

    def complete(self):
        require(self.pending, 'TX completion without pending send')
        self.pending = False


def toy_matrix():
    # Binary-representable positive weights and strict diagonal dominance imply
    # SPD for this symmetric toy only. No claim is made for the water matrix.
    edges = REMOTE_EDGES + LOCAL_EDGES
    row, col, val = [],[],[]
    diag = np.ones(12, dtype=np.float32)
    for k,(i,j) in enumerate(edges):
        weight = np.float32((1+k%4)/8)
        row.extend((i,j)); col.extend((j,i)); val.extend((weight,weight))
        diag[i] += weight; diag[j] += weight
    row.extend(range(12)); col.extend(range(12)); val.extend(diag)
    a = sparse.csr_matrix((np.asarray(val,dtype=np.float32),(row,col)), shape=(12,12))
    a.sort_indices()
    return a


def epoch_payloads(n=12):
    # Epoch one gives every global word a distinct exact integer in each RHS.
    first_s = (np.arange(n,dtype=np.float32)+1).view(np.uint32)
    first_t = (-np.arange(n,dtype=np.float32)-101).view(np.uint32)
    # Entire words travel as integer bits. The smallest arithmetic magnitude is
    # normal FP32 (~1e-20), avoiding an implicit device denormal arithmetic claim.
    second_s = np.array([0,0x80000000,0x1e3ce508,0x9e3ce508,0x60ad78ec,0xe0ad78ec,
                         0x3f800000,0xbf800000,0x40500000,0xc0500000,0x3e800000,0xbe800000],dtype=np.uint32)
    second_t = np.roll(second_s,5).copy()
    third_s = np.array([0x3f800001,0xbf800001,0x3f7fffff,0xbf7fffff,0x40490fdb,0xc0490fdb,
                        0x41200000,0xc1200000,0x358637bd,0xb58637bd,0x4b000001,0xcb000001],dtype=np.uint32)
    third_t = np.roll(third_s,7).copy()
    return [(1,first_s,first_t),(2,np.resize(second_s,n),np.resize(second_t,n)),
            (3,np.resize(third_s,n),np.resize(third_t,n))]


def build_owners(a, rows=3):
    n = a.shape[0]
    require(n%rows==0, 'nonuniform owner rows')
    owners = []
    for owner in range(n//rows):
        owned = np.arange(owner*rows,(owner+1)*rows)
        start,end = a.indptr[owned[0]],a.indptr[owned[-1]+1]
        used = np.unique(a.indices[start:end])
        halo = used[(used<owned[0])|(used>owned[-1])]
        columns = np.concatenate((owned,halo))
        remap = {int(g):i for i,g in enumerate(columns)}
        local_slots = [remap[int(g)] for g in a.indices[start:end]]
        owners.append({'owner':owner,'coordinates_xy':[owner%2,owner//2],
            'owned_columns':owned.tolist(),'halo_columns':halo.tolist(),
            'csr_rowptr':(a.indptr[owned[0]:owned[-1]+2]-start).tolist(),
            'csr_combined_slots':local_slots,
            'csr_values_fp32_bits':a.data[start:end].view(np.uint32).tolist(),
            'send_groups':[],'receive_expectations':[]})
    for dst in owners:
        halo = np.asarray(dst['halo_columns'], dtype=np.int64)
        for source in sorted(set((halo//rows).tolist())):
            mask = np.flatnonzero(halo//rows==source)
            triples = sorted((int(halo[i]%rows),int(rows+i)) for i in mask)
            group = {'destination_owner':dst['owner'], 'source_local_slots':[t[0] for t in triples],
                     'destination_combined_slots':[t[1] for t in triples]}
            owners[source]['send_groups'].append(group)
            dst['receive_expectations'].append({'source_owner':source,
                'source_local_slots':group['source_local_slots'], 'combined_slots':group['destination_combined_slots']})
    for owner in owners:
        owner['send_groups'].sort(key=lambda g:g['destination_owner'])
        packed = {'config':[len(owner['halo_columns'])],
                  'send_count':[0]*4,'send_local_slot':[65535]*12,'send_destination_slot':[65535]*12,
                  'recv_count':[0]*4,'expected_source':[0xffffffff]*12}
        for group in owner['send_groups']:
            d = group['destination_owner']; k = len(group['source_local_slots'])
            packed['send_count'][d] = k
            packed['send_local_slot'][3*d:3*d+k] = group['source_local_slots']
            packed['send_destination_slot'][3*d:3*d+k] = group['destination_combined_slots']
        for group in owner['receive_expectations']:
            packed['recv_count'][group['source_owner']] = len(group['combined_slots'])
            for slot in group['combined_slots']:
                packed['expected_source'][slot] = group['source_owner']
        owner['device_arrays'] = packed
    return owners


def row_order_spmv(owner, staged_bits):
    x = np.asarray(staged_bits,dtype=np.uint32).view(np.float32)
    values = np.asarray(owner['csr_values_fp32_bits'],dtype=np.uint32).view(np.float32)
    out = []
    for i in range(3):
        acc = np.float32(0)
        for j in range(owner['csr_rowptr'][i],owner['csr_rowptr'][i+1]):
            acc = np.float32(acc + np.float32(values[j]*x[owner['csr_combined_slots'][j]]))
        out.append(acc)
    return np.asarray(out,dtype=np.float32).view(np.uint32)


def build_fixture():
    a = toy_matrix(); owners = build_owners(a)
    fixture = {'schema':'paired-fp32-halo-toy-v1','n':12,'rows_per_owner':3,'owner_count':4,
               'owner_coordinate_rule':'owner = x + 2*y on a 2x2 rectangle',
               'packet':'flattened u32 triples: (epoch<<16)|destination_combined_slot, RHS-s bits, RHS-t bits',
               'combined_slot_rule':'owned rows first; unique remote columns sorted by global row index',
               'remote_undirected_edges':REMOTE_EDGES,'local_undirected_edges':LOCAL_EDGES,
               'matrix_nnz':int(a.nnz),'max_halo':max(len(p['halo_columns']) for p in owners),
               'max_group_entries':max(len(g['source_local_slots']) for p in owners for g in p['send_groups']),
               'device_array_order':'per-owner owned_bits: epoch-major, local-row-major, RHS [s,t]; expected_staged_bits: epoch-major, combined-slot-major, RHS [s,t], padded to12 slots with0xdeadbeef; expected_source owned/unused sentinel0xffffffff',
               'owners':owners,'epochs':[],
               'limitations':['Host arithmetic uses separate FP32 multiply and add in saved CSR column order; compiler FMA/reassociation is unqualified.',
                 'FP64 reference uses the exact stored FP32 coefficients and FP32 inputs cast to FP64.',
                 'No CG solve, solver convergence, communication timing, hardware fit or deadlock claim.',
                 'Tags validate epoch/slot/source/completeness but are not a checksum; payload corruption needs independent expected-bit comparison.',
                 'Epoch values increase without wrap; wrap/reset requires a separately qualified drained protocol.']}
    receivers = [Receiver(p['owner'],3,p['halo_columns'], np.asarray(p['halo_columns'])//3) for p in owners]
    for epoch,s,t in epoch_payloads():
        for p,r in zip(owners,receivers):
            r.begin(epoch,s[p['owned_columns']],t[p['owned_columns']])
        packets=[]
        for source in owners:
            for group in source['send_groups']:
                global_rows = 3*source['owner']+np.asarray(group['source_local_slots'])
                payload = pack(epoch,group['destination_combined_slots'],s[global_rows],t[global_rows])
                tx=TxBuffer(); immutable=tx.begin(payload)
                receivers[group['destination_owner']].receive(source['owner'],immutable)
                tx.complete()
                packets.append({'source_owner':source['owner'],'destination_owner':group['destination_owner'],
                                'words':payload.tolist()})
        e={'epoch':epoch,'global_rhs_s_bits':s.tolist(),'global_rhs_t_bits':t.tolist(),'packets':packets,'owners':[]}
        fp64_s=a.astype(np.float64)@s.view(np.float32).astype(np.float64)
        fp64_t=a.astype(np.float64)@t.view(np.float32).astype(np.float64)
        for p,r in zip(owners,receivers):
            got_s,got_t=r.finish()
            cols=p['owned_columns']+p['halo_columns']
            require(np.array_equal(got_s,s[cols]) and np.array_equal(got_t,t[cols]), 'toy bit roundtrip mismatch')
            owned=p['owned_columns']; o={'owner':p['owner'],
                'initial_owned_s_bits':s[owned].tolist(),'initial_owned_t_bits':t[owned].tolist(),
                'expected_staged_s_bits':got_s.tolist(),'expected_staged_t_bits':got_t.tolist(),
                'expected_spmv_s_fp32_bits':row_order_spmv(p,got_s).tolist(),
                'expected_spmv_t_fp32_bits':row_order_spmv(p,got_t).tolist(),
                'expected_spmv_s_fp64':fp64_s[owned].tolist(),'expected_spmv_t_fp64':fp64_t[owned].tolist()}
            e['owners'].append(o)
            p['device_arrays'].setdefault('owned_bits',[]).extend(np.column_stack((s[owned],t[owned])).ravel().tolist())
            padded=np.full((12,2),0xdeadbeef,dtype=np.uint32)
            padded[:len(cols)] = np.column_stack((got_s,got_t))
            p['device_arrays'].setdefault('expected_staged_bits',[]).extend(padded.ravel().tolist())
        fixture['epochs'].append(e)
    return fixture


def validate_saved_water():
    path=COUNTS_DIR/'counts.json'; wire=path.read_bytes()
    require(hashlib.sha256(wire).hexdigest()==COUNTS_SHA, 'saved counts hash changed')
    counts=json.loads(wire)
    require(counts['status']=='PASS_COUNTS_ONLY','saved count status')
    records=[r for r in counts['records'] if r['rows_per_owner']==3]
    require({r['ordering'] for r in records}=={'identity','atom_morton','strength_greedy'} and len(records)==3, 'exact three r3 configurations required')
    before={'counts.json':sha(path)}; summaries=[]
    for record in records:
        npz=COUNTS_DIR/record['permutation_file']; before[npz.name]=sha(npz)
        require(before[npz.name]==record['permutation_payload_sha256'],'saved mapping hash changed')
        with np.load(npz,allow_pickle=False) as z:
            arrays={key:z[key] for key in z.files}
        p=arrays['permutation_original_row']; require(np.array_equal(np.sort(p),np.arange(3000)),'water permutation cover')
        require(hashlib.sha256(np.asarray(p,dtype='<i8').tobytes()).hexdigest()==record['permutation_array_sha256'],'permutation binding')
        ho=arrays['halo_offsets_by_owner']; hc=arrays['halo_columns_permuted']; so=arrays['send_offsets_by_word']
        dst=arrays['send_destination_owner'].astype(np.int64); slots=arrays['send_destination_combined_slot'].astype(np.int64)
        require(ho.shape==(1001,) and so.shape==(3001,) and ho[0]==so[0]==0, 'water offset shapes')
        require(np.all(np.diff(ho)>=0) and np.all(np.diff(so)>=0),'water monotone offsets')
        require(ho[-1]==len(hc) and so[-1]==len(dst)==len(slots)==len(hc),'subscription conservation')
        source_word=np.repeat(np.arange(3000),np.diff(so))
        require(np.all((dst>=0)&(dst<1000)) and np.all(source_word//3!=dst), 'invalid/local water destination')
        require(np.all((slots>=3)&(slots<3+np.diff(ho)[dst])), 'water combined slot range')
        flat=ho[dst]+slots-3
        require(np.array_equal(np.bincount(flat,minlength=len(hc)),np.ones(len(hc),dtype=np.int64)), 'water duplicate or missing subscriptions')
        require(np.array_equal(hc[flat],source_word),'water wrong source word for receiver slot')
        for owner,rec in enumerate(record['per_owner']):
            halo=hc[ho[owner]:ho[owner+1]]
            require(np.all(np.diff(halo)>0) and not np.any(halo//3==owner),'water halo canonical order')
            require(len(halo)==rec['halo_inputs'],'water saved halo count')
            require(so[3*owner+3]-so[3*owner]==rec['outbound_deliveries'],'water saved send count')
        delivered=0
        for epoch,s,t in epoch_payloads(3000):
            # Original-row tagged patterns become owner-local input values under
            # the saved permutation. Subscription lists address permuted rows.
            s,t=s[p],t[p]
            packet=pack(epoch,slots,s[source_word],t[source_word]).reshape(-1,3)
            require(np.all(packet[:,0]>>16==epoch),'water epoch encoding')
            decoded=(packet[:,0]&65535).astype(np.int64)
            destination_flat=ho[dst]+decoded-3
            got_s=np.empty(len(hc),dtype=np.uint32);got_t=np.empty_like(got_s)
            got_s[destination_flat],got_t[destination_flat]=packet[:,1],packet[:,2]
            require(np.array_equal(got_s,s[hc]) and np.array_equal(got_t,t[hc]),'water FP32 bit roundtrip')
            delivered+=len(hc)
        summaries.append({'name':record['name'],'status':'PASS_SAVED_SUBSCRIPTION_BIT_ROUNDTRIP',
            'owners':1000,'halo_pairs_per_epoch':len(hc),'epochs':3,'paired_deliveries_checked':delivered,
            'fp32_words_checked':2*delivered,'npz_sha256':before[npz.name],
            'scope':'Saved mapping only; no new matrix count, SpMV, CG, source runtime or device execution.'})
    after={name:sha(COUNTS_DIR/name) for name in before}
    require(before==after,'saved input mutation')
    return {'status':'PASS_THREE_SAVED_R3_MAPPINGS','inputs_before':before,'inputs_after':after,
            'input_hashes_unchanged':True,'records':summaries,
            'source_qualification_binding':counts['inputs']}


def main():
    output=HERE/'evidence-v1';output.mkdir(exist_ok=False)
    result={'schema':'host-halo-protocol-evidence-v1','status':'FAIL','script_sha256':sha(Path(__file__))}
    try:
        fixture=build_fixture()
        with (output/'toy-fixture.json').open('x',encoding='utf8') as f:
            json.dump(fixture,f,indent=2,allow_nan=False)
        result['toy_fixture_sha256']=sha(output/'toy-fixture.json')
        result['toy']={'epochs':3,'owners':4,'matrix_nnz':fixture['matrix_nnz'],
                       'max_halo':fixture['max_halo'],'max_group_entries':fixture['max_group_entries'],
                       'paired_packets':sum(len(e['packets']) for e in fixture['epochs'])}
        result['water_saved_subscriptions']=validate_saved_water()
        result['status']='PASS_HOST_PROTOCOL_AND_SAVED_SUBSCRIPTIONS'
    except Exception as exc:
        result['error']=f'{type(exc).__name__}: {exc}'
    with (output/'result.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','toy','error')},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':
    raise SystemExit(main())
