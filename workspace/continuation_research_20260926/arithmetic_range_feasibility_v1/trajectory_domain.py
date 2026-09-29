"""Read-only saved HOST H-input magnitude check; no Hx or solver replay."""
import hashlib
import io
import json
from pathlib import Path
import time
import numpy as np

HERE=Path(__file__).resolve().parent
HOST=HERE.parent/'operator_source_v1/geometric_cold_screen_v2/all-neumaier'
PINS={
 'certificate':(HERE/'result-v1/result.json','b6bcd49bf3621b340ad6fb6b96a374bee12448ba37dcbcaf99f9dda32524dbc7'),
 'host_result':(HOST/'result.json','fc79816b9224a49b2b90e42f8d3ef3e8e4f0b0f1b52c66d3518bbcc78881f932'),
 'host_vectors':(HOST/'vectors.npz','9a527b42ae0edeaa165a558e93545c1f4e803d224c5d29fc81b592f0382f5f4f')}


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(data):return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def read(path,pin):
    need(path.is_file() and not path.is_symlink(),'Regular source evidence')
    before=path.stat();need(before.st_size<=32*1024**2,'Bounded source file')
    data=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable source read')
    need(identity(data)['sha256']==pin,'Exact pinned source evidence');return data


def scan(values,calls,minimum_bits,maximum_bits):
    need(values.dtype==np.dtype('<f4') and values.shape==(len(calls),3000),'Exact saved input FP32 shape')
    mag=values.view('<u4')&np.uint32(0x7fffffff)
    exponent=(mag>>23)&255
    need(np.all((exponent!=255)&((exponent!=0)|((mag&0x7fffff)==0))),'Every saved operand finite normal-or-zero')
    below=(mag!=0)&(mag<minimum_bits);above=mag>maximum_bits;bad=below|above
    entries=[]
    for index,call in enumerate(calls):
        nz=mag[index][mag[index]!=0];where=np.flatnonzero(bad[index])
        entries.append(dict(saved_vector_index_zero_based=index,H_call_index_one_based=call['index'],
            violating_words=int(bad[index].sum()),below_domain_words=int(below[index].sum()),
            above_domain_words=int(above[index].sum()),zero_words=int(np.count_nonzero(mag[index]==0)),
            first_bad_coordinate_zero_based=int(where[0]) if len(where) else None,
            first_bad_magnitude_bits=hex(int(mag[index,where[0]])) if len(where) else None,
            minimum_nonzero_magnitude_bits=hex(int(nz.min())) if len(nz) else None,
            maximum_magnitude_bits=hex(int(mag[index].max()))))
    nz=mag[mag!=0];where=np.argwhere(bad)
    return dict(shape=list(values.shape),words=int(values.size),all_finite_normal_or_zero=True,
        violating_words=int(bad.sum()),calls_with_violation=int(np.any(bad,axis=1).sum()),
        below_domain_words=int(below.sum()),above_domain_words=int(above.sum()),
        minimum_nonzero_magnitude_bits=hex(int(nz.min())),
        minimum_nonzero_unbiased_exponent=int(((nz>>23)&255).min())-127,
        maximum_magnitude_bits=hex(int(nz.max())),
        first_bad_indices_zero_based=where[0].tolist() if len(where) else None,
        first_bad_H_call_index_one_based=calls[int(where[0,0])]['index'] if len(where) else None,
        all_saved_inputs_inside_domain=not bool(bad.any()),per_call=entries)


def main():
    output=HERE/'trajectory-domain-v1.json';need(not output.exists(),'Fresh no-overwrite output')
    start=time.monotonic();raw={key:read(*spec) for key,spec in PINS.items()}
    cert=json.loads(raw['certificate']);host=json.loads(raw['host_result'])
    need(cert['status']=='PASS_LOCAL_PROSPECTIVE_SEPARATE_FP32_RANGE_FEASIBILITY_ONLY'
         and cert['dynamic_nonzero_min_exponent']==-28
         and cert['dynamic_maximum']==dict(numerator=str(1<<32),denominator='1')
         and cert['zero_allowed'] is True and cert['native_execution'] is False,'Exact prospective mathematical domain')
    need(host['vectors']==identity(raw['host_vectors']) and host['policy']=='all-neumaier'
         and host['status']=='ONLINE_CANDIDATE_RETURNED' and host['native_execution'] is False,'Exact retained host-only trajectory')
    calls=host['H_calls'];need(len(calls)==57,'All57 saved host H-call records')
    for index,call in enumerate(calls):
        need(call['index']==index+1 and call['purpose'] in ('krylov','checkpoint')
             and call['arm']=='neumaier' and call['completed'] is True
             and call['rows']==3000 and call['terms']==1259670,'Complete sequential host H-call record')
    result={}
    with np.load(io.BytesIO(raw['host_vectors']),allow_pickle=False) as z:
        for name,purpose,count in [('step_p','krylov',52),('checkpoint_q_after','checkpoint',5)]:
            selected=[c for c in calls if c['purpose']==purpose];need(len(selected)==count,'Exact purpose count')
            result[name]=scan(z[name],selected,np.uint32(99<<23),np.uint32(159<<23))
    for key,spec in PINS.items():need(read(*spec)==raw[key],'Preserved source stable after magnitude inspection')
    value=dict(status='PASS_LOCAL_SAVED_HOST_TRAJECTORY_DOMAIN_INSPECTION_ONLY',
        conclusion='The sufficient global domain does not cover all saved Hp inputs; all saved Hq inputs are inside.',
        source_identities={key:dict(path=str(PINS[key][0].resolve()),**identity(data)) for key,data in raw.items()},
        minimum_nonzero_exponent=-28,maximum_magnitude_exponent=32,zero_allowed=True,
        input_arrays=result,checked_H_input_vectors=57,checked_input_words=171000,
        all_saved_Hp_inputs_in_domain=result['step_p']['all_saved_inputs_inside_domain'],
        all_saved_Hq_inputs_in_domain=result['checkpoint_q_after']['all_saved_inputs_inside_domain'],
        native_execution=False,solver_replayed=False,SpMV_or_Hx_executed=False,
        actual_native_underflow_proven=False,actual_host_underflow_proven=False,
        new_executor_admitted=False,performance_claimed=False,
        limitations=['Saved host trajectory only, not the evolving native trajectory.',
          'Violation falsifies coverage of a sufficient conservative domain; it does not prove actual underflow.',
          'No certificate tightening, fallback, kernel change, numerical output or solver replay.'],
        producer=identity(Path(__file__).read_bytes()),wall_seconds=time.monotonic()-start)
    with output.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=value['status'],Hp_violating_words=result['step_p']['violating_words'],
        Hp_calls_with_violation=result['step_p']['calls_with_violation'],Hq_violating_words=result['checkpoint_q_after']['violating_words'],
        output=str(output),wall_seconds=value['wall_seconds']),indent=2))


if __name__=='__main__':main()
