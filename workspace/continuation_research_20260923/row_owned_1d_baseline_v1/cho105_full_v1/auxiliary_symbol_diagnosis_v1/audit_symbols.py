"""Actual stored ELF function-symbol accounting; no disassembly or new compilation."""
import hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;CHO=HERE.parent
HELPER=CHO/'outlined_aux_launch_source_v1/static_comparison_v1/audit.py'
HELPER_SHA='d3a4744f6848da1be1a9ab25c0b853c907b13bfa793365a5dbd1d4568a8dda4b'
CASES={
 'uncentered_abi8':('paired_auxiliary_source_v1','f9e9115f2f4e8f7c17d45665b505d4b118195b009c8e181a6a54532f8b21ba6e','193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946','PASS_COMPILED_CHO105_PAIRED_AUXILIARY'),
 'centered_abi8':('centered_auxiliary_source_v1','5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8','8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb','PASS_COMPILED_CHO105_CENTERED_AUXILIARY'),
 'uninstrumented_abi6':('abi6_uninstrumented_source_v1','138d60653f92a098bc189bb8b6c29040dc4618edbe2a37fdfcf4239258f25be7','ba325c014398fae2f67e1a1b45cb9c0a8274136730d66dbfdff1059b7b3037b8','PASS_COMPILED_CHO105_ABI6_UNINSTRUMENTED_SOLVER')}
def functions(data):
 h=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
 rows=[struct.unpack_from('<IIQQQQIIQQ',data,h[5]+j*h[10]) for j in range(h[11])];out={}
 for r in rows:
  if r[1]!=2:continue
  t=rows[r[6]];strings=data[t[4]:t[4]+t[5]]
  for o in range(r[4],r[4]+r[5],r[9]):
   n,info,other,shndx,value,size=struct.unpack_from('<IBBHQQ',data,o)
   if info&15!=2:continue
   name=strings[n:].split(b'\0',1)[0].decode()
   if name in out:raise ValueError('Duplicate function symbol '+name)
   section=rows[shndx]
   if not section[3]<=value<=value+size<=section[3]+section[5]:raise ValueError('Function section bounds '+name)
   offset=section[4]+value-section[3];payload=data[offset:offset+size]
   out[name]=dict(address=value,bytes=size,section=shndx,sha256=hashlib.sha256(payload).hexdigest())
 return out
def main():
 raw=HELPER.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=HELPER_SHA:raise ValueError('Pinned independent custody/ELF helper')
 spec=importlib.util.spec_from_file_location('actual_symbol_custody',HELPER);a=importlib.util.module_from_spec(spec);exec(compile(raw,str(HELPER),'exec'),a.__dict__)
 out=HERE/'result-v1';a.need(not out.exists(),'Exclusive symbol audit')
 results={}
 for label,(directory,receipt,candidate,status) in CASES.items():
  proof=a.admit(CHO/directory/'compile_control_v1',receipt,candidate,status)
  images={x['file']:x for x in proof['memory']['images']};owners=[]
  for entry in proof['initialized']['images']:
   file=entry['file'];data=a.raw(proof['root']/'build'/file);symbols=functions(data)
   section=next(x for x in images[file]['allocated_low_sections'] if x['name']=='.text')
   owners.append(dict(owner=entry['owner'],file=file,text_bytes=section['bytes'],low_memory_end=images[file]['low_memory_end'],functions=symbols))
  names=sorted({name for row in owners for name in row['functions']})
  summary={n:dict(PEs_with_symbol=sum(n in row['functions'] for row in owners),
   min_bytes=min(row['functions'][n]['bytes'] for row in owners if n in row['functions']),
   max_bytes=max(row['functions'][n]['bytes'] for row in owners if n in row['functions'])) for n in names}
  source=a.raw(proof['root']/'source/kernel.csl').decode()
  calls={n:len(re.findall(r'\b'+n+r'\(',source))-1 for n in ('checked','fp_add','fp_mul','aux_dot','aux_dot_pair','aux_sum_done') if re.search(r'\bfn '+n+r'\(',source)}
  results[label]=dict(receipt_sha256=receipt,candidate_manifest_sha256=candidate,max_compute_text_bytes=max(x['text_bytes'] for x in owners),
   max_compute_low_memory_end=max(x['low_memory_end'] for x in owners),function_summary=summary,owners=owners,
   lexical_source_call_sites=calls,lexical_call_sites_are_not_machine_code_duplication_counts=True)
 result=dict(status='PASS_AUTHENTICATED_35PE_SYMBOL_ACCOUNTING',variants=results,
  evidence_type='ELF STT_FUNC extents and exact source calls; no instruction-level disassembly attribution',
  absent_symbol_does_not_quantify_inlined_bytes=True,compiler_invocations=0,SDK_invocations=0,network_connections=0,
  six_KiB_saving_predicted=False,inputs={str(p):v for p,v in a.TRACK.items()})
 for p,pin in a.TRACK.items():a.need(a.identity(p.read_bytes())==pin,'Stable source/ELF input')
 out.mkdir()
 with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
 for label,r in results.items():print(json.dumps(dict(variant=label,max_text=r['max_compute_text_bytes'],max_low_end=r['max_compute_low_memory_end'],
  focus={n:r['function_summary'].get(n) for n in ('barrier_done','aux_launch_h','aux_dot','aux_dot_pair','aux_sum_done','checked','fp_add','fp_mul','pilot_inspect')}),indent=2))
if __name__=='__main__':main()
