"""Complete additive custody for eight studies; preserve every regular file."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import time
import zipfile

ROOT=Path(__file__).resolve().parent;W=ROOT.parent
STUDIES=['openmm_cg_exit_probe_20261002_v1','openmm_reference_repair_20261002_v1',
         'openmm_planar_scaling_20261002_v1','openmm_official_platforms_20261002_v1',
         'openmm_official_reference_20261002_v2','openmm_static_response_20261002_v1',
         'openmm_contract_artifact_20261002_v1','openmm_full_lattice_oracle_20261002_v1']
END=dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()

def main():
    started=time.monotonic();now=dt.datetime.now(dt.timezone.utc)
    assert (END-now).total_seconds()>3600,'Full packaging, publication and closure reserve'
    assert (W/STUDIES[5]/'RESULTS.json').exists()
    assert json.loads((W/STUDIES[6]/'QUALIFICATION.json').read_text())['same_host_portability_test_passed']
    assert (W/STUDIES[3]/'TERMINAL_SCOPE.json').exists()
    full=json.loads((W/STUDIES[7]/'RESULTS.json').read_text())
    assert full['all_operator_qualification_passed'] and full['counts']['endpoints']==324
    assert shutil.disk_usage(ROOT).free>14*1024**3
    restore=W/'conp_native_publication_20261002_v1/restore.py'
    assert not (ROOT/'restore.py').exists();shutil.copyfile(restore,ROOT/'restore.py')
    rows=[];blobs={};stats={}
    for study in STUDIES:
        paths=sorted(p for p in (W/study).rglob('*') if p.is_file());assert paths
        for p in paths:
            assert not p.is_symlink();s=p.stat();h=sha(p)
            rows.append({'path':p.relative_to(W).as_posix(),'bytes':s.st_size,'sha256':h})
            blobs.setdefault(h,p);stats[p]=(s.st_size,s.st_mtime_ns)
            assert time.monotonic()-started<1500
        print(json.dumps({'study':study,'files':len(paths)}),flush=True)
    manifest={'schema':1,'utc':now.isoformat(),'studies':STUDIES,'logical_files':len(rows),
              'logical_bytes':sum(r['bytes'] for r in rows),'unique_blobs':len(blobs),'files':rows,
              'scope':'Every regular file in these eight completed study directories, including source archives, both source trees, native builds, compiler caches, failed preparations, the blocked CPU attempt, all original and repaired outputs, full-vector independent analysis, protocols and analysis. No exclusions within those directories. Earlier wheel/toolchain dependencies are preserved by the prior complete native-static Release. Windows OS and installed host Python are not bundled.',
              'dependencies':{'prior_release':'https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1',
                              'prior_archive_sha256':'cd847a4698e0de901a7d1c51c097bafe0dea8fa22d3b688a9f739426df5601be'}}
    with (ROOT/'MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    archive=ROOT/'openmm-stopping-contract-complete-v1.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        for p in [ROOT/'MANIFEST.json',ROOT/'restore.py',Path(__file__)]:z.write(p,p.name)
        for index,(digest,p) in enumerate(sorted(blobs.items())):
            s=p.stat();assert (s.st_size,s.st_mtime_ns)==stats[p]
            z.write(p,'blobs/'+digest)
            if index%1500==0:print(json.dumps({'unique_payloads_packed':index}),flush=True)
            assert time.monotonic()-started<1500 and archive.stat().st_size<1900*1024**2
    for p,expected in stats.items():
        s=p.stat();assert (s.st_size,s.st_mtime_ns)==expected,'Source changed while packaging'
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist())==len(blobs)+3
        for digest in blobs:
            h=hashlib.sha256()
            with z.open('blobs/'+digest) as f:
                while b:=f.read(1024*1024):h.update(b)
            assert h.hexdigest()==digest
            assert time.monotonic()-started<1800
    receipt={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'ALL_UNIQUE_PAYLOAD_BYTES_VERIFIED',
             'archive':archive.name,'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),
             'manifest_sha256':sha(ROOT/'MANIFEST.json'),'logical_files':len(rows),'logical_bytes':manifest['logical_bytes'],
             'unique_blobs_verified':len(blobs),'seconds':time.monotonic()-started,
             'scope':manifest['scope'],'claim_limit':'Byte custody, not fresh-machine scientific reproduction or publication readiness'}
    with (ROOT/'ARCHIVE_RECEIPT.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt),flush=True)

if __name__=='__main__':main()
