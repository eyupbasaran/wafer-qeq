"""Host-only LSB directed-bitcut schedule and strict any-order receive model."""
from pathlib import Path
import hashlib
import itertools
import json
import numpy as np

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'halo_transport_prototype_20260909/paired_spmv_v1/host/evidence-v1/spmv-fixture.json'
SOURCE_SHA='88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db'
COUNTS_DIR=WORKSPACE/'water3000_memory_feasibility_20260909/v1/counts-v1'
COUNTS_SHA='3261b9aafa9ebde226944be935770d947f9e7a12bedf150470b9ee19064760f1'
POISON=0xdeadbeef


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value,message):
    if not value:raise ValueError(message)


def phase_of(source,destination):
    require(type(source)is int and type(destination)is int and min(source,destination)>=0 and source!=destination,'invalid directed peer edge')
    difference=source^destination
    bit=(difference & -difference).bit_length()-1
    return 2*bit+((source>>bit)&1)


def schedule_for(fixture):
    n=fixture['owner_count'];count=2*(n-1).bit_length();phases=[[] for _ in range(count)]
    for owner in fixture['owners']:
        source=owner['owner']
        for group in owner['send_groups']:
            destination=group['destination_owner']
            phases[phase_of(source,destination)].append({'source':source,'destination':destination,
                'entry_count':len(group['source_local_slots']),
                'source_local_slots':group['source_local_slots'],
                'destination_combined_slots':group['destination_combined_slots']})
    result=[]
    for phase,edges in enumerate(phases):
        send=[[] for _ in range(n)];receive=[[] for _ in range(n)]
        for edge in edges:send[edge['source']].append(edge['destination']);receive[edge['destination']].append(edge['source'])
        require(all(not(a and b) for a,b in zip(send,receive)),'source/sink overlap')
        result.append({'phase':phase,'bit':phase//2,'source_bit':phase%2,
            'edges':sorted(edges,key=lambda e:(e['source'],e['destination'])),
            'send_peers':[sorted(p) for p in send],'receive_peers':[sorted(p) for p in receive],
            'source_owners':[i for i,p in enumerate(send) if p],
            'sink_owners':[i for i,p in enumerate(receive) if p],
            'maximum_per_owner_batch_count':max(map(len,send+receive),default=0),
            'batch_count':len(edges),'paired_entries':sum(e['entry_count'] for e in edges)})
    return result


class AnyOrderReceiver:
    """Fixed9word buffer; identify sender from first validated destination slot.

    No separate untrusted source-id header or actual-payload-length field exists.
    Expected per-source count plus poisoned tail validate the declared message.
    """
    def __init__(self,owner,epoch,phase,fixture):
        self.owner=owner;self.epoch=epoch;self.phase=phase
        local=fixture['owners'][owner];self.halo=local['halo_columns'];self.counts=local['device_arrays']['recv_count']
        self.expected_source=local['device_arrays']['expected_source']
        self.required={source for source,c in enumerate(self.counts) if c and phase_of(source,owner)==phase}
        self.source_seen=set();self.slot_seen=set();self.received={}

    def receive(self,buffer):
        buf=np.asarray(buffer)
        require(buf.shape==(9,) and buf.dtype==np.uint32,'receive buffer must be9u32')
        tag=int(buf[0]);slot=tag&65535
        require(tag>>16==self.epoch,'first tag epoch')
        require(3<=slot<3+len(self.halo),'first tag slot')
        source=self.expected_source[slot]
        require(source in self.required,'sender not expected in this phase')
        require(source not in self.source_seen,'duplicate source batch')
        count=self.counts[source];require(1<=count<=3,'expected source count invalid')
        require(np.all(buf[3*count:]==POISON),'changed receive tail')
        staged={}
        for entry in range(count):
            tag=int(buf[3*entry]);target=tag&65535
            require(tag>>16==self.epoch,'entry epoch')
            require(3<=target<3+len(self.halo),'entry slot')
            require(self.expected_source[target]==source,'mixed-source tags')
            require(target not in staged and target not in self.slot_seen,'duplicate destination slot')
            staged[target]=(int(buf[3*entry+1]),int(buf[3*entry+2]))
        # Full message validation precedes mutation in this host model.
        self.source_seen.add(source);self.slot_seen.update(staged);self.received.update(staged)
        return source

    def finish(self):
        require(self.source_seen==self.required,'missing source batches')
        require(len(self.slot_seen)==sum(self.counts[s] for s in self.required),'missing halo slots')
        return self.received


def packet_buffer(epoch,edge,fixture):
    bits=fixture['epochs'][epoch-1];source=edge['source']
    buffer=np.full(9,POISON,dtype=np.uint32)
    for i,(local,slot) in enumerate(zip(edge['source_local_slots'],edge['destination_combined_slots'])):
        g=source*3+local
        buffer[3*i:3*i+3]=[(epoch<<16)|slot,bits['global_rhs_s_bits'][g],bits['global_rhs_t_bits'][g]]
    return buffer


def validate_all_toy_arrival_orders(fixture,phases):
    checked=0;received_batches=0
    # Each receiver's complete local permutations suffice: no sender is also a
    # receiver in one phase, so packet order across different receivers cannot
    # change parser state or ownership in this host model. Fabric progress is
    # expressly not proved by enumerating the receive parser states.
    for epoch in range(1,4):
        for phase in phases:
            for owner in range(4):
                incoming=[e for e in phase['edges'] if e['destination']==owner]
                for order in itertools.permutations(incoming):
                    receiver=AnyOrderReceiver(owner,epoch,phase['phase'],fixture)
                    for edge in order:
                        receiver.receive(packet_buffer(epoch,edge,fixture));received_batches+=1
                    got=receiver.finish()
                    for slot,values in got.items():
                        g=fixture['owners'][owner]['halo_columns'][slot-3]
                        want=tuple(fixture['epochs'][epoch-1][key][g] for key in ('global_rhs_s_bits','global_rhs_t_bits'))
                        require(values==want,'any-order gathered bits')
                    checked+=1
    return {'receiver_order_cases':checked,'batches_in_parser_cases':received_batches,
            'claim':'Every receiver-local arrival permutation tested for3epochs; not a network progress or cycle bound.'}


def build_fixture():
    require(sha(SOURCE)==SOURCE_SHA,'source paired-SpMV fixture hash')
    fixture=json.loads(SOURCE.read_bytes());phases=schedule_for(fixture)
    schedule={'schema':'least-significant-differing-bit-directed-cuts-v1',
        'phase_rule':'phase=2*ctz(source XOR destination)+((source>>ctz)&1)',
        'phases':phases,'phase_count':len(phases),
        'same_owner_rule':'Local values do not travel; source==destination is excluded.',
        'source_role':'Chain nonempty destination batches in increasing destination-owner order; keep TX buffer immutable until completion.',
        'sink_role':'Receive exactly the expected number of source batches, in any order. First validated slot identifies source through expected_source; validate entire expected source batch and poisoned tail.',
        'completion':'Every owner joins one global barrier after local phase work; idle owners participate. Receives remain serviceable only on sink owners; no owner sends and receives in one phase.',
        'source_bitmap':'Toy receiver requires one distinct-source bitmap per phase; clear only after phase barrier. New packets from a previously seen source are rejected.',
        'concurrency_limit':'Endpoint source/sink separation avoids local send-while-blocked-on-header cycles. It does not independently establish fabric-routing progress, congestion or speed.',
        'comparison':{'old_source_phases':4,'new_bitcut_phases':len(phases),
            'old_serialized_peer_batches':sum(p['batch_count'] for p in phases),
            'sum_phase_max_endpoint_batch_load':sum(p['maximum_per_owner_batch_count'] for p in phases),
            'interpretation':'Endpoint-load lower bound only, in unit-batch work. Samefourbarriers; no measuredtiming or guaranteed10/6speedup.'},
        'host_arrival_order_validation':validate_all_toy_arrival_orders(fixture,phases)}
    schedule['expected_phase_source_masks']=[[sum(1<<s for s in p['receive_peers'][owner]) for p in phases]*3 for owner in range(4)]
    schedule['expected_phase_batch_counts']=[[len(p['receive_peers'][owner]) for p in phases]*3 for owner in range(4)]
    schedule['expected_barrier_history']=[[[4,4*(e*len(phases)+p+1),0] for e in range(3) for p in range(len(phases))]]*4
    fixture['concurrency_source_fixture_sha256']=SOURCE_SHA
    fixture['communication_schedule']=schedule
    return fixture


def water_loads():
    wire=(COUNTS_DIR/'counts.json').read_bytes();require(hashlib.sha256(wire).hexdigest()==COUNTS_SHA,'frozen water count identity')
    counts=json.loads(wire);result=[];hashes={'counts.json':COUNTS_SHA}
    records=[r for r in counts['records'] if r['rows_per_owner']==3]
    require(len(records)==3,'three savedr3maps')
    for record in records:
        path=COUNTS_DIR/record['permutation_file'];hashes[path.name]=sha(path)
        require(hashes[path.name]==record['permutation_payload_sha256'],'water mapping archive identity')
        with np.load(path,allow_pickle=False) as z:
            offsets=z['send_offsets_by_word'];dest=z['send_destination_owner'].astype(np.int64)
        P=1000;source=np.repeat(np.arange(3000)//3,np.diff(offsets))
        keys,entries=np.unique(source*P+dest,return_counts=True)
        s=keys//P;d=keys%P
        require(np.all(s!=d) and np.all((entries>=1)&(entries<=3)),'invalid water batch')
        phase=np.asarray([phase_of(int(a),int(b)) for a,b in zip(s,d)],dtype=np.int64)
        number=2*(P-1).bit_length()
        sb=np.bincount(phase*P+s,minlength=number*P).reshape(number,P)
        rb=np.bincount(phase*P+d,minlength=number*P).reshape(number,P)
        sw=np.bincount(phase*P+s,weights=1+3*entries,minlength=number*P).reshape(number,P).astype(np.int64)
        rw=np.bincount(phase*P+d,weights=1+3*entries,minlength=number*P).reshape(number,P).astype(np.int64)
        require(not np.any((sb>0)&(rb>0)),'water source/sink conflict')
        phases=[]
        for q in range(number):
            load=np.maximum(sb[q],rb[q]);words=np.maximum(sw[q],rw[q]);active=np.flatnonzero(load)
            phases.append({'phase':q,'peer_batches':int(sb[q].sum()),
                'source_owners':int(np.count_nonzero(sb[q])),'sink_owners':int(np.count_nonzero(rb[q])),
                'max_sender_batches':int(sb[q].max()),'max_receiver_batches':int(rb[q].max()),
                'max_endpoint_batches':int(load.max()),'owners_at_max_endpoint_batches':np.flatnonzero(load==load.max()).tolist(),
                'mean_active_endpoint_batches':float(load[active].mean()) if len(active) else 0,
                'max_endpoint_fabric_words_including_one_header_per_batch':int(words.max()),
                'paired_scalar_entries':int(entries[phase==q].sum())})
        require(sum(p['paired_scalar_entries'] for p in phases)==record['global']['total_halo_inputs'],'water subscription conservation')
        result.append({'name':record['name'],'owners':P,'rows_per_owner':3,'bitcut_phases':number,
            'source_serialized_phases':P,'directed_peer_batches':int(len(keys)),
            'source_serialized_batch_work':int(len(keys)),
            'sum_bitcut_phase_max_endpoint_batch_load':sum(p['max_endpoint_batches'] for p in phases),
            'sum_bitcut_phase_max_endpoint_fabric_word_load':sum(p['max_endpoint_fabric_words_including_one_header_per_batch'] for p in phases),
            'max_sender_batches_in_any_phase':int(sb.max()),'max_receiver_batches_in_any_phase':int(rb.max()),
            'phases':phases,
            'limitations':'Offline savedsubscriptions only. Unitbatch/wordwork lowerbounds omit routes, congestion, collectivecost, recvinit cost, final numerical work and programstorage. No water device run or performance estimate.'})
    after={name:sha(COUNTS_DIR/name) for name in hashes};require(after==hashes,'water inputs changed')
    return {'status':'PASS_OFFLINE_PHASE_LOAD_COUNTS','inputs_before':hashes,'inputs_after':after,'records':result}


def main():
    out=HERE/'evidence-v1';out.mkdir(exist_ok=False)
    result={'status':'FAIL','generator_sha256':sha(Path(__file__)),'source_fixture_sha256':SOURCE_SHA}
    try:
        fixture=build_fixture();path=out/'concurrent-fixture.json'
        with path.open('x',encoding='utf8') as f:json.dump(fixture,f,indent=2,allow_nan=False)
        result['fixture_sha256']=sha(path);result['fixture_bytes']=path.stat().st_size
        result['toy_comparison']=fixture['communication_schedule']['comparison']
        result['arrival_order_cases']=fixture['communication_schedule']['host_arrival_order_validation']
        result['water_phase_loads']=water_loads()
        require(sha(SOURCE)==SOURCE_SHA,'source fixture changed')
        result['status']='PASS_HOST_BITCUT_SCHEDULE'
    except Exception as error:result['error']=f'{type(error).__name__}: {error}'
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','fixture_sha256','toy_comparison','arrival_order_cases','error')},indent=2))
    return 0 if result['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
