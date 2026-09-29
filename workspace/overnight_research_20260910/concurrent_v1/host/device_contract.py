"""Host-only expected metadata for the concurrent ABI; original H2D unchanged."""
import json
from pathlib import Path
import bitcut_schedule as b

HERE=Path(__file__).resolve().parent


def derive_contract(fixture):
    phases=b.schedule_for(fixture)
    history=[];arrival_sets=[]
    for owner in range(4):
        owner_history=[];owner_arrival=[]
        for epoch in range(1,4):
            epoch_arrival=[]
            for phase in phases:
                send=phase['send_peers'][owner];receive=phase['receive_peers'][owner]
                sm=sum(1<<peer for peer in send);rm=sum(1<<peer for peer in receive)
                role=1 if send else (2 if receive else 0)
                owner_history.extend([role,sm,rm,sm,rm,len(receive)])
                expected=[]
                for edge in phase['edges']:
                    if edge['destination']==owner:
                        expected.append({'source_owner':edge['source'],
                                         'padded_words':b.packet_buffer(epoch,edge,fixture).tolist()})
                epoch_arrival.append(sorted(expected,key=lambda q:q['source_owner']))
            owner_arrival.append(epoch_arrival)
        history.append(owner_history);arrival_sets.append(owner_arrival)
    return {'schema':'concurrent-tiny-device-return-contract-v1',
        'h2d_fixture_sha256':b.SOURCE_SHA,
        'no_new_h2d_arrays':True,
        'expected_phase_history':history,
        'phase_history_shape':[4,72],
        'phase_history_fields':['role','sendmask','recvmask','completed_sendmask','received_sourcemask','physical_recv_count'],
        'role_encoding':{'idle':0,'send':1,'receive':2},
        'arrival_history_shape':[4,216],
        'arrival_source_shape':[4,24],
        'arrival_order':'owner,epoch,phase,arrival<2,word<9; arrival_source omits wordaxis',
        'expected_arrival_sets':arrival_sets,
        'unused_arrival_words':b.POISON,'unused_arrival_source':0xffffffff,
        'validation':'Per(owner,epoch,phase), require exactly expected source set, one full9word padded packet per source, with no duplicate source or modified unused entries. Either ordering is valid for two expected sources.',
        'expected_source_indexed_tx_rx':'Identical to prior paired-SpMV fixture; compare source/destination indexed captures independently of arrival order.',
        'malformed_packet_boundary':'Host model rejects malformed packets. Device must additionally drain the predetermined physicalmessagecount so errors cannot skip needed traffic/collectives; actualprogress remains a runtimegate.',
        'claim':'Correctness metadata only. No measured communication speedup or novelty claim.'}


def main():
    b.require(b.sha(b.SOURCE)==b.SOURCE_SHA,'source fixture hash')
    f=json.loads(b.SOURCE.read_bytes());contract=derive_contract(f)
    path=HERE/'evidence-v1/device-contract.json'
    with path.open('x',encoding='utf8') as stream:json.dump(contract,stream,indent=2,allow_nan=False)
    manifest={'status':'PASS_HOST_DEVICE_CONTRACT','source_fixture_sha256':b.SOURCE_SHA,
              'contract_sha256':b.sha(path),'script_sha256':b.sha(Path(__file__))}
    with (HERE/'evidence-v1/device-contract-manifest.json').open('x',encoding='utf8') as stream:json.dump(manifest,stream,indent=2)
    print(json.dumps(manifest,indent=2))


if __name__=='__main__':main()
