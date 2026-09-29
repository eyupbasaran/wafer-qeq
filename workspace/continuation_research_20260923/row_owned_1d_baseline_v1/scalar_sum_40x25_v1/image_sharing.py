"""Host-admission-only successor: stored ELF images are not logical PE count."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE/'candidate-v1'
PARENT_SHA='e5287285eb0735769d05f2a17017f7c24896f8adcc32a56ab5e93366958610ca'
EDITS=(("mem['stored_compute_images']==1000 and mem['max_low_memory_end']<=48128",
        "1<=mem['stored_compute_images']<=1000 and mem['max_low_memory_end']<=48128"),
       ("1001<=len(expected)<5000","2<=len(expected)<5000"),
       ("'1000 ELF memory gate/reserve'","'Every stored ELF memory/reserve; logical PE coverage remains runtime-only'"))
def need(v,label):
    if not v:raise ValueError(label)
def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def packet():
    raw=(PARENT/'manifest.json').read_bytes();need(item(raw)['sha256']==PARENT_SHA,'Pinned original SUM candidate')
    m=json.loads(raw);files={}
    for n,w in m['sources'].items():
        raw=(PARENT/'source'/n).read_bytes();need(item(raw)==w,'Frozen source '+n);files['source/'+n]=raw
    for n,w in m['host_files'].items():
        raw=(PARENT/n).read_bytes();need(item(raw)==w,'Frozen host '+n);files[n]=raw
    text=files['driver.py'].decode()
    for a,b in EDITS:need(text.count(a)==1,'Single host-admission anchor');text=text.replace(a,b,1)
    files['driver.py']=text.encode();compile(text,'shared-image-driver','exec')
    m.update(source_parent_manifest_sha256=PARENT_SHA,host_admission_parent_manifest_sha256=PARENT_SHA,
        source_parent_sources=m['sources'],changed_source_files=[],unchanged_source_file_count=4,
        changed_host_files=['driver.py'],host_files={n:item(v) for n,v in files.items() if not n.startswith('source/')},
        image_sharing_admission=dict(min_stored_compute_images=1,max_stored_compute_images=1000,
            every_stored_image_must_pass_static_gate=True,logical_PE_coverage_from_image_names=False,
            logical_PE_coverage_requires_complete_runtime_readback=True),
        generator=item(Path(__file__).read_bytes()),tests=item((HERE/'test_image_sharing.py').read_bytes()))
    files['manifest.json']=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode();return files
def main():
    v=json.loads((HERE/'image-sharing-tests-v1/result.json').read_text())
    need(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None,'Bounded host-admission regressions')
    out=HERE/'candidate-v2';need(not out.exists(),'Exclusive successor candidate');files=packet();out.mkdir()
    for name,raw in files.items():
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    print(json.dumps(dict(status='PASS_LOCAL_HOST_ADMISSION_SUCCESSOR_ONLY',manifest=item(files['manifest.json']))))
if __name__=='__main__':main()
