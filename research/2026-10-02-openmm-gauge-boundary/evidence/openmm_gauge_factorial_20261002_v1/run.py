import datetime as dt
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import struct
import sys
import time
R=Path(__file__).resolve().parent;W=R.parent
spec=importlib.util.spec_from_file_location('guard_v2',W/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=R;G.END=dt.datetime.fromisoformat('2026-10-02T08:15:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):
    receipt=json.loads((R/(name+'.json')).read_text());out=R/(name+'.stdout')
    assert receipt['returncode']==0 and sha(out)==receipt['stdout']['sha256']
    return [json.loads(line) for line in out.read_text().splitlines()]
def main():
    start=time.monotonic()
    assert (G.END-G.now()).total_seconds()>4490 and shutil.disk_usage(R).free>12*1024**3 and G.guard_free()>5*1024**3
    assert (W/'openmm_water_response_20261002_v1/TERMINAL_SCOPE.json').exists()
    prior=W/'openmm_native_residual_readback_20261002_v1';exe=prior/'native-readback-v5.exe'
    complete=json.loads((prior/'COHORT_COMPLETE.json').read_text());assert sha(exe)==complete['binary_sha256']
    pro=json.loads((R/'protocol.json').read_text())
    hashes={p.name:sha(p) for p in [R/'protocol.json',R/'worker.py',R/'run.py']}
    with (R/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'hashes':hashes,'full_bound_seconds':4490,
        'existing_reader_sha256':sha(exe),'official_builder_sha256':sha(W/'openmm_official_response_challenge_20261002_v1/worker.py'),
        'independent_of_blocked_water_executables':True},f,indent=2)
    assert time.monotonic()-start<120
    jobs=[];qualifications=[];input_manifest=[]
    for fixture in pro['new_fixtures']:
        configurations=[('matrix','qualification')]+[(method,mode) for method in pro['methods'] for mode in pro['modes']]
        for method,mode in configurations:
            name=fixture['name']+'-'+method+'-'+mode
            assert sha(R/'protocol.json')==hashes['protocol.json'] and sha(exe)==complete['binary_sha256']
            G.run(name,[sys.executable,'-B',R/'worker.py',fixture['name'],method,mode],45 if method=='matrix' else 180,cwd=R)
            records=read(name);n=4 if method=='matrix' else 128;assert len(records)==(1 if n==4 else 9)
            payload=bytearray(b'CPRBV1\0\0')+struct.pack('<IId',n,len(records),1.01)
            for r in records:
                assert len(r['charges_e'])==2*n*n and all(math.isfinite(v) for v in r['charges_e']) and r['step_count']==0
                payload+=struct.pack('<Idd',r['point'],r['target_low_kj_mol_e'],r['target_high_kj_mol_e'])
                payload+=struct.pack('<'+str(2*n*n)+'d',*r['charges_e'])
            path=R/(name+'.bin')
            with path.open('xb') as f:f.write(payload)
            G.run('readback-'+name,[exe,path],40 if n==4 else 120,cwd=R)
            values=read('readback-'+name);assert len(values)==len(records)
            for a,b in zip(records,values):
                assert b['point']==a['point'] and b['n']==n and b['factor']==1.01 and len(b['gradient'])==2*n*n
                assert b['low']==a['target_low_kj_mol_e'] and b['high']==a['target_high_kj_mol_e']
                assert b['charges_bitwise_unchanged'] and b['solver_calls']==b['integration_steps']==0
                mean=math.fsum(b['gradient'])/(2*n*n);rms=math.sqrt(math.fsum((v-mean)**2 for v in b['gradient'])/(2*n*n))
                if n==4:
                    qualifications.append({'fixture':fixture['name'],'matrix_native_rms':rms,'passed':rms<=1e-7})
                    assert rms<=1e-7,'Matrix qualification failed; stop without response cases for this fixture'
            input_manifest.append({'name':name,'input_sha256':sha(path),'saved_stdout_sha256':sha(R/(name+'.stdout')),
                'readback_stdout_sha256':sha(R/('readback-'+name+'.stdout'))})
            jobs.append(name)
            assert sum(p.stat().st_size for p in R.rglob('*') if p.is_file())<512*1024**2
    with (R/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump({'rows':qualifications,'all_passed':all(q['passed'] for q in qualifications)},f,indent=2)
    with (R/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'jobs':jobs,'response_endpoints':72,
        'matrix_qualification_endpoints':2,'readbacks':74,'hashes':hashes,'inputs':input_manifest,'integration_steps':0},f,indent=2)
    print('72 RESPONSE ENDPOINTS AND 74 NATIVE READBACKS COMPLETE',flush=True)
if __name__=='__main__':main()
