"""Additive centered metadata/runtime derivative. No operational preparation."""
import argparse,ast,difflib,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3'
FREEZE_SHA='1e32d109a12cb74a96c29d660268782f20b14d71158f0c53da58a57be7fba883'
OLD_CANDIDATE='193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946'
CANDIDATE='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb'
NAMES=('contract.py','driver.py','check_session.py','prepare_fixture.py','finalize.py','prepare_outer.py','finalize_outer.py')
def need(v,s):
    if not v:raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact centered anchor '+a);return s.replace(a,b,1)
def original(n):
    raw=(OLD/'FINAL_SOURCE_FREEZE.json').read_bytes();need(identity(raw)['sha256']==FREEZE_SHA,'Frozen qualified uncentered runtime')
    record=json.loads(raw);b=(OLD/n).read_bytes();need(identity(b)==record['final_files'][n],'Frozen parent '+n);return b
def outputs(compile_sha):
    need(re.fullmatch('[0-9a-f]{64}',compile_sha) is not None,'Explicit actual compiler deriver source pin')
    out={n:original(n) for n in NAMES}
    s=out['contract.py'].decode();s=once(s,OLD_CANDIDATE,CANDIDATE);s=once(s,'Cold uncentered ABI8','Cold centered ABI8')
    s=s.replace('cho105-cold-paired-ABI8-input-only-v1','cho105-centered-paired-ABI8-input-only-v1');out['contract.py']=s.encode()
    s=out['driver.py'].decode();s=once(s,'One cold uncentered paired auxiliary ABI8 solve','One cold centered paired auxiliary ABI8 solve')
    s=once(s,'PASS_COMPILED_CHO105_PAIRED_AUXILIARY','PASS_COMPILED_CHO105_CENTERED_AUXILIARY')
    s=once(s,'cho105-cold-paired-auxiliary-source-v2','cho105-centered-paired-auxiliary-source-v1');out['driver.py']=s.encode()
    s=out['prepare_fixture.py'].decode();s=once(s,"CANDIDATE=HERE.parent/'candidate-v2'","CANDIDATE=HERE.parent/'candidate-v1'")
    s=once(s,"path=HERE.parent/'audit_terminal.py'","path=HERE.parents[1]/'paired_auxiliary_source_v1/audit_terminal.py'")
    s=s.replace('cho105-cold-paired-ABI8-input-only-v1','cho105-centered-paired-ABI8-input-only-v1');out['prepare_fixture.py']=s.encode()
    s=out['finalize.py'].decode();s=once(s,'runtime_sessions_executed_by_this_audit=0,network_connections=0,session=session,numerical=numerical)',
        'runtime_sessions_executed_by_this_audit=0,network_connections=0,session=session,numerical=numerical,\n        native_center_cache_exported=False,native_centering_trajectory_replayed=False,original_problem_endpoint_gates_unchanged=True)');out['finalize.py']=s.encode()
    s=out['prepare_outer.py'].decode()
    for a,b in [("OUT=HERE.parent/'runtime_control_v3'","OUT=HERE.parent/'runtime_control_v1'"),
        ('qeq-cho105-paired-auxiliary-compile-v1-20260923','qeq-cho105-centered-auxiliary-compile-v1-20260923'),
        ('/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-compile-v1','/home/ubuntu/qeq-cho105-centered-auxiliary-20260923-compile-v1'),
        ('qeq-cho105-paired-auxiliary-runtime-v3-20260923','qeq-cho105-centered-auxiliary-runtime-v1-20260923'),
        ('/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-runtime-v3','/home/ubuntu/qeq-cho105-centered-auxiliary-20260923-runtime-v1'),
        ("SCHEMA='cho105-paired-auxiliary-runtime-v3'","SCHEMA='cho105-centered-auxiliary-runtime-v1'"),
        ('PASS_CHO105_PAIRED_AUXILIARY_TERMINAL_READBACK_ONLY','PASS_CHO105_CENTERED_AUXILIARY_TERMINAL_READBACK_ONLY'),
        ('c551c18ecd37206246a129749780c533ca8e4a072d2cf72595627c18f6456fd4',compile_sha),
        ('cho105-cold-paired-auxiliary-source-v2','cho105-centered-paired-auxiliary-source-v1'),
        ('One cold uncentered paired auxiliary ABI8 solve; no compiler.','One cold centered paired auxiliary ABI8 solve; no compiler.'),
        ("CANDIDATE=HERE.parent/'candidate-v2'","CANDIDATE=HERE.parent/'candidate-v1'"),
        ('cho105_full_v1/paired_auxiliary_source_v1/compile_control_v1','cho105_full_v1/centered_auxiliary_source_v1/compile_control_v1'),
        ('one_cold_CHO105_ABI8_uncentered_paired_auxiliary_solve','one_cold_CHO105_ABI8_centered_paired_auxiliary_solve'),
        ("'test_actual.py','real_remote_main.py','tests-v2/result.json','PROTOCOL.md'","'test_centered.py','tests-v1/result.json','PROTOCOL.md','validate_actual.py'"),
        ("HERE.parent/'audit_terminal.py'","HERE.parents[1]/'paired_auxiliary_source_v1/audit_terminal.py'"),
        ("HERE.parent/'audit-tests-v2/result.json'","HERE.parents[1]/'paired_auxiliary_source_v1/audit-tests-v2/result.json'"),
        ("HERE.parent/'test_audit_terminal.py'","HERE.parents[1]/'paired_auxiliary_source_v1/test_audit_terminal.py'"),
        ("HERE.parent/'candidate-v2/manifest.json'","HERE.parent/'candidate-v1/manifest.json'"),
        ("HERE.parent/'runtime_v1/tests-v1/result.json'","HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v1/tests-v1/result.json'"),
        ("HERE.parent/'runtime_v1/outer-tests-v1/result.json'","HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v1/outer-tests-v1/result.json'"),
        ("HERE.parent/'runtime_v2/FINAL_SOURCE_FREEZE.json'","HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v2/FINAL_SOURCE_FREEZE.json'"),
        ("HERE.parent/'runtime_v2/tests-v2/result.json'","HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v2/tests-v2/result.json'")]:s=once(s,a,b)
    s=once(s,"m=parent();out.update(m.detached.qualification_paths())","out.update({'uncentered-final-source-freeze':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/FINAL_SOURCE_FREEZE.json','uncentered-actual-preparation-tests':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/tests-v2/result.json','real-ELF-SDK-standin-source':HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/real_remote_main.py'})\n    m=parent();out.update(m.detached.qualification_paths())")
    out['prepare_outer.py']=s.encode()
    s=out['finalize_outer.py'].decode();s=once(s,"out=p.HERE.parent/'native-final-audit-v3'","out=p.HERE.parent/'native-final-audit-v1'")
    s=s.replace('PASS_NATIVE_CHO105_ABI8_PAIRED_AUXILIARY_SOLVE','PASS_NATIVE_CHO105_ABI8_CENTERED_AUXILIARY_SOLVE')
    s=s.replace('NATIVE_CHO105_ABI8_ENDPOINT_NOT_ACCEPTED','NATIVE_CHO105_ABI8_CENTERED_ENDPOINT_NOT_ACCEPTED').replace('NATIVE_CHO105_ABI8_SCIENTIFIC_NONACCEPTANCE','NATIVE_CHO105_ABI8_CENTERED_SCIENTIFIC_NONACCEPTANCE').replace('NATIVE_CHO105_ABI8_REPORTED_ERROR','NATIVE_CHO105_ABI8_CENTERED_REPORTED_ERROR')
    s=once(s,'uncentered two-RHS auxiliary/refinement solve','centered two-RHS auxiliary/refinement solve')
    s=once(s,'reported_online_gate_independently_reproduced=False,','native_center_cache_exported=False,native_centering_trajectory_replayed=False,\n            reported_online_gate_independently_reproduced=False,')
    out['finalize_outer.py']=s.encode()
    for n,b in out.items():compile(b,n,'exec')
    # Every SDK call and host lifecycle byte is unchanged.
    segment=lambda b:b[b.index(b'def run_session('):b.index(b'\ndef main():')]
    need(segment(out['driver.py'])==segment(original('driver.py')),'Byte-identical SDK session')
    need(out['check_session.py']==original('check_session.py'),'Unchanged complete raw-session checker')
    return out
def generate(compile_sha):
    path=HERE.parent/'compile_control_v1/derive.py';need(identity(path.read_bytes())['sha256']==compile_sha,'Actual reviewed centered compile deriver')
    raw=(HERE.parent/'candidate-v1/manifest.json').read_bytes();need(identity(raw)['sha256']==CANDIDATE,'Frozen centered source candidate')
    made=outputs(compile_sha);need(not any((HERE/n).exists() for n in made),'Exclusive centered runtime source')
    for n,b in made.items():
        with (HERE/n).open('xb') as f:f.write(b)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),b.decode().splitlines(True),fromfile='uncentered-runtime_v3/'+n,tofile='centered-runtime_v1/'+n)) for n,b in made.items() if b!=original(n))
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    rec=dict(status='PASS_CENTERED_RUNTIME_SOURCE_DERIVATION_ONLY',parent_final_freeze_sha256=FREEZE_SHA,candidate_manifest_sha256=CANDIDATE,compile_deriver_sha256=compile_sha,
        outputs={n:identity(b) for n,b in made.items()},SDK_session_byte_identical=True,network_connections=0,runtime_sessions=0,actual_compile_and_ACK_still_required=True)
    with (HERE/'derivation.json').open('x') as f:json.dump(rec,f,indent=2)
    print(json.dumps(rec,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--compile-deriver-sha256',required=True);generate(p.parse_args().compile_deriver_sha256)
