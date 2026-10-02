"""Bounded source-order CG diagnostic, using an existing native derivative reader."""
import datetime as dt
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import struct
import time

R=Path(__file__).resolve().parent;W=R.parent;N=32768;TAU=1e-4
s=importlib.util.spec_from_file_location('guard_v2',W/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
G.ROOT=R;G.END=dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
EXE=W/'openmm_native_residual_readback_20261002_v1/native-readback-v5.exe'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    with (R/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
def records(folder,name):
    receipt=json.loads((folder/(name+'.json')).read_text());p=folder/(name+'.stdout')
    assert receipt['returncode']==0 and receipt['stdout']['sha256']==sha(p)
    return [json.loads(line) for line in p.read_text().splitlines()]
def source_sum(x):
    total=0.
    for value in x:total+=value
    return total
def project(x):
    offset=source_sum(x)/N
    return [v-offset for v in x]
def norm2(x):return source_sum(v*v for v in x)
def true_rms(x):
    offset=math.fsum(x)/N
    return math.sqrt(math.fsum((v-offset)**2 for v in x)/N)
def neutrality(q):
    offset=0.
    for value in q:offset-=value
    offset/=N
    return [v+offset for v in q]

class Evaluator:
    def __init__(self,fixture,low,high,digest):
        self.fixture=fixture;self.low=low;self.high=high;self.digest=digest;self.calls=0
    def __call__(self,q,role):
        assert self.calls<19 and len(q)==N and all(math.isfinite(v) for v in q)
        name=f'{self.fixture}-{self.calls:02d}-{role}';self.calls+=1
        path=R/(name+'.bin')
        payload=b'CPRBV1\0\0'+struct.pack('<IIdIdd',128,1,1.01,0,self.low,self.high)+struct.pack('<32768d',*q)
        with path.open('xb') as f:f.write(payload)
        assert sha(EXE)==self.digest
        G.run(name,[EXE,path],30,cwd=R)
        rows=records(R,name);assert len(rows)==1
        v=rows[0]
        assert v['n']==128 and v['factor']==1.01 and v['low']==self.low and v['high']==self.high
        assert v['charges_bitwise_unchanged'] and v['solver_calls']==v['integration_steps']==0
        assert len(v['gradient'])==N and all(math.isfinite(x) for x in v['gradient'])
        assert sum(p.stat().st_size for p in R.rglob('*') if p.is_file())<512*1024**2
        return v['gradient']

def replay(fixture,qstart,target,evaluate):
    q=neutrality(qstart)
    grad=evaluate(q,'initial');proj=project(grad)
    error_target=TAU*TAU*N
    trace=[{'phase':'initial','projected_recursive_rms':math.sqrt(norm2(proj)/N),'true_rms':true_rms(grad),'charge_sum':math.fsum(q)}]
    reason='initial_residual' if norm2(proj)<=error_target else None
    if reason is None:
        grad0=evaluate([0.]*N,'zero')
        expected=[-target['target_low_kj_mol_e']]*(N//2)+[-target['target_high_kj_mol_e']]*(N//2)
        assert grad0==expected,'Native zero-gradient baseline is not the exact negative targets'
        qstep=[-v for v in proj]
        for iteration in range(16):
            gs=evaluate(qstep,f'iter-{iteration:02d}')
            gs=[v-z for v,z in zip(gs,grad0)]
            ap_norm2=norm2(gs)
            row={'iteration':iteration,'ap_rms':math.sqrt(ap_norm2/N),'recursive_projected_rms_before':math.sqrt(norm2(project(grad))/N)}
            if ap_norm2<=error_target:
                row['exit']='small_Ap_success';trace.append(row);reason='small_Ap_success';break
            curvature=source_sum(p*a for p,a in zip(qstep,gs))
            if curvature==0 or not math.isfinite(curvature):
                row['diagnostic_abort']='nonfinite_or_zero_curvature';trace.append(row);reason='diagnostic_abort';break
            param_scale=1./curvature
            alpha=0.
            for p,g in zip(qstep,grad):alpha-=p*g
            alpha*=param_scale
            if not math.isfinite(alpha):
                row['diagnostic_abort']='nonfinite_alpha';trace.append(row);reason='diagnostic_abort';break
            q=neutrality([x+alpha*p for x,p in zip(q,qstep)])
            # The pinned source recomputes only at iterations 32,64,...; cap is 16.
            grad=[g+alpha*a for g,a in zip(grad,gs)]
            proj=project(grad);error=norm2(proj)
            row.update(alpha=alpha,curvature=curvature,recursive_projected_rms_after=math.sqrt(error/N),charge_sum=math.fsum(q))
            if error<=error_target:
                row['exit']='recursive_residual_success';trace.append(row);reason='recursive_residual_success';break
            beta=source_sum(p*a for p,a in zip(proj,gs))*param_scale
            qstep=project([beta*p-g for p,g in zip(qstep,proj)])
            row['beta']=beta;trace.append(row)
        if reason is None:reason='diagnostic_iteration_cap'
    final_grad=evaluate(q,'final')
    return q,final_grad,trace,reason

def main():
    start=time.monotonic();pro=json.loads((R/'protocol.json').read_text())
    end=dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
    assert (end-G.now()).total_seconds()>4590 and shutil.disk_usage(R).free>12*1024**3 and G.guard_free()>5*1024**3
    assert json.loads((W/'openmm_gauge_factorial_20261002_v1/RESULTS.json').read_text())['all_cold_controls_passed']
    digest=sha(EXE)
    assert digest==json.loads((W/'openmm_native_residual_readback_20261002_v1/COHORT_COMPLETE.json').read_text())['binary_sha256']
    write('ADMISSION.json',{'utc':G.now().isoformat(),'protocol_sha256':sha(R/'protocol.json'),'script_sha256':sha(Path(__file__)),
        'existing_reader_sha256':digest,'whole_bound_seconds':4590,'no_new_native_compilation':True})
    assert time.monotonic()-start<120
    results=[]
    for fixture in pro['fixtures']:
        new=fixture in ['unequal-neg','unequal-pos-gauge']
        folder=W/('openmm_gauge_factorial_20261002_v1' if new else 'openmm_official_response_challenge_20261002_v1')
        name=fixture+'-cg-warm';old=records(folder,name);a,b=old[0],old[1]
        assert a['point']==0 and b['point']==1 and a['width_factor']==b['width_factor']==1.01
        if new:gradfolder=folder;gradname='readback-'+name
        else:
            gradfolder=W/'openmm_native_residual_readback_20261002_v1';gradname='official-'+name
            if fixture=='unequal-neg-gauge':gradname+='-readback-recovery-v1'
        official_gradient=records(gradfolder,gradname)[1]['gradient']
        ev=Evaluator(fixture,b['target_low_kj_mol_e'],b['target_high_kj_mol_e'],digest)
        q,gradient,trace,reason=replay(fixture,a['charges_e'],b,ev)
        dq=max(abs(x-y) for x,y in zip(q,b['charges_e']))
        native=true_rms(gradient);official=true_rms(official_gradient)
        qualified=dq<=1e-10 and abs(native-official)<=1e-8
        result={'fixture':fixture,'point':1,'exit':reason,'readbacks':ev.calls,'replay_native_rms':native,'official_native_rms':official,
            'replay_rms_over_tolerance':native/TAU,'official_rms_over_tolerance':official/TAU,
            'max_abs_charge_difference_e':dq,'charge_words_equal':struct.pack('<32768d',*q)==struct.pack('<32768d',*b['charges_e']),
            'qualifies_numerically_corresponding':qualified,'trace':trace,'charges_e':q,
            'raw_source_sha256':sha(folder/(name+'.stdout')),'raw_official_gradient_sha256':sha(gradfolder/(gradname+'.stdout'))}
        write(fixture+'-RESULT.json',result);results.append({k:v for k,v in result.items() if k!='charges_e'})
        print(json.dumps({k:v for k,v in results[-1].items() if k not in ['trace','raw_source_sha256','raw_official_gradient_sha256']}),flush=True)
    write('RESULTS.json',{'utc':G.now().isoformat(),'cases':results,'all_numerically_corresponding':all(r['qualifies_numerically_corresponding'] for r in results),
        'all_charge_words_equal':all(r['charge_words_equal'] for r in results),'seconds':time.monotonic()-start,
        'integration_steps':0,'official_solver_calls':0,'limits':pro['limits']})
if __name__=='__main__':main()
