"""Host-stdlib-only v3 correction. Full frozen driver preflight stays in cs_python."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'concurrent_halo_runtime_v2'
PINS={'prepare_outer.py':'825a5387bc179fedf125bb56087a6e3d82fdf50e9a7424d36a04a8715adacbc6',
      'finalize_outer.py':'caba35f123daf65ca24b71e5d881e3152d73828feb7913bd0979ed85421e83f1'}
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Exact correction anchor '+a[:90])
    return s.replace(a,b,1)
HOST='''def host_preflight(root,files):
    # Ubuntu /usr/bin/python3 has no NumPy. Never import simulator_driver here.
    # Full NPZ semantics and driver.preflight run in cs_python before SdkRuntime.
    manifest_raw=files['inputs/manifest.json'];manifest=json.loads(manifest_raw)
    need(item(manifest_raw)['sha256']==PINS['inputs_manifest_sha256'],'Exact input manifest bytes')
    need(manifest['schema']=='small-halo-input-only-v1' and manifest['candidate_manifest_sha256']==PINS['candidate_sha256']
        and manifest['numerical_outputs_in_archive'] is False,'Input-only source contract')
    need(item(files['inputs/inputs.npz'])==manifest['archive']==PINS['driver_proof']['inputs_archive'],'Exact input archive bytes')
    initialized=module(root/'elf_metadata.py','host_halo_initializer').inspect_build(root/'build',json.loads(files['provenance/initializer-manifest.json']))
    need(initialized==json.loads(files['initializer-replay.json'])['initializer_proof'],'Actual all72 ELF metadata bytes before container')
    return dict(status='PASS_STDLIB_HOST_ELF_AND_INPUT_IDENTITIES_ONLY',candidate_manifest_sha256=PINS['candidate_sha256'],
        compile_receipt_sha256=COMPILE_RECEIPT_SHA,initializer_replay_sha256=PINS['initializer_replay_sha256'],
        inputs_manifest_sha256=PINS['inputs_manifest_sha256'],inputs_archive=manifest['archive'],initializer_objects=72,
        host_numpy_imported=False,input_array_semantics_checked_here=False,full_driver_preflight_required_before_SDK=True,
        native_execution_proven=False)
'''
OLD_HOST="""        core = module(ROOT/'simulator_driver.py', 'halo_preflight_driver')
        preflight = core.preflight(ROOT/'build', ROOT/'candidate-manifest.json', ROOT/'provenance/retrieval-manifest.json', COMPILE_RECEIPT_SHA,
            ROOT/'provenance/compile-ack.json', PINS['compile_ack_sha256'])
        _, input_manifest = core.c.load_inputs(ROOT/'inputs', PINS['inputs_manifest_sha256'])
        preflight.update(inputs_manifest_sha256=PINS['inputs_manifest_sha256'], inputs_archive=input_manifest['archive'])
        need(preflight == PINS['driver_proof'], 'Same pre-SDK actual ELF and input admission')
        support.write('preruntime-admission.json', preflight)"""
def derive():
    files={}
    for n,h in PINS.items():
        raw=(OLD/n).read_bytes()
        if sha(raw)!=h:raise ValueError('Frozen parent '+n)
        files[n]=raw
    s=files['prepare_outer.py'].decode()
    for a,b in [("OUT=BASE/'concurrent_halo_runtime_control_v2'","OUT=BASE/'concurrent_halo_runtime_control_v3'"),
      ("JOB='qeq-concurrent-halo12-runtime-v2-20260923'","JOB='qeq-concurrent-halo12-runtime-v3-20260923'"),
      ("NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v2'","NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v3'"),
      ("SCHEMA='concurrent-halo12-three-entry-runtime-v2'","SCHEMA='concurrent-halo12-three-entry-runtime-v3'")]:s=once(s,a,b)
    s=s.replace('concurrent_halo_runtime_control_v1','concurrent_halo_runtime_control_v2').replace('qeq-concurrent-halo12-runtime-v1-20260923','qeq-concurrent-halo12-runtime-v2-20260923').replace('/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v1','/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v2')
    for a,b in [('a71ceaf9ac5ff9859b43e4d7405d37f65d5b2b707d7c39141eef20f3a20e319c','e5ea5e867ea4dd62a60f5d6d4858ae7b3391ec2b48ee328b995eef1e4a9229d6'),
      ('fc3ea2632f3331d916e2c3610df8aa63e895fa3b6967075faa751a6a83f51d5f','32ff60ed4da911899655c65be6f2b412171e015c8b66324bcd8ba1e0e5360206'),
      ('fdace66c9c3a0e9e3b789c53d3251a932d82a978abee254f112e355f541f8f84','52d84142e6fa55875295023560f0593b52535dd8ccad12c7b0f16afa59a89040'),
      ('97b19494052b0806a37041ed5fdf5f58fd959896540887e5a6627dcd187f8eab','5170468b93800714827ae7364befd2d7954003fa7db65024636a9dad725090e6')]:s=once(s,a,b)
    s=once(s,'proof[\'operation\'][\'error\']=="ValueError(\'Exact source-bound detached transport contract\')"',
      'proof[\'operation\'][\'error\']==\'ModuleNotFoundError("No module named \\\'numpy\\\'")\'')
    s=once(s,OLD_HOST,"        support.write('preruntime-admission.json', host_preflight(ROOT, files))")
    s=once(s,"    s=out['remote_once.py'].decode()\n","    s=out['remote_once.py'].decode()\n    s=m.once(s,'def interrupt(signum, frame):',"+repr(HOST+"\ndef interrupt(signum, frame):")+")\n")
    s=s.replace("'v2-derivation'","'v3-derivation'").replace("'v2-regression'","'v3-regression'").replace("'v2-tests'","'v3-tests'").replace('test_correction.py','test_stdlib.py').replace('correction-tests-v1/result.json','stdlib-tests-v1/result.json').replace('Passed v2 transport integration','Passed v3 stdlib and transport integration')
    files['prepare_outer.py']=s.encode()
    s=files['finalize_outer.py'].decode()
    s=once(s,"        p.need(p.read(retrieved/'preruntime-admission.json')==driver_proof,'Remote pre-SDK full initializer/input admission')",
      "        host_proof=launcher.remote.host_preflight(retrieved,returned)\n        p.need(p.read(retrieved/'preruntime-admission.json')==host_proof,'Stdlib host ELF/input identity proof; array semantics and full driver proof are in cs_python')")
    s=once(s,"runtime_receipt_sha256=receipt,compile_admission=admission,all_results_acknowledged=True,local_word_session_audit=local,",
      "runtime_receipt_sha256=receipt,compile_admission=admission,all_results_acknowledged=True,local_word_session_audit=local,\n            host_preflight=host_proof,full_driver_preflight_verified_from_output=True,")
    files['finalize_outer.py']=s.encode()
    for n in ('contract.py','driver.py','compile_admission.py','elf_metadata.py','initializer-replay.json','prepare_inputs.py','check_session.py',
      'test_outer.py','test_runtime.py','test_admission.py','PROTOCOL.md','inputs-v1/inputs.npz','inputs-v1/manifest.json',
      'tests-v2/result.json','admission-tests-v1/result.json','outer-tests-v1/result.json'):
        files[n]=(OLD/n).read_bytes()
    for n,b in files.items():
        if n.endswith('.py'):compile(b,n,'exec')
    return files
def main():
    files=derive()
    if any((HERE/n).exists() for n in files):raise ValueError('No overwrite of generated source')
    for n,b in files.items():
        p=HERE/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
    diffs=''.join(''.join(difflib.unified_diff((OLD/n).read_text().splitlines(True),files[n].decode().splitlines(True),fromfile='frozen-v2/'+n,tofile='additive-v3/'+n)) for n in PINS)
    with (HERE/'changes.diff').open('x') as f:f.write(diffs)
    v=dict(status='PASS_LOCAL_STDLIB_CONTROLLER_CORRECTION_ONLY',parent=PINS,files={n:dict(bytes=len(b),sha256=sha(b)) for n,b in files.items()},native_core_and_inputs_unchanged=True,network_connections=0)
    with (HERE/'derivation.json').open('x') as f:json.dump(v,f,indent=2)
    print(json.dumps(v,indent=2))
if __name__=='__main__':main()
