import datetime as dt
from fractions import Fraction as F
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import struct
import time
R=Path(__file__).resolve().parent;W=R.parent;OLD=W/'openmm_cg_gauge_replay_20261002_v1';N=32768
s=importlib.util.spec_from_file_location('replay',OLD/'run.py');P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
G=P.G;G.ROOT=R

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,v):
    with (R/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def input_q(name):
    payload=(OLD/(name+'.bin')).read_bytes();assert len(payload)==44+N*8 and payload[:8]==b'CPRBV1\0\0'
    n,points,factor,point,low,high=struct.unpack('<IIdIdd',payload[8:44])
    assert n==128 and points==1 and factor==1.01 and point==0
    return low,high,list(struct.unpack('<32768d',payload[44:]))
def exactdot(a,b):return sum((F(x)*F(y) for x,y in zip(a,b)),F(0))
def rational(x):return {'float':float(x),'numerator':str(x.numerator),'denominator':str(x.denominator)}

def main():
    start=time.monotonic();pro=json.loads((R/'protocol.json').read_text());prior=json.loads((OLD/'RESULTS.json').read_text())
    end=dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
    assert (end-G.now()).total_seconds()>2460 and shutil.disk_usage(R).free>12*1024**3 and G.guard_free()>5*1024**3
    digest=sha(P.EXE);assert digest==json.loads((OLD/'ADMISSION.json').read_text())['existing_reader_sha256']
    write('ADMISSION.json',{'utc':G.now().isoformat(),'protocol_sha256':sha(R/'protocol.json'),'script_sha256':sha(Path(__file__)),
        'prior_replay_results_sha256':sha(OLD/'RESULTS.json'),'reader_sha256':digest,'whole_bound_seconds':2460})
    results=[]
    for fixture in pro['fixtures']:
        low,high,q=input_q(fixture+'-00-initial')
        lo,hi,p=input_q(fixture+'-02-iter-00');assert (lo,hi)==(low,high)
        grad=P.records(OLD,fixture+'-00-initial')[0]['gradient']
        grad0=P.records(OLD,fixture+'-01-zero')[0]['gradient']
        rawap=P.records(OLD,fixture+'-02-iter-00')[0]['gradient']
        ap=[x-y for x,y in zip(rawap,grad0)];projected=P.project(grad)
        assert p==[-x for x in projected]
        curvature=P.source_sum(x*y for x,y in zip(p,ap));inv=1./curvature
        numerator=0.;projected_numerator=0.
        for x,g,pg in zip(p,grad,projected):numerator-=x*g;projected_numerator-=x*pg
        original_alpha=numerator*inv;new_alpha=projected_numerator*inv
        record=next(c for c in prior['cases'] if c['fixture']==fixture)
        assert original_alpha==record['trace'][1]['alpha']
        qnew=P.neutrality([x+new_alpha*y for x,y in zip(q,p)])
        offset=P.source_sum(grad)/N
        exact_full=-exactdot(p,grad);exact_projected=-exactdot(p,projected)
        common=-F(offset)*sum(map(F,p),F(0));remainder=exact_full-exact_projected-common
        name=fixture+'-projected-alpha';path=R/(name+'.bin')
        payload=b'CPRBV1\0\0'+struct.pack('<IIdIdd',128,1,1.01,0,low,high)+struct.pack('<32768d',*qnew)
        with path.open('xb') as f:f.write(payload)
        assert sha(P.EXE)==digest
        G.run(name,[P.EXE,path],30,cwd=R)
        v=P.records(R,name)[0]
        assert v['charges_bitwise_unchanged'] and v['solver_calls']==v['integration_steps']==0 and len(v['gradient'])==N
        rms=P.true_rms(v['gradient'])
        new=fixture in ['unequal-neg','unequal-pos-gauge']
        folder=W/('openmm_gauge_factorial_20261002_v1' if new else 'openmm_official_response_challenge_20261002_v1')
        cold=P.records(folder,fixture+'-cg-cold')[1]['charges_e']
        dq=max(abs(x-y) for x,y in zip(qnew,cold))
        row={'fixture':fixture,'original_replay_qualified':record['qualifies_numerically_corresponding'],
            'original_replay_rms_over_tolerance':record['replay_rms_over_tolerance'],'original_official_rms_over_tolerance':record['official_rms_over_tolerance'],
            'original_alpha':original_alpha,'projected_alpha':new_alpha,'native_rms':rms,'native_rms_over_tolerance':rms/1e-4,
            'passes_native_residual':rms<=1e-4,'cold_charge_max_absolute_difference_e':dq,'cold_charge_gate_passed':dq<=1e-7,
            'source_order_full_numerator':numerator,'source_order_projected_numerator':projected_numerator,
            'exact_full_numerator':rational(exact_full),'exact_projected_numerator':rational(exact_projected),
            'exact_common_mode_term':rational(common),'exact_projection_rounding_remainder':rational(remainder),
            'exact_direction_sum':rational(sum(map(F,p),F(0))),
            'charge_sum_e':math.fsum(qnew),'source_q_sha256':sha(OLD/(fixture+'-00-initial.bin')),
            'new_input_sha256':sha(path),'new_gradient_sha256':sha(R/(name+'.stdout'))}
        results.append(row);print(json.dumps({k:v for k,v in row.items() if not k.startswith('exact_')}),flush=True)
        assert time.monotonic()-start<360 and sum(p.stat().st_size for p in R.rglob('*') if p.is_file())<64*1024**2
    write('RESULTS.json',{'utc':G.now().isoformat(),'cases':results,'all_native_residuals_passed':all(r['passes_native_residual'] for r in results),
        'all_cold_charge_gates_passed':all(r['cold_charge_gate_passed'] for r in results),'limits':pro['limits'],
        'prior_replay_unqualified_cases':[r['fixture'] for r in results if not r['original_replay_qualified']],
        'no_md_or_official_solver_calls':True,'seconds':time.monotonic()-start})
if __name__=='__main__':main()
