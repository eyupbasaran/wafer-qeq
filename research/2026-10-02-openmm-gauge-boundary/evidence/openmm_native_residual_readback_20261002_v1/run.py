"""Bounded post-solve native derivative readback; never calls a charge solver."""
import datetime as dt
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import struct
import time

ROOT=Path(__file__).resolve().parent;W=ROOT.parent
BUILD=W/'openmm_reference_repair_20261002_v1';SOURCE=BUILD/'source-pristine'
spec=importlib.util.spec_from_file_location('bounded_guard',W/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.TC=ROOT/'compiler-cache';G.END=dt.datetime.fromisoformat('2026-10-02T08:30:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load_rows(folder,name):
    p=folder/(name+'.stdout');r=json.loads((folder/(name+'.json')).read_text())
    assert r['returncode']==0 and sha(p)==r['stdout']['sha256']
    return [json.loads(line) for line in p.read_text().splitlines()]
def save_input(name,rows,n,factor,source):
    data=bytearray(b'CPRBV1\0\0'+struct.pack('<IId',n,len(rows),factor));points=[]
    for point,row in enumerate(rows):
        q=row['charges_e'];assert len(q)==2*n*n and row.get('step_count',0)==0
        u=row.get('half_potential_kj_mol_e',0.)
        low=row.get('target_low_kj_mol_e',-u);high=row.get('target_high_kj_mol_e',u)
        words=struct.pack('<'+str(len(q))+'d',*q)
        data+=struct.pack('<Idd',point,low,high)+words
        points.append({'point':point,'target_low':low,'target_high':high,'q_sum_e':math.fsum(q),'q_words_sha256':hashlib.sha256(words).hexdigest(),
                       'kind':row.get('readback_kind','saved_endpoint')})
    path=ROOT/(name+'.bin')
    with path.open('xb') as f:f.write(data)
    return {'name':name,'n':n,'factor':factor,'points':points,'source':source,'input_sha256':sha(path)}
def main():
    started=time.monotonic()
    assert (W/'openmm_upstream_static_regression_20261002_v1/COHORT_COMPLETE.json').exists(),'No overlapping native cohorts'
    assert (G.END-G.now()).total_seconds()>6360
    assert G.guard_free()>5*1024**3 and shutil.disk_usage(ROOT).free>16*1024**3
    protocol=json.loads((ROOT/'protocol.json').read_text())
    assert json.loads((BUILD/'RESULTS.json').read_text())['all_passed']
    hashes={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'readback.cpp',ROOT/'run.py']}
    source_cpp=SOURCE/protocol['source_file'];source_header=SOURCE/'platforms/reference/include/ReferenceConstantPotential.h'
    header=source_header.read_text();old='class ReferenceConstantPotential {\n';new=old+'    friend struct StaticResidualReadback;\n'
    assert header.count(old)==1
    bridge=ROOT/'include';bridge.mkdir(exist_ok=False)
    derived=bridge/source_header.name
    with derived.open('x',encoding='utf-8',newline='\n') as f:f.write(header.replace(old,new))
    assert derived.read_text().replace(new,old)==header
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'bound_seconds':6360,'hashes':hashes,
        'unchanged_source_cpp_sha256':sha(source_cpp),'original_header_sha256':sha(source_header),'test_friend_header_sha256':sha(derived),
        'access_change':'One friend declaration only; no function-body edits'},f,indent=2)
    official=W/'openmm_official_response_challenge_20261002_v1';old_study=W/'openmm_static_response_20261002_v1'
    items=[]
    for fixture in json.loads((official/'protocol.json').read_text())['fixtures']:
        name=fixture['name']+'-matrix';row=load_rows(official,name)[0];row['readback_kind']='matrix_qualification'
        zeros=[]
        for gauge in [0.,10*96.48533212331002]:
            zeros.append({'charges_e':[0.]*32,'target_low_kj_mol_e':gauge-2e-4,'target_high_kj_mol_e':gauge+2e-4,'readback_kind':'exact_zero'})
        items.append(save_input('qualification-'+fixture['name'],[row]+zeros,4,fixture['width_factor'],
            {'folder':official.name,'name':name,'stdout_sha256':sha(official/(name+'.stdout'))}))
    for name in json.loads((old_study/'COHORT_COMPLETE.json').read_text())['jobs']:
        rows=load_rows(old_study,name)
        items.append(save_input('native-'+name,rows,rows[0]['n'],1.,{'folder':old_study.name,'name':name,'stdout_sha256':sha(old_study/(name+'.stdout'))}))
    for name in json.loads((official/'COHORT_COMPLETE.json').read_text())['jobs']:
        if name.endswith('-matrix'):continue
        rows=load_rows(official,name)
        items.append(save_input('official-'+name,rows,128,rows[0]['width_factor'],{'folder':official.name,'name':name,'stdout_sha256':sha(official/(name+'.stdout'))}))
    assert len(items)==51 and sum(len(i['points']) for i in items)==441
    with (ROOT/'INPUTS.json').open('x',encoding='utf-8') as f:json.dump(items,f,indent=2)
    assert time.monotonic()-started<120,'Preparation bound'
    zig=W/'conp_native_reproduction_20261002_v1/toolchain/zig-x86_64-windows-0.16.0/zig.exe'
    exe=ROOT/'native-readback.exe';lib=BUILD/'build-original/libOpenMM_static.a'
    args=[zig,'c++','-O2','-DNDEBUG','-fno-fast-math','-ffp-contract=off','-std=c++11','-Wno-nullability-completeness','-DOPENMM_USE_STATIC_LIBRARIES','-I'+str(bridge)]
    args+=['-I'+str(SOURCE/r) for r in ['openmmapi/include','olla/include','include','serialization/include','platforms/reference/include']]
    args+=[ROOT/'readback.cpp',source_cpp,lib,'-pthread','-o',exe]
    G.run('compile-readback',args,180,cwd=ROOT);exe_sha=sha(exe)
    completed=[];qualification=[]
    for item in items:
        assert sha(exe)==exe_sha and sha(ROOT/'protocol.json')==hashes['protocol.json']
        assert sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file())<2*1024**3
        path=ROOT/(item['name']+'.bin');assert sha(path)==item['input_sha256']
        seconds=40 if item['n']==4 else 45 if item['n']==32 else 60 if item['n']==64 else 120
        G.run(item['name'],[exe,path],seconds,cwd=ROOT);completed.append(item['name'])
        if item['n']==4:
            rows=[json.loads(line) for line in (ROOT/(item['name']+'.stdout')).read_text().splitlines()]
            assert len(rows)==3
            for row,point in zip(rows,item['points']):
                grad=row['gradient'];mean=math.fsum(grad)/len(grad)
                rms=math.sqrt(math.fsum((v-mean)**2 for v in grad)/len(grad))
                assert row['charges_bitwise_unchanged'] and row['solver_calls']==0 and row['integration_steps']==0
                if point['kind']=='matrix_qualification':
                    passed=rms<=1e-7 and abs(point['q_sum_e'])<=1e-10
                    qualification.append({'name':item['name'],'point':point['point'],'test':'saved_matrix','projected_rms':rms,'q_sum_e':point['q_sum_e'],'passed':passed})
                else:
                    targets=[point['target_low']]*16+[point['target_high']]*16
                    error=max(abs(a+b) for a,b in zip(grad,targets))
                    qualification.append({'name':item['name'],'point':point['point'],'test':'analytic_zero','max_abs_error':error,'passed':error<=1e-10})
            if len(completed)==3:
                with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump({'rows':qualification,'all_passed':all(r['passed'] for r in qualification)},f,indent=2)
                assert all(r['passed'] for r in qualification),'Native qualification failed; no large readback admitted'
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'jobs':completed,'readbacks':441,
        'binary_sha256':exe_sha,'library_sha256':sha(lib),'inputs_sha256':sha(ROOT/'INPUTS.json'),'hashes':hashes,'solver_calls':0,'integration_steps':0},f,indent=2)
    print('441 NATIVE DERIVATIVE READBACKS COMPLETE',flush=True)
if __name__=='__main__':main()
