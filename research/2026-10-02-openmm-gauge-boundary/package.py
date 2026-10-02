"""Additive complete custody for twelve completed follow-up study directories."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import time
import zipfile
R=Path(__file__).resolve().parent;W=R.parent
STUDIES=['openmm_official_response_challenge_20261002_v1','openmm_upstream_review_20261002_v1',
 'openmm_upstream_static_regression_20261002_v1','openmm_native_residual_readback_20261002_v1',
 'local_log_integrity_20261002_v1','openmm_water_response_20261002_v1','openmm_gauge_factorial_20261002_v1',
 'openmm_cg_gauge_replay_20261002_v1','openmm_gauge_alpha_intervention_20261002_v1',
 'openmm_prospective_boundary_20261002_v1','openmm_warm_pair_artifact_20261002_v1','openmm_followup_synthesis_20261002_v1']
END=dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def write(name,value):
    with (R/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
def main():
    start=time.monotonic();now=dt.datetime.now(dt.timezone.utc)
    assert (END-now).total_seconds()>3900 and shutil.disk_usage(R).free>16*1024**3
    validation=json.loads((W/STUDIES[-1]/'RELEASE_INPUT_VALIDATION.json').read_text(encoding='utf-8'))
    assert validation['native_distinct_responses']==504 and validation['water_endpoints']==0
    assert json.loads((W/STUDIES[-2]/'QUALIFICATION.json').read_text(encoding='utf-8'))['same_host_public_api_qualification_passed']
    for name,source in [('restore.py',W/'conp_native_publication_20261002_v1/restore.py'),
        ('PREVIOUS_PUBLICATION_RECEIPT.json',W/'openmm_stopping_publication_20261002_v1/PUBLICATION_RECEIPT.json')]:
        target=R/name;assert not target.exists();shutil.copyfile(source,target);assert sha(source)==sha(target)
    rows=[];blobs={};stats={}
    for study in STUDIES:
        paths=sorted(p for p in (W/study).rglob('*') if p.is_file());assert paths
        for p in paths:
            assert not p.is_symlink();s=p.stat();h=sha(p)
            rows.append({'path':p.relative_to(W).as_posix(),'bytes':s.st_size,'sha256':h})
            blobs.setdefault(h,p);stats[p]=(s.st_size,s.st_mtime_ns)
            assert time.monotonic()-start<1500
        print(json.dumps({'study':study,'files':len(paths)}),flush=True)
    manifest={'schema':1,'utc':now.isoformat(),'studies':STUDIES,'logical_files':len(rows),
      'logical_bytes':sum(r['bytes'] for r in rows),'unique_blobs':len(blobs),'files':rows,
      'scope':'Every regular file in the twelve named completed study directories, without exclusions: code, raw vectors and gradients, binaries, preparation failures, blocked water study, malformed and recovered readback, prospective protocol and repetitions, algebraic diagnostics, standalone artifact and review drafts. The publication-control directory and unrelated workspace files are not represented as study payloads. OS, installed host Python and caches outside the named studies are not bundled.',
      'dependencies':[
       {'release':'https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-stopping-contract-20261002-v1','archive':'openmm-stopping-contract-complete-v1.zip','sha256':'0185bee5584bd6ac5d85a2b7b47cc9774a5f6b96fa9bee2a878cf40e3d7bbb20','role':'Pinned source, isolated causal repair, original static-response outputs, exact checker and direct-Ewald studies.'},
       {'release':'https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1','sha256':'cd847a4698e0de901a7d1c51c097bafe0dea8fa22d3b688a9f739426df5601be','role':'Existing official wheel/site and compiler/toolchain dependencies; also earlier legacy/modern native controls.'}]}
    write('MANIFEST.json',manifest)
    archive=R/'openmm-gauge-boundary-complete-v1.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        for p in [R/'MANIFEST.json',R/'restore.py',Path(__file__),R/'PREVIOUS_PUBLICATION_RECEIPT.json']:z.write(p,p.name)
        for i,(digest,p) in enumerate(sorted(blobs.items())):
            s=p.stat();assert (s.st_size,s.st_mtime_ns)==stats[p];z.write(p,'blobs/'+digest)
            if i%250==0:print(json.dumps({'unique_payloads_packed':i}),flush=True)
            assert time.monotonic()-start<1500 and archive.stat().st_size<1900*1024**2
    for p,expected in stats.items():
        s=p.stat();assert (s.st_size,s.st_mtime_ns)==expected,'Study changed during freeze'
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist())==len(blobs)+4
        for digest,p in blobs.items():
            h=hashlib.sha256();size=0
            with z.open('blobs/'+digest) as f:
                while b:=f.read(1024*1024):h.update(b);size+=len(b)
            assert h.hexdigest()==digest and size==p.stat().st_size
            assert time.monotonic()-start<1800
    receipt={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'ALL_UNIQUE_PAYLOAD_BYTES_VERIFIED',
      'archive':archive.name,'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'manifest_sha256':sha(R/'MANIFEST.json'),
      'logical_files':len(rows),'logical_bytes':manifest['logical_bytes'],'unique_blobs_verified':len(blobs),'seconds':time.monotonic()-start,
      'scope':manifest['scope'],'claim_limit':'Full custody of named studies, not every workspace file, fresh-machine scientific reproduction or publication readiness.'}
    write('ARCHIVE_RECEIPT.json',receipt);print(json.dumps(receipt),flush=True)
    small=W/'openmm_warm_pair_artifact_20261002_v1'
    files=['README.md','reproduce.py','contracts.py','test_contracts.py','requirements.txt','QUALIFICATION.json']
    minimal={'schema':1,'scope':'Six small review/reproducer files. Raw charge vectors and all experiments are in the complete archive, not this minimal ZIP.',
       'files':[{'path':f,'bytes':(small/f).stat().st_size,'sha256':sha(small/f)} for f in files]}
    write('MINIMAL_MANIFEST.json',minimal);mini=R/'openmm-warm-pair-minimal-v1.zip'
    with zipfile.ZipFile(mini,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(R/'MINIMAL_MANIFEST.json','MINIMAL_MANIFEST.json')
        for name in files:z.write(small/name,name)
    with zipfile.ZipFile(mini) as z:
        assert len(z.infolist())==7
        for row in minimal['files']:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']
    write('MINIMAL_RECEIPT.json',{'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'archive':mini.name,'archive_bytes':mini.stat().st_size,
      'archive_sha256':sha(mini),'all_six_payloads_verified':True,'scope':minimal['scope']})
if __name__=='__main__':main()
