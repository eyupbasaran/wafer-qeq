"""One explicitly identified malformed derivative readback; never a solver retry."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

R=Path(__file__).resolve().parent;W=R.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('guard_v2',W/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=R;G.END=dt.datetime.fromisoformat('2026-10-02T08:30:00+00:00')
assert (G.END-G.now()).total_seconds()>1200
assert json.loads((W/'local_log_integrity_20261002_v1/RESULTS.json').read_text())['rows'][1]['passed']
name='official-unequal-neg-gauge-cg-warm';newname=name+'-readback-recovery-v1'
cohort=json.loads((R/'COHORT_COMPLETE.json').read_text());items=json.loads((R/'INPUTS.json').read_text())
item=next(i for i in items if i['name']==name)
assert sha(R/'native-readback-v5.exe')==cohort['binary_sha256'] and sha(R/(name+'.bin'))==item['input_sha256']
old=[json.loads(line) for line in (R/(name+'.stdout')).read_text().splitlines()]
assert len(old)==9
bad=[(i,len(r['gradient'])) for i,r in enumerate(old) if len(r['gradient'])!=32768]
assert bad==[(6,31120)]
with (R/'READBACK_RECOVERY_ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({
    'utc':G.now().isoformat(),'known_terminal_original_receipt_sha256':sha(R/(name+'.json')),
    'old_stdout_sha256':sha(R/(name+'.stdout')),'invalid_record':6,'expected_values':32768,'observed_values':31120,
    'operation':'Re-evaluate all nine fixed saved vectors of this one group with exactly the same binary and inputs. No new Context, charge solver, MD or changed target.',
    'guard_v2_sha256':sha(W/'local_log_integrity_20261002_v1/guard_v2.py'),
    'cause':'Unresolved; a synthetic known-byte test passed with both guards. Avoiding parent tell() removes one suspected output-offset interaction, but it does not prove causation.',
    'bound_seconds':1200,'replacement_policy':'Keep original bytes; validate all nine lengths and compare the eight complete original records bit-for-bit. Abort on unexplained mismatch.'},f,indent=2)
G.run(newname,[R/'native-readback-v5.exe',R/(name+'.bin')],120,cwd=R)
new=[json.loads(line) for line in (R/(newname+'.stdout')).read_text().splitlines()]
assert len(new)==9 and all(len(r['gradient'])==32768 for r in new)
assert all(a==b for i,(a,b) in enumerate(zip(old,new)) if i!=6)
assert {k:v for k,v in old[6].items() if k!='gradient'}=={k:v for k,v in new[6].items() if k!='gradient'}
with (R/'READBACK_RECOVERY_VALIDATION.json').open('x',encoding='utf-8') as f:json.dump({
    'utc':G.now().isoformat(),'all_nine_records_complete':True,'eight_complete_records_identical':True,
    'incomplete_record_nonvector_metadata_identical':True,'original_name':name,'replacement_name':newname,
    'old_stdout_sha256':sha(R/(name+'.stdout')),'new_stdout_sha256':sha(R/(newname+'.stdout')),
    'raw_original_retained':True,'native_solver_calls':0,'integration_steps':0},f,indent=2)
source=(R/'analyze.py').read_text()
before="name=item['name'];receipt=json.loads((ROOT/(name+'.json')).read_text());out=ROOT/(name+'.stdout')"
after="name=item['name'];readname=name+'-readback-recovery-v1' if name=='official-unequal-neg-gauge-cg-warm' else name\n        receipt=json.loads((ROOT/(readname+'.json')).read_text());out=ROOT/(readname+'.stdout')"
assert source.count(before)==1
source=source.replace(before,after)
before="'all_input_charge_words_preserved':True,'max_absolute_charge_sum_e':max_neutrality,"
after="'all_input_charge_words_preserved':True,'max_absolute_charge_sum_e':max_neutrality,\n        'readback_record_recovery':json.loads((ROOT/'READBACK_RECOVERY_VALIDATION.json').read_text()),"
assert source.count(before)==1
source=source.replace(before,after)
with (R/'analyze_v2.py').open('x',encoding='utf-8',newline='\n') as f:f.write(source)
G.run('postsolve-analysis-v2',[sys.executable,'-B',R/'analyze_v2.py'],300,cwd=R)
