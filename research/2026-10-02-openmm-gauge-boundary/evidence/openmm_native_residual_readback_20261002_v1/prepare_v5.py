"""Mechanical link correction after the terminal v4 duplicate-symbol error."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
failed=json.loads((ROOT/'compile-readback-v4.json').read_text())
assert failed['returncode']==1 and not failed.get('guard_failure') and not failed.get('cleanup_incomplete')
assert 'duplicate symbol' in (ROOT/'compile-readback-v4.stderr').read_text()
assert not list(ROOT.glob('qualification-*.stdout'))
source=ROOT/'run_v4.py';old=source.read_text()
new=old.replace("['compile-readback','compile-readback-v2']","['compile-readback','compile-readback-v2','compile-readback-v4']")
new=new.replace('ADMISSION_V4','ADMISSION_V5').replace('native-readback-v4','native-readback-v5').replace('compile-readback-v4', 'compile-readback-v5',1 if False else 0)
# Keep the historical terminal-check name, changing only the new compilation call.
new=new.replace("G.run('compile-readback-v4'","G.run('compile-readback-v5'")
new=new.replace('runner_v4_sha256','runner_v5_sha256').replace('>6360','>6390').replace("'bound_seconds':6360","'bound_seconds':6390")
before="    args=[zig,'c++','-O2'"
assert new.count(before)==1
insertion="""    original_lib=lib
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
"""
new=new.replace(before,insertion+before)
assert "G.run('compile-readback-v5'" in new
with (ROOT/'run_v5.py').open('x',encoding='utf-8',newline='\n') as f:f.write(new)
with (ROOT/'LINK_RECOVERY_V5.json').open('x',encoding='utf-8') as f:json.dump({
    'reason':'v4 compiled both the pristine source TU and the already-archived TU, causing duplicate symbols. No readback occurred. Use a derived dependency archive with exactly that duplicate object absent.',
    'additional_bound_seconds':30,'whole_bound_seconds':6390,'numerical_sources_inputs_gates_unchanged':True,
    'v4_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'v5_sha256':hashlib.sha256((ROOT/'run_v5.py').read_bytes()).hexdigest()},f,indent=2)
