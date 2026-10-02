"""Recover only known, terminal missing-header compile failures.

Use the complete include-path list from the preserved successful Ninja build.
Numerical sources, saved inputs, readback bridge and gates remain unchanged.
"""
import importlib.util
import json
import math
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prepared_readback',ROOT/'run.py')
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
G=R.G;W=R.W;SOURCE=R.SOURCE;BUILD=R.BUILD;sha=R.sha

def main():
    for attempt in ['compile-readback','compile-readback-v2','compile-readback-v4']:
        failed=json.loads((ROOT/(attempt+'.json')).read_text())
        assert failed['returncode']==1 and not failed.get('guard_failure') and not failed.get('cleanup_incomplete')
    assert not list(ROOT.glob('qualification-*.stdout'))
    assert (G.END-G.now()).total_seconds()>6390 and shutil.disk_usage(ROOT).free>16*1024**3
    assert G.guard_free()>5*1024**3
    previous=json.loads((ROOT/'ADMISSION.json').read_text())
    for name,digest in previous['hashes'].items():assert sha(ROOT/name)==digest
    items=json.loads((ROOT/'INPUTS.json').read_text());assert len(items)==51
    for item in items:assert sha(ROOT/(item['name']+'.bin'))==item['input_sha256']
    ninja=BUILD/'build-original/build.ninja'
    include_line=next(line for line in ninja.read_text().splitlines() if line.startswith('  INCLUDES ='))
    include_paths=[Path(path) for path in re.findall(r'-I"([^"]+)"',include_line)]
    assert len(include_paths)>=16
    for path in include_paths:assert path.resolve().is_relative_to(SOURCE.resolve())
    omitted_include_paths=[str(path) for path in include_paths if not path.is_dir()]
    include_paths=[path for path in include_paths if path.is_dir()]
    assert any(path.as_posix().endswith('libraries/lepton/include') for path in include_paths)
    bridge=ROOT/'include';source_cpp=SOURCE/'platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp'
    assert sha(source_cpp)==previous['unchanged_source_cpp_sha256']
    assert sha(bridge/'ReferenceConstantPotential.h')==previous['test_friend_header_sha256']
    with (ROOT/'ADMISSION_V5.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),
        'reason':'Two terminal compile failures for missing JAMA then Lepton include paths; no native readback occurred',
        'unchanged_protocol_sha256':sha(ROOT/'protocol.json'),'unchanged_inputs_sha256':sha(ROOT/'INPUTS.json'),
        'runner_sha256':sha(Path(__file__)),'bound_seconds':6390,'preserved_ninja_sha256':sha(ninja),'include_paths':list(map(str,include_paths)),'absent_paths_from_original_build':omitted_include_paths},f,indent=2)
    zig=W/'conp_native_reproduction_20261002_v1/toolchain/zig-x86_64-windows-0.16.0/zig.exe'
    exe=ROOT/'native-readback-v5.exe';lib=BUILD/'build-original/libOpenMM_static.a'
    original_lib=lib
    spec_archive=importlib.util.spec_from_file_location('archive_payloads',ROOT/'archive_members.py')
    A=importlib.util.module_from_spec(spec_archive);spec_archive.loader.exec_module(A)
    before_members=A.members(original_lib)
    target='ReferenceConstantPotential.cpp.obj'
    assert sum(name==target for name,digest in before_members)==1
    lib=ROOT/'readback-dependencies-v5.a';assert not lib.exists()
    shutil.copyfile(original_lib,lib)
    assert sha(lib)==sha(original_lib)
    G.run('exclude-duplicate-object-v5',[zig,'ar','d',lib,target],30,cwd=ROOT)
    after_members=A.members(lib)
    assert sorted(after_members)==sorted((name,digest) for name,digest in before_members if name!=target)
    with (ROOT/'DEPENDENCIES_V5.json').open('x',encoding='utf-8') as f:json.dump({
        'original_library_sha256':sha(original_lib),'derived_library_sha256':sha(lib),
        'omitted_member':target,'original_count':len(before_members),'derived_count':len(after_members),
        'every_remaining_member_payload_identical':True,
        'reason':'The unchanged source file is compiled once with the test friend header. Remove only its duplicate member from a fresh library copy; the preserved original archive is never edited.'},f,indent=2)
    args=[zig,'c++','-O2','-DNDEBUG','-fno-fast-math','-ffp-contract=off','-std=c++11','-Wno-nullability-completeness','-DOPENMM_USE_STATIC_LIBRARIES','-I'+str(bridge)]
    args+=['-I'+str(path) for path in include_paths]
    args+=[ROOT/'readback.cpp',source_cpp,lib,'-pthread','-o',exe]
    G.run('compile-readback-v5',args,180,cwd=ROOT);exe_sha=sha(exe)
    completed=[];qualification=[]
    for item in items:
        assert sha(exe)==exe_sha and sha(ROOT/'protocol.json')==previous['hashes']['protocol.json']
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
        'binary_sha256':exe_sha,'library_sha256':sha(lib),'inputs_sha256':sha(ROOT/'INPUTS.json'),'runner_v5_sha256':sha(Path(__file__)),
        'original_hashes':previous['hashes'],'solver_calls':0,'integration_steps':0},f,indent=2)
    print('441 NATIVE DERIVATIVE READBACKS COMPLETE',flush=True)
if __name__=='__main__':main()
