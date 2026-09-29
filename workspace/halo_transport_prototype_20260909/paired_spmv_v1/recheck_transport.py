"""Read-only actual-output regression against the preceding transport test."""
import hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
PREVIOUS=ROOT.parent/'v1'

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
 out=ROOT/'transport-recheck-v1';out.mkdir()
 result={'status':'FAIL'}
 try:
  evidence=ROOT/'device-evidence-v1'
  manifest=json.loads((evidence/'retrieval_manifest.json').read_text())
  for name,entry in manifest.items():
   p=evidence/name
   assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
  package=ROOT/'package-v1/package.tar.gz'
  assert sha(package)=='9cc6cd932ef694017ada328c2a82a00a79378cabf4dd2f95c9f010b3432477e7'
  pm=json.loads((evidence/'package_manifest.json').read_text())
  for name,entry in pm['files'].items():
   p=evidence/name;assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],name
  current_path=evidence/'runtime-output/raw.npz'
  previous_path=PREVIOUS/'device-evidence-v1/runtime-output/raw.npz'
  assert sha(previous_path)=='fd12e4b863f95267fb84d2ce45a1136f06548c9b5f8d4dfa5c77a8f4a2182fcf'
  with np.load(previous_path,allow_pickle=False) as z:old={k:z[k] for k in z.files}
  with np.load(current_path,allow_pickle=False) as z:new={k:z[k] for k in z.files}
  assert len(old)==8 and len(new)==13
  records={}
  for name,a in old.items():
   b=new[name]
   assert a.dtype==b.dtype and a.shape==b.shape
   mismatches=int(np.count_nonzero(a.view(np.uint32)!=b.view(np.uint32)))
   records[name]={'u32_words':a.size,'mismatches':mismatches}
   assert mismatches==0,name
  result.update(status='PASS_UNCHANGED_TRANSPORT_OUTPUTS',arrays=records,
                unchanged_transport_words=sum(r['u32_words'] for r in records.values()),
                all_returned_words=sum(a.size for a in new.values()),
                retrieved_files_verified=len(manifest),packaged_files_verified=len(pm['files']),
                current_raw_sha256=sha(current_path),previous_raw_sha256=sha(previous_path),
                scope='Actual previous/current simulator readback regression and file identity; no timing or physical execution.')
 except Exception as exc:result['error']=repr(exc)
 with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
 print(json.dumps(result,indent=2))
 return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
