"""Finite saved-topology schedule compiler. No numerical or remote execution."""
import hashlib
import json
from pathlib import Path
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
TOPO=ROOT/'fsai_cho_feasibility_20260929_v1/native_feasibility/topology-capture-v1/stdout.txt'
PIN='3b6f7041ecda81091ed229b0f3f5db69c44211cad178c06202772237be68d81f'
P=35
WIDTH=5

def need(ok,msg):
    if not ok:raise ValueError(msg)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2);f.write('\n')

def box(edge):
    s,d=edge;xs=sorted((s%WIDTH,d%WIDTH));ys=sorted((s//WIDTH,d//WIDTH))
    return {(x,y) for x in range(xs[0],xs[1]+1) for y in range(ys[0],ys[1]+1)}

def batches(edges,mode):
    groups=[];occupied=[]
    for edge in sorted(edges):
        footprint=set(edge) if mode=='endpoint' else box(edge)
        target=None
        if mode!='serial':
            target=next((i for i,used in enumerate(occupied) if not footprint&used),None)
        if target is None:target=len(groups);groups.append([]);occupied.append(set())
        groups[target].append(list(edge));occupied[target].update(footprint)
    return groups

def roles(groups):
    # Low 6 bits peer (63 for idle); next 2 bits role:0 idle,1 G-send,2 G-receive.
    rows=[[63]*len(groups) for _ in range(P)]
    for phase,group in enumerate(groups):
        for source,dest in group:
            need(rows[source][phase]==rows[dest][phase]==63,'No double local role')
            rows[source][phase]=(1<<6)|dest
            rows[dest][phase]=(2<<6)|source
    return rows

def main():
    start=time.monotonic()
    need(TOPO.stat().st_size<512*1024 and sha(TOPO)==PIN,'Exact E2 topology')
    t=json.loads(TOPO.read_bytes())
    need((t['n'],t['width'],t['height'],t['rows_per_owner'])==(105,5,7,3),'Geometry')
    g=[(v['source'],v['destination']) for v in t['G']['directed_pair_serial_proposal']]
    gt={(v['source'],v['destination']) for v in t['GT']['directed_pair_serial_proposal']}
    need(len(g)==len(set(g))==220 and gt=={(d,s) for s,d in g},'Reverse pair census')
    degree=[sum(o in e for e in g) for o in range(P)]
    schedules={};summaries={}
    for mode in ('serial','endpoint','rectangle'):
        groups=batches(g,mode);table=roles(groups);k=len(groups)
        schedules[mode]=dict(G_phases=groups,GT_phases=[[[d,s] for s,d in group] for group in groups],
            per_owner_G_role_peer_u16=table,phase_expected_pairs_u16=[len(x) for x in groups],
            GT_rule='Same peer/phase; invert send and receive roles; idle unchanged')
        # Full 105-entry dense gather cache removes any sparse global-ID lookup.
        # Includes fixed proposed buffers only, never compiler/code/stack proof.
        perowner=[]
        for owner in range(P):
            csr=t['hypothetical_layout_by_owner'][owner]['combined_csr_payload_bytes']
            data=dict(owner=owner,CSR_bytes=csr,gather_cache_bytes=420,middle_and_w_bytes=24,
                immutable_input_snapshot_bytes=12,tx_rx_packet_bytes=40,seen_and_expected_masks_bytes=24,
                packed_schedule_and_census_bytes=4*k,phase_readback_two_actions_bytes=24*k,
                status_and_scalar_bytes=96,input_output_witness_bytes=24)
            data['proposed_packed_total_bytes']=sum(v for name,v in data.items() if name!='owner')
            perowner.append(data)
        summaries[mode]=dict(phases_per_product=k,phases_per_G_GT_pair=2*k,
            largest_batch=max(map(len,groups)),messages_per_product=len(g),
            application_packet_words=5,SDK_header_words=1,
            application_bytes_per_product=220*5*4,header_plus_application_bytes_per_product=220*6*4,
            role_peer_table_bytes_per_PE=2*k,census_table_bytes_per_PE=2*k,
            maximum_proposed_packed_data_bytes=max(x['proposed_packed_total_bytes'] for x in perowner),
            per_owner_data_model=perowner,cycles=None,native_safety_proven=False)
    sources=[TOPO,
      ROOT/'halo_transport_prototype_20260909/v1/compiler-inspection-v1/001-message_passing.csl',
      ROOT/'halo_transport_prototype_20260909/v1/compiler-inspection-v1/002-internal.csl',
      ROOT/'halo_transport_prototype_20260909/v1/compiler-inspection-v1/inventory.json']
    parent=ROOT/'continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1/source'
    sources += [parent/x for x in ('kernel.csl','layout.csl','protocol.csl','third_party/cerebras_allreduce/pe.csl')]
    sources += [HERE/'PLAN.md',HERE/'schedule.py',HERE/'protocol_model.py',HERE/'test_design.py']
    save(HERE/'SOURCE_BINDINGS.json',dict(files={p.relative_to(ROOT).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size) for p in sources},
        SDK='Preserved rel-sdk-2.10.0/202604012315-1813-1394a6ea; current VM not observed'))
    save(HERE/'SCHEDULES.json',dict(input_sha256=PIN,variants=schedules))
    save(HERE/'SCHEDULE_SUMMARY.json',dict(status='STATIC_SCHEDULE_MODEL_ONLY',
        topology_sha256=PIN,endpoint_degree_lower_bound=max(degree),endpoint_degrees=degree,
        variants=summaries,scope='No solver, factor arithmetic, native implementation, compiler or fabric simulation',
        runtime_prediction=None,wall_seconds=time.monotonic()-start))
    need(time.monotonic()-start<20,'20s local internal bound')
    print(json.dumps({name:{key:value for key,value in row.items() if key!='per_owner_data_model'} for name,row in summaries.items()}))

if __name__=='__main__':main()
