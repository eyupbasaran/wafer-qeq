import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
R=Path(__file__).resolve().parent;W=R.parent
s=importlib.util.spec_from_file_location('guard_v2',W/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(s);s.loader.exec_module(G);G.ROOT=R;G.END=dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>3900 and shutil.disk_usage(R).free>14*1024**3
    archive=json.loads((R/'ARCHIVE_RECEIPT.json').read_text(encoding='utf-8'));path=R/archive['archive']
    assert sha(path)==archive['archive_sha256'];dest=R/'restored-complete-v1';assert not dest.exists()
    with (R/'RESTORATION_ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),
        'archive_sha256':archive['archive_sha256'],'destination':str(dest),'whole_reserve_seconds':3900,
        'stages_seconds':{'restore':600,'exact_word_audit':600,'unit_tests':30,'restored_reproducer':180,'verify':90,'publication_closure':2400},
        'science_scope':'No new prospective science. Five static official API calls qualify restored artifact code against the existing already permitted wheel. No newly restored binary, blocked plugin or water executable is run.'},f,indent=2)
    G.run('restore-complete',[sys.executable,'-B',R/'restore.py',path,'--destination',dest],600,cwd=R)
    manifest=json.loads((R/'MANIFEST.json').read_text(encoding='utf-8'))
    for row in manifest['files']:
        p=dest/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
    G.run('exact-restored-gradient-audit',[sys.executable,'-B',R/'exact_restored_gradient_audit.py',dest],600,cwd=R)
    small=dest/'openmm_warm_pair_artifact_20261002_v1'
    G.run('restored-unit-tests',[sys.executable,'-B',small/'test_contracts.py'],30,cwd=small)
    output=R/'restored-reproducer-result.json'
    G.run('restored-reproducer',[sys.executable,'-B',small/'reproduce.py','--n','100','--site',W/'openmm_static_control_20261002_v1/site','--output',output],180,cwd=small)
    original=json.loads((small/'n100-result.json').read_text(encoding='utf-8'));current=json.loads(output.read_text(encoding='utf-8'))
    assert current==original,'Restored reproducer differs; do not silently change scope or retry'
    exact=json.loads((R/'EXACT_GRADIENT_WORD_AUDIT.json').read_text(encoding='utf-8'))
    result={'utc':G.now().isoformat(),'status':'COMPLETE_RESTORATION_AND_EXACT_WORD_RECONCILIATION_PASSED',
        'manifest_files_restored_and_hashed':len(manifest['files']),'logical_bytes':manifest['logical_bytes'],
        'archive_sha256':archive['archive_sha256'],'exact_gradient_vectors':exact['distinct_response_vectors'],
        'exact_gradient_components':exact['raw_gradient_components'],'exact_classification_counts':exact['exact_classification_counts'],
        'restored_code_unit_tests':10,'restored_public_api_output_identical':True,'restored_reproducer_charge_calls':5,
        'restored_reproducer_output_sha256':sha(output),'exact_word_audit_sha256':sha(R/'EXACT_GRADIENT_WORD_AUDIT.json'),
        'scope':'All named-study archive bytes restored and checked. Restored Python code exercised under the same host and existing official wheel; no fresh OS, environment installation, restored native executable, production platform or external reproduction.'}
    with (R/'RESTORATION_AUDIT.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)
if __name__=='__main__':main()
