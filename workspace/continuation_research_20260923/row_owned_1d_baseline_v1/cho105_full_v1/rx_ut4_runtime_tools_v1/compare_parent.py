"""Saved non-clock comparison is separate from independent endpoint acceptance."""
import hashlib,json
from pathlib import Path
import numpy as np
def need(v,s):
 if not v:raise ValueError(s)
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def compare_arrays(old,new):
 need(set(old)==set(new),'Identical full capture inventory')
 excluded=sorted(n for n in old if n.endswith(('_time_words','_pilot_time','_aux_time')))
 need(len(excluded)==2,'Exactly operator and resident clocks excluded')
 equal=[];different=[]
 for n in sorted(set(old)-set(excluded)):
  a,b=old[n],new[n];need(a.shape==b.shape and a.dtype==b.dtype,'Matched non-clock array ABI')
  (equal if np.array_equal(a,b) else different).append(n)
 return dict(all_nonclock_parent_words_equal=not different,equal_arrays=equal,different_arrays=different,
  excluded_clock_arrays=excluded,endpoint_acceptance_substituted=False,timing_compared=False,
  whole_trajectory_replayed=False)
def compare(folder,capture,here):
 here=Path(here);binding=json.loads((here/'source-binding.json').read_bytes());arm=binding['arm'];cho=here.parents[1]
 old=cho/('abi6_uninstrumented_source_v1' if arm=='abi6' else 'centered_auxiliary_source_v1')
 raw=(old/'native-final-audit-v1/result.json').read_bytes();need(ident(raw)['sha256']==binding['parent_final_sha256'],'Actual accepted parent final')
 final=json.loads(raw);need(final['native_endpoint_accepted'] is True and final['all_results_acknowledged'] is True,'Parent acceptance/custody')
 control=old/'runtime_control_v1';ret=control/'runtime-v1/retrieved'
 receipt_raw=(ret/'retrieval-manifest.json').read_bytes();need(ident(receipt_raw)['sha256']==final['runtime_receipt_sha256'],'Parent receipt')
 receipt=json.loads(receipt_raw);ack=json.loads((control/'acknowledgement-v1/result.json').read_bytes())
 need(ack['receipt_sha256']==final['runtime_receipt_sha256'] and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['all_jobs_received'] is True,'Exact parent ACK')
 p=ret/'output/capture.npz';oldraw=p.read_bytes();need(ident(oldraw)==receipt['files']['output/capture.npz'],'Parent capture authenticated')
 newraw=(Path(folder)/'capture.npz').read_bytes();need(ident(newraw)=={k:capture[k] for k in ('bytes','sha256')},'Current capture identity')
 def arrays(path):
  with np.load(path,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
 result=compare_arrays(arrays(p),arrays(Path(folder)/'capture.npz'))
 result.update(parent_final_sha256=binding['parent_final_sha256'],parent_runtime_receipt_sha256=final['runtime_receipt_sha256'],
  parent_capture=ident(oldraw),current_capture=ident(newraw),comparison_is_not_new_numerical_acceptance=True)
 return result
