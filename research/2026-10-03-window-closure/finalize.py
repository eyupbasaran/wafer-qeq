"""Run once after 13:00 Istanbul; preserve intent before the guard mutation."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
WORK=HERE.parent
STUDY=WORK/'research_1300_20261003_v1'
PUBLICATION=WORK/'openmm_cpu_md_publication_20261003_v1'

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def save(path,value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2)

def main():
    assert dt.datetime.now(dt.timezone.utc)>=dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc),'Deadline has not arrived'
    assert json.loads((STUDY/'CURRENT_STATE.json').read_text())['active_local_runner'] is None
    capture=HERE/'finalization-v1'
    assert not capture.exists(),'Uncertain/already attempted closure: inspect, never blindly retry'
    published=json.loads((PUBLICATION/'PUBLICATION_RECEIPT.json').read_text())
    assert published['status']=='PRIVATE_UPLOAD_AND_SERVER_DIGESTS_VERIFIED'
    archive=json.loads((PUBLICATION/'ARCHIVE_RECEIPT.json').read_text())
    assert sha(PUBLICATION/archive['archive'])==archive['archive_sha256']
    manifest=json.loads((PUBLICATION/'MANIFEST.json').read_text())
    assert sha(PUBLICATION/'MANIFEST.json')==archive['manifest_sha256']
    pinned={r['source']:r['sha256'] for r in manifest['files']}
    critical=['production_md_comparison_v2.json','mobile_1ps_comparison_v1.json',
              'saline_md_comparison_v1.json','uniform_metal_md_comparison_v1.json',
              'practical_comparison_v1.json','zero_work_comparison_v1.json',
              'scale_thread_comparison_v1.json','manuscript_v1.tex']
    critical_hashes={name:sha(STUDY/name) for name in critical}
    assert all(value==pinned['research_1300_20261003_v1/'+name] for name,value in critical_hashes.items())
    stages=[]
    exceptions=[]
    for cap in sorted(STUDY.glob('*-capture')):
        retrieval=cap/'retrieval.json'
        if not retrieval.exists():
            assert cap.name=='cpu-cold-zero-v1-capture'
            error=(cap/'stderr.txt').read_text()
            assert 'FileNotFoundError' in error and '/dev/shm/qeq-openmm-20261003-v1/cpu-cold-zero-v1' in error
            exceptions.append({'capture':cap.name,'kind':'recorded_prelaunch_namespace_error',
                               'stderr_sha256':sha(cap/'stderr.txt'),'no_relaunch':True})
            continue
        result=json.loads((cap/'result.json').read_text())
        assert result['returncode']==0 and not result['uncertain'],cap.name
        identity=cap/'files/identity.json'
        assert identity.is_file(),cap.name
        rows=json.loads(retrieval.read_text())
        assert sha(identity)==rows['identity.json']['sha256']
        stages.append({'stage':cap.name.removesuffix('-capture'),
                       'identity':json.loads(identity.read_text()),'identity_sha256':sha(identity),
                       'local_retrieval_sha256':sha(retrieval)})
    receipt={'schema':'october3-local-preservation-receipt-v1','utc':dt.datetime.now(dt.timezone.utc).isoformat(),
       'job':'openmm-linux-20261003-v1','archive':archive,'private_release_url':published['release_url'],
       'critical_hashes':critical_hashes,'retrieved_stage_identities':stages,'prelaunch_exceptions':exceptions,
       'scope':'Every saved-stage transfer receipt and process identity; frozen archive rehashed and eight critical files matched. No scientific rerun, full recurrence replay or claim that every attempted experiment succeeded. Explicitly omitted object intermediates remain remote.'}
    raw=json.dumps(receipt,indent=2).encode()
    payload={'receipt':receipt,'receipt_text':raw.decode(),'receipt_sha256':hashlib.sha256(raw).hexdigest()}
    source=('PAYLOAD = '+repr(payload)+'\n'+(HERE/'remote_finalize.py').read_text()).encode()
    config=json.loads((WORK/'vm_control_20260914/config.json').read_text())
    command=['C:/Windows/System32/OpenSSH/ssh.exe','-o','BatchMode=yes','-o','ConnectionAttempts=1',
        '-o','ConnectTimeout=10','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
        '-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2','-i',config['ssh_key'],
        config['ssh_user']+'@13.49.240.46','python3 -']
    capture.mkdir()
    save(capture/'intent.json',{'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'command':command,
       'source_sha256':hashlib.sha256(source).hexdigest(),'timeout_seconds':140,'automatic_retry':False})
    with (capture/'source.py').open('xb') as f:
        f.write(source)
    with (HERE/'PRESERVATION_RECEIPT.json').open('xb') as f:
        f.write(raw)
    with (capture/'stdout.txt').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
        try:
            done=subprocess.run(command,input=source,stdout=out,stderr=err,timeout=140)
            result={'returncode':done.returncode,'uncertain':done.returncode!=0}
        except subprocess.TimeoutExpired:
            result={'returncode':None,'uncertain':True,'timeout':True}
    save(capture/'result.json',result)
    if result['uncertain']:
        raise SystemExit('Closure outcome uncertain. Observe current guard/process state; never repeat finish/received blindly. Keep shutdown unarmed.')
    rows=[json.loads(line) for line in (capture/'stdout.txt').read_text().splitlines()]
    final=rows[-1]
    assert final['phase']=='FINAL' and final['receipt_sha256']==payload['receipt_sha256']
    final.update({'archive_rehashed_at_closure':True,'critical_files_matched':len(critical),
                  'retrieved_stage_identities_checked':len(stages),'prelaunch_exceptions':exceptions,
                  'window_ended':True,'deadline_utc':'2026-10-03T10:00:00Z'})
    save(HERE/'CLOSURE.json',final)
    print(json.dumps({k:v for k,v in final.items() if k!='guard'},indent=2))

if __name__=='__main__':
    main()
