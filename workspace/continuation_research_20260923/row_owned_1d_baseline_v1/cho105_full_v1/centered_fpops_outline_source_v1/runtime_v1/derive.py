"""Identity-only runtime derivative for the fixed, statically eligible B variant."""
import argparse,ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;CHO=HERE.parents[1]
OLD=CHO/'centered_auxiliary_source_v1/runtime_v1'
PREPARATION=OLD.parent/'runtime_control_v1/preparation.json'
PREPARATION_SHA='eaf17f425687511f76af2f5eda99db06699b426a38863d98831488a6ae9ad14e'
FINAL=OLD.parent/'native-final-audit-v1/result.json'
FINAL_SHA='914c6b87f4ed1e41ce97fbed25c3534e5102412de1ddbc6261bdf8c1b120808d'
OLD_CANDIDATE='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb'
CANDIDATE='75df98194c897b304d81012c5f8f39637b253b9cc601c9d1f1512ead5c3d471e'
COMPILE_DERIVER_SHA='0a3919baf267b8442ae13e5c0334ca222ad46d0f537f2949da80f60490a734c9'
COMPILE_RECEIPT='bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289'
STATIC=CHO/'helper_outline_static_comparison_v1/result-B-v1/result.json'
STATIC_SHA='f6119423d534e6b4e16d941cc033121c7723d52cdbf89b392a89cbe0b5a3c6e6'
NAMES=('contract.py','driver.py','check_session.py','prepare_fixture.py','finalize.py','prepare_outer.py','finalize_outer.py','validate_actual.py')

def need(ok,label):
 if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(text,old,new):
 if text.count(old)==0 and '\r\n' in text:
  old=old.replace('\n','\r\n');new=new.replace('\n','\r\n')
 need(text.count(old)==1,'Exact B runtime anchor '+old);return text.replace(old,new,1)
def admission():
 raw=PREPARATION.read_bytes();need(identity(raw)['sha256']==PREPARATION_SHA,'Accepted centered preparation identity')
 final=FINAL.read_bytes();need(identity(final)['sha256']==FINAL_SHA,'Accepted centered canonical final audit')
 proof=json.loads(final);need(proof['status']=='PASS_NATIVE_CHO105_ABI8_CENTERED_AUXILIARY_SOLVE' and proof['native_endpoint_accepted'] is True
  and proof['all_results_acknowledged'] is True and proof['progress_instrumented'] is False,'Accepted uninstrumented centered parent')
 static=STATIC.read_bytes();need(identity(static)['sha256']==STATIC_SHA,'Fixed B static comparison')
 result=json.loads(static);need(result['status']=='PASS_MATCHED_HELPER_OUTLINE_STATIC_COMPARISON' and result['variant']=='B'
  and result['variant_candidate_manifest_sha256']==CANDIDATE and result['variant_receipt_sha256']==COMPILE_RECEIPT
  and result['preset_static_target_met'] is True and result['required_saved_max_compute_text_bytes']==6144,'Actual B static eligibility')
 return json.loads(raw)
def original(name):
 record=admission()['local_qualification'][name];path=OLD/name
 need(Path(record['path']).resolve()==path.resolve(),'Exact accepted source path '+name)
 raw=path.read_bytes();need(identity(raw)==record['identity'],'Accepted source bytes '+name);return raw

def outputs():
 out={name:original(name) for name in NAMES}
 old_schema='cho105-centered-paired-ABI8-input-only-v1';new_schema='cho105-centered-fpops-outline-ABI8-input-only-v1'
 text=once(out['contract.py'].decode(),OLD_CANDIDATE,CANDIDATE).replace(old_schema,new_schema)
 out['contract.py']=text.encode()
 text=out['driver.py'].decode()
 text=once(text,'PASS_COMPILED_CHO105_CENTERED_AUXILIARY','PASS_COMPILED_CHO105_CENTERED_FPOPS_OUTLINE')
 text=once(text,'cho105-centered-paired-auxiliary-source-v1','cho105-centered-fpops-outline-source-v1')
 out['driver.py']=text.encode()
 out['prepare_fixture.py']=out['prepare_fixture.py'].decode().replace(old_schema,new_schema).encode()
 text=out['prepare_outer.py'].decode()
 for old,new in (
  ('qeq-cho105-centered-auxiliary-compile-v1-20260923','qeq-cho105-centered-fpops-outline-compile-v1-20260923'),
  ('/home/ubuntu/qeq-cho105-centered-auxiliary-20260923-compile-v1','/home/ubuntu/qeq-cho105-centered-fpops-outline-20260923-compile-v1'),
  ('qeq-cho105-centered-auxiliary-runtime-v1-20260923','qeq-cho105-centered-fpops-outline-runtime-v1-20260923'),
  ('/home/ubuntu/qeq-cho105-centered-auxiliary-20260923-runtime-v1','/home/ubuntu/qeq-cho105-centered-fpops-outline-20260923-runtime-v1'),
  ("SCHEMA='cho105-centered-auxiliary-runtime-v1'","SCHEMA='cho105-centered-fpops-outline-runtime-v1'"),
  ('PASS_CHO105_CENTERED_AUXILIARY_TERMINAL_READBACK_ONLY','PASS_CHO105_CENTERED_FPOPS_OUTLINE_TERMINAL_READBACK_ONLY'),
  ('9947a2fab09c0d5661bbd5978dfd93915b8c7a8a77596188b599d4f42b923bce',COMPILE_DERIVER_SHA),
  ('cho105-centered-paired-auxiliary-source-v1','cho105-centered-fpops-outline-source-v1'),
  ('cho105_full_v1/centered_auxiliary_source_v1/compile_control_v1','cho105_full_v1/centered_fpops_outline_source_v1/compile_control_v1'),
  ('one_cold_CHO105_ABI8_centered_paired_auxiliary_solve','one_cold_CHO105_ABI8_centered_fpops_outline_solve'),
  ("'test_centered.py','tests-v1/result.json'","'test_runtime.py','tests-v1/result.json'")):
  text=once(text,old,new)
 static_gate="""def static_gate():
    path=HERE.parents[1]/'helper_outline_static_comparison_v1/result-B-v1/result.json'
    raw=c.read(path,16*1024**2);need(identity(raw)['sha256']=='f6119423d534e6b4e16d941cc033121c7723d52cdbf89b392a89cbe0b5a3c6e6','Fixed actual B static evidence')
    result=c.closed_json(raw)
    need(result['status']=='PASS_MATCHED_HELPER_OUTLINE_STATIC_COMPARISON' and result['variant']=='B'
        and result['variant_candidate_manifest_sha256']==c.CANDIDATE_SHA
        and result['variant_receipt_sha256']=='bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289'
        and result['preset_static_target_met'] is True and result['required_saved_max_compute_text_bytes']==6144,'Prospective B capacity target met')
    return dict(path=str(path.resolve()),identity=identity(raw),static_gate_passed=True,dynamic_qualification_pending=True)

"""
 text=once(text,'def compile_gate(receipt):',static_gate+'def compile_gate(receipt):')
 text=once(text,'    proof=parent().compile_gate(receipt)',"    need(receipt=='bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289','Actual fixed B compile required')\n    static=static_gate()\n    proof=parent().compile_gate(receipt)")
 text=once(text,"    proof['component_qualification']=component_gate()","    proof['component_qualification']=component_gate()\n    proof['static_helper_outline_eligibility']=static")
 text=once(text,'    return out\ndef prepare(',"    out.update({'accepted-centered-preparation':HERE.parents[1]/'centered_auxiliary_source_v1/runtime_control_v1/preparation.json',\n        'accepted-centered-final-audit':HERE.parents[1]/'centered_auxiliary_source_v1/native-final-audit-v1/result.json',\n        'fixed-B-static-comparison':HERE.parents[1]/'helper_outline_static_comparison_v1/result-B-v1/result.json',\n        'accepted-centered-tests':HERE.parents[1]/'centered_auxiliary_source_v1/runtime_v1/tests-v1/result.json'})\n    return out\n\ndef prepare(")
 text=once(text,"    b=bounds(runtime_seconds);need(not OUT.exists(),'Fresh future ABI8 operation controls')","    need(type(runtime_seconds) is int and runtime_seconds==1200,'Fixed1200-second B runtime bound')\n    b=bounds(runtime_seconds);need(not OUT.exists(),'Fresh future ABI8 operation controls')")
 out['prepare_outer.py']=text.encode()
 text=out['finalize_outer.py'].decode()
 text=text.replace('PASS_NATIVE_CHO105_ABI8_CENTERED_AUXILIARY_SOLVE','PASS_NATIVE_CHO105_ABI8_CENTERED_FPOPS_OUTLINE_SOLVE')
 text=text.replace('NATIVE_CHO105_ABI8_CENTERED_ENDPOINT_NOT_ACCEPTED','NATIVE_CHO105_ABI8_CENTERED_FPOPS_OUTLINE_ENDPOINT_NOT_ACCEPTED')
 text=text.replace('NATIVE_CHO105_ABI8_CENTERED_SCIENTIFIC_NONACCEPTANCE','NATIVE_CHO105_ABI8_CENTERED_FPOPS_OUTLINE_SCIENTIFIC_NONACCEPTANCE')
 text=text.replace('NATIVE_CHO105_ABI8_CENTERED_REPORTED_ERROR','NATIVE_CHO105_ABI8_CENTERED_FPOPS_OUTLINE_REPORTED_ERROR')
 text=once(text,'One cold complete CHO105 frame0 centered two-RHS auxiliary/refinement solve, ABI8, strict original charge gates',
   'One cold complete CHO105 frame0 centered two-RHS auxiliary/refinement solve with only fp_add/fp_mul outlined, ABI8, strict original charge gates')
 out['finalize_outer.py']=text.encode()
 text=out['validate_actual.py'].decode().replace('PASS_ACTUAL_CENTERED_PREPARATION_STAGING_ONLY','PASS_ACTUAL_CENTERED_FPOPS_OUTLINE_PREPARATION_STAGING_ONLY')
 out['validate_actual.py']=text.encode()
 for name,raw in out.items():compile(raw,name,'exec')
 segment=lambda raw:raw[raw.index(b'def run_session('):raw.index(b'\ndef main():')]
 need(segment(out['driver.py'])==segment(original('driver.py')),'Unchanged actual SDK session')
 need(out['check_session.py']==original('check_session.py') and out['finalize.py']==original('finalize.py'),'Unchanged raw/terminal numerical audit')
 return out

def generate():
 need(identity((HERE.parent/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE,'Frozen B candidate')
 need(identity((HERE.parent/'compile_control_v1/derive.py').read_bytes())['sha256']==COMPILE_DERIVER_SHA,'Frozen actual B compiler source')
 made=outputs();need(not any((HERE/name).exists() for name in (*made,'derivation.json','changes.diff')),'Fresh B runtime source namespace')
 for name,raw in made.items():
  with (HERE/name).open('xb') as stream:stream.write(raw)
 diff=''.join(''.join(difflib.unified_diff(original(name).decode().splitlines(True),raw.decode().splitlines(True),fromfile='accepted-centered/'+name,tofile='outlined-B/'+name)) for name,raw in made.items() if raw!=original(name))
 with (HERE/'changes.diff').open('x',encoding='utf8') as stream:stream.write(diff)
 record=dict(status='PASS_B_RUNTIME_SOURCE_DERIVATION_ONLY',candidate_manifest_sha256=CANDIDATE,compile_deriver_sha256=COMPILE_DERIVER_SHA,
  compile_receipt_sha256=COMPILE_RECEIPT,accepted_centered_preparation_sha256=PREPARATION_SHA,accepted_centered_final_sha256=FINAL_SHA,
  static_comparison_sha256=STATIC_SHA,outputs={name:identity(raw) for name,raw in made.items()},SDK_session_byte_identical=True,
  numerical_audit_byte_identical=True,uninstrumented_source=True,runtime_seconds=1200,network_connections=0,runtime_sessions=0)
 with (HERE/'derivation.json').open('x') as stream:json.dump(record,stream,indent=2)
 print(json.dumps(record,indent=2))

if __name__=='__main__':generate()
