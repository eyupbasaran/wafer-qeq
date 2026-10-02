"""Lossless complete file snapshot, content-addressed to deduplicate builds."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import time
import zipfile
ROOT=Path(__file__).resolve().parent;W=ROOT.parent
STUDIES=[
'conp_neutrality_feasibility_20261002_v1','conp_native_reproduction_20261002_v1',
'conp_pcg_state_reproduction_20261002_v1','conp_lammps_native_20261002_v1',
'conp_stopping_invariance_20261002_v1','conp_fixedcharge_readback_20261002_v1',
'conp_native_heldout_20261002_v1','conp_endpoint_capture_20261002_v1',
'conp_heldout_force_readback_20261002_v1','conp_heldout_force_readback_20261002_v2',
'conp_setup_force_repair_20261002_v1','openmm_static_control_20261002_v1',
'openmm_static_oracle_20261002_v2','conp_gauge_invariance_20261002_v1']
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def main():
    started=time.monotonic();assert shutil.disk_usage(ROOT).free>12*1024**3
    assert dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat('2026-10-02T07:00:00+00:00')
    files=[];blobs={};stats={};total=0
    for study in STUDIES:
        paths=sorted(p for p in (W/study).rglob('*') if p.is_file())
        assert paths
        for p in paths:
            assert not p.is_symlink();s=p.stat();digest=sha(p)
            row={'path':p.relative_to(W).as_posix(),'bytes':s.st_size,'sha256':digest}
            files.append(row);blobs.setdefault(digest,p);stats[p]=(s.st_size,s.st_mtime_ns);total+=s.st_size
            assert time.monotonic()-started<1500
        print(json.dumps({'inventoried':study,'files':len(paths),'unique_blobs_so_far':len(blobs)}),flush=True)
    manifest={'schema':1,'utc':now(),'scope':'Every regular file in the 14 listed study directories, including toolchains, caches, failed builds, all native binaries, source archives, logs, inputs and all positive/negative outcomes. No exclusions within those directories. Does not include the Windows OS, installed host Python, other studies or unrelated user files.','studies':STUDIES,'logical_files':len(files),'logical_bytes':total,'unique_blobs':len(blobs),'files':files}
    with (ROOT/'MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
    archive=ROOT/'conp-native-static-complete-v1.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        z.write(ROOT/'MANIFEST.json','MANIFEST.json')
        z.write(Path(__file__),'package.py')
        z.write(ROOT/'restore.py','restore.py')
        for index,(digest,p) in enumerate(sorted(blobs.items())):
            s=p.stat();assert (s.st_size,s.st_mtime_ns)==stats[p]
            z.write(p,'blobs/'+digest)
            if index%2000==0:print(json.dumps({'packed_unique_blobs':index,'elapsed_seconds':time.monotonic()-started}),flush=True)
            assert time.monotonic()-started<1500 and archive.stat().st_size<1900*1024**2
    for p,(size,mtime) in stats.items():
        s=p.stat();assert (s.st_size,s.st_mtime_ns)==(size,mtime),'source changed during packaging: '+str(p)
    checked=0
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist())==len(blobs)+3
        for digest in blobs:
            with z.open('blobs/'+digest) as f:
                h=hashlib.sha256()
                while b:=f.read(1024*1024):h.update(b)
            assert h.hexdigest()==digest;checked+=1
            assert time.monotonic()-started<1800
    receipt={'utc':now(),'status':'ALL_UNIQUE_PAYLOAD_BYTES_VERIFIED','archive':archive.name,'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'manifest_sha256':sha(ROOT/'MANIFEST.json'),'logical_files':len(files),'logical_bytes':total,'unique_blobs_verified':checked,'seconds':time.monotonic()-started,'archive_scope':manifest['scope'],'scientific_claim':'Byte custody only; scientific results and limitations remain in original records. No solver rerun, external replication or publication readiness implied.'}
    with (ROOT/'ARCHIVE_RECEIPT.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()
