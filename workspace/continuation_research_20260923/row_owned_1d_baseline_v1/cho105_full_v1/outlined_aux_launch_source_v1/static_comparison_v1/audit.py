"""Read-only matched ELF section audit; no compiler, simulator or network."""
import hashlib,importlib.util,json,struct,sys
from pathlib import Path,PurePosixPath
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;CHO=HERE.parents[1]
PARENT=CHO/'paired_auxiliary_source_v1/compile_control_v1'
CHILD=HERE.parent/'compile_control_v1'
OLD_SHA='f9e9115f2f4e8f7c17d45665b505d4b118195b009c8e181a6a54532f8b21ba6e'
NEW_SHA='45157e766bc05adeb2594485f95a27114735f5b8ef269b1e12b71593dc71c3b8'
OLD_CANDIDATE='193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946'
NEW_CANDIDATE='0cb5d5433f96878d02545f6270a529925b4ff92dd455ba3d7ff0808da30326f4'
PARAMS=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
TRACK={}
def need(v,s):
 if not v:raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def raw(p):
 p=Path(p);need(p.is_file() and not p.is_symlink(),'Regular input '+str(p));b=p.read_bytes();rec=identity(b)
 if p in TRACK:need(TRACK[p]==rec,'Immutable reread '+str(p))
 TRACK[p]=rec;return b
def read(p):return json.loads(raw(p))
def module(p,name):
 b=raw(p);m=importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,p));exec(compile(b,str(p),'exec'),m.__dict__);return m
def admit(base,receipt_sha,candidate_sha,status):
 root=base/'attempt-v1/retrieved';rraw=raw(root/'retrieval-manifest.json');need(identity(rraw)['sha256']==receipt_sha,'Explicit closed receipt')
 rec=json.loads(rraw);need(rec['returncode']==0 and rec['guard_phase']=='awaiting_results' and rec['shutdown_armed'] is False,'Completed compile receipt')
 actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
 need(actual==set(rec['files'])|{'retrieval-manifest.json'},'Closed returned inventory')
 for n,pin in rec['files'].items():
  p=PurePosixPath(n);need(not p.is_absolute() and '..' not in p.parts and '\\' not in n,'Safe receipt path')
  need(identity(raw(root/n))==pin,'Every returned byte '+n)
 result=read(base/'attempt-v1/result.json');ack=read(base/'acknowledgement-v1/result.json')
 need(result['receipt_sha256']==receipt_sha and result['operation_returncode']==0 and result['status']=='PASS_COMPLETE_RETRIEVAL','Retrieved completed operation')
 for n,v in dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=receipt_sha,returncode=0,
  acknowledged_operation_status=status,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=0,
  remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
  shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None).items():
  need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact acknowledged compile '+n)
 op=read(root/'operation.json');candidate=read(root/'candidate-manifest.json')
 need(identity(raw(root/'candidate-manifest.json'))['sha256']==candidate_sha==op['candidate_manifest_sha256'],'Candidate/operation binding')
 need(op['status']==status and op['compile_invocations']==1 and op['runtime_sessions_requested']==0 and op['scientific_entrypoints']==0,'Compile-only scope')
 need({n[7:]:pin for n,pin in rec['files'].items() if n.startswith('source/')}==candidate['sources'],'Complete source identity')
 cs=read(root/'logs/compile.status.json');need(cs['status']=='PASS_COMMAND' and cs['returncode']==0 and cs['known_terminated'] is True,'Successful bounded compiler')
 for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','termination','spawn_error','descendants_after_leader_exit'):need(not cs[k],'No compiler custody failure '+k)
 memory=read(root/'memory.json');initialized=read(root/'initialized-memory.json')
 e=module(root/'elf_gate.py','static_comparison_elf');i=module(root/'elf_initializers.py','static_comparison_initializer')
 need(e.inspect_build(root/'build',PARAMS,fabric_width=14,offset_x=4,offset_y=1)==memory,'Independent memory/ELF replay')
 need(i.inspect_build(root/'build',read(root/'initializer-manifest.json'))==initialized,'Independent complete CSR replay')
 need(memory['max_low_memory_end']<=48128 and initialized['compute_images']==35,'Reserve and35 compute owners')
 return dict(root=root,receipt=rec,memory=memory,initialized=initialized,candidate=candidate,command=cs['args'],receipt_sha256=receipt_sha)
def sections(data):
 need(data[:6]==b'\x7fELF\x02\x01','ELF64 little-endian')
 h=struct.unpack_from('<HHIQQQIHHHHHH',data,16);soff=h[5];ssize=h[10];count=h[11];names=h[12]
 need(ssize==64 and 0<names<count and soff+ssize*count<=len(data),'Bounded section headers')
 rows=[struct.unpack_from('<IIQQQQIIQQ',data,soff+j*ssize) for j in range(count)]
 nr=rows[names];table=data[nr[4]:nr[4]+nr[5]];out={}
 for r in rows:
  ni,typ,flags,addr,offset,size,*_=r
  need(ni<len(table) and b'\0' in table[ni:],'Section name')
  name=table[ni:].split(b'\0',1)[0].decode();need(name not in out,'Unique section '+name)
  need(typ==8 or offset+size<=len(data),'Bounded section payload')
  out[name]=dict(address=addr,bytes=size,type=typ,flags=flags,
   payload_sha256=None if typ==8 else identity(data[offset:offset+size])['sha256'])
 return out
def main():
 out=HERE/'result-v2';need(not out.exists(),'Exclusive additive result')
 old=admit(PARENT,OLD_SHA,OLD_CANDIDATE,'PASS_COMPILED_CHO105_PAIRED_AUXILIARY')
 new=admit(CHILD,NEW_SHA,NEW_CANDIDATE,'PASS_COMPILED_CHO105_OUTLINED_AUX_LAUNCH')
 a,b=list(old['command']),list(new['command']);a[a.index('-o')+1]='<build>';b[b.index('-o')+1]='<build>'
 need(a==b,'Identical compiler/toolchain/options except output namespace')
 need(set(old['candidate']['sources'])==set(new['candidate']['sources']) and len(new['candidate']['sources'])==39,'Same39-file source inventory')
 differences=[n for n in old['candidate']['sources'] if old['candidate']['sources'][n]!=new['candidate']['sources'][n]]
 need(differences==['kernel.csl'],'Only kernel source differs')
 a=raw(old['root']/'source/kernel.csl');b=raw(new['root']/'source/kernel.csl')
 need(a.count(b'fn aux_launch_h(')==1 and b==a.replace(b'fn aux_launch_h(',b'noinline fn aux_launch_h(',1),'Identifier-only noinline addition')
 for n in ('initializer-manifest.json','permutation.npz'):need(raw(old['root']/n)==raw(new['root']/n),'Unchanged matrix/ownership '+n)
 om={x['file']:x for x in old['memory']['images']};nm={x['file']:x for x in new['memory']['images']}
 oi={x['owner']:x for x in old['initialized']['images']};ni={x['owner']:x for x in new['initialized']['images']}
 need(set(oi)==set(ni)==set(range(35)),'Complete owner-payload mapping')
 rows=[]
 for owner in range(35):
  x,y=oi[owner],ni[owner]
  need((x['authored_x'],x['authored_y'],x['payload_sha256'])==(y['authored_x'],y['authored_y'],y['payload_sha256']),'Same owner/matrix payload')
  ob=raw(old['root']/'build'/x['file']);nb=raw(new['root']/'build'/y['file']);os,ns=sections(ob),sections(nb)
  relevant=('.text','.data.lo','.data','.bss','.task_table')
  for k in relevant:need(k in os and k in ns,'Expected allocated section '+k)
  row=dict(owner=owner,authored_xy=[x['authored_x'],x['authored_y']],parent_file=x['file'],outlined_file=y['file'],
   parent_low_memory_end=om[x['file']]['low_memory_end'],outlined_low_memory_end=nm[y['file']]['low_memory_end'],
   entire_ELF_bytes_identical=ob==nb,sections={k:dict(parent=os[k],outlined=ns[k],equal=os[k]==ns[k]) for k in relevant})
  rows.append(row)
 oldmax=max(r['sections']['.text']['parent']['bytes'] for r in rows);newmax=max(r['sections']['.text']['outlined']['bytes'] for r in rows)
 reduction=1-newmax/oldmax;promote=reduction>=.25
 result=dict(status='PASS_MATCHED_STATIC_COMPARISON_COMPLETED',parent_receipt_sha256=OLD_SHA,outlined_receipt_sha256=NEW_SHA,
  source_difference='One noinline qualifier on aux_launch_h;38other source files unchanged',compiler_arguments_identical_except_output=True,
  preset_required_max_compute_text_reduction_fraction=.25,observed_max_compute_text_reduction_fraction=reduction,preset_promotion_target_met=promote,
  parent_max_compute_text_bytes=oldmax,outlined_max_compute_text_bytes=newmax,
  parent_max_compute_low_memory_end=max(r['parent_low_memory_end'] for r in rows),outlined_max_compute_low_memory_end=max(r['outlined_low_memory_end'] for r in rows),
  all35_text_payloads_identical=all(r['sections']['.text']['equal'] for r in rows),all35_entire_ELFs_identical=all(r['entire_ELF_bytes_identical'] for r in rows),
  all35_allocated_section_records_and_payloads_identical=all(all(s['equal'] for s in r['sections'].values()) for r in rows),
  owners=rows,runtime_recommended_for_this_code_size_hypothesis=promote,SDK_invocations=0,compiler_invocations=0,network_connections=0,
  dynamic_stack_safety_proven=False,larger_matrix_capacity_proven=False,performance_claimed=False,
  limitation='No runtime, timing, physical-device or dynamic peak-memory conclusion.',inputs={str(p):v for p,v in TRACK.items()})
 for path,pin in list(TRACK.items()):need(identity(path.read_bytes())==pin,'Post-audit immutable input '+str(path))
 out.mkdir()
 with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
 text=f'''# Outlining failed the preset code-size target\n\nThe matched35-owner comparison gives maximum compute text {oldmax:,} → {newmax:,} bytes ({100*reduction:.1f}% reduction), against the prospective25% requirement. Maximum compute low-memory end remains {result['outlined_max_compute_low_memory_end']:,} bytes.\n\nAll35 `.text` payloads are byte-identical: {result['all35_text_payloads_identical']}. All35 complete ELF files are identical: {result['all35_entire_ELFs_identical']}. Data/BSS/task-table layouts and stored payloads are identical: {result['all35_allocated_section_records_and_payloads_identical']}. The source changes only the noinline qualifier; compiler arguments, matrix payload and owner mapping were independently joined and replayed.\n\nThis isolated variant provides no measured static-capacity benefit. A runtime is unwarranted for this failed code-size hypothesis. This does not show that other outlining sites or compiler policies cannot help. No runtime or hardware performance claim is made.\n\nParent receipt `{OLD_SHA}`; outlined receipt `{NEW_SHA}`. Per-owner sections, payload hashes, custody joins and every audited input identity are retained in result.json.\n'''
 with (out/'RESULT.md').open('x',encoding='utf8') as f:f.write(text)
 print(json.dumps({k:v for k,v in result.items() if k not in ('owners','inputs')},indent=2))
if __name__=='__main__':main()
