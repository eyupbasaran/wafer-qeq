"""Two additive receive-UT corrections; exact parent authentication, no SDK."""
import argparse,copy,difflib,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
CHO=HERE.parent
VARIANTS={
 'abi6':dict(parent='abi6_uninstrumented_source_v1',output='abi6_rx_ut4_source_v1',
  manifest='ba325c014398fae2f67e1a1b45cb9c0a8274136730d66dbfdff1059b7b3037b8',
  kernel='175545bcef8d613e413a4bbef711cbb730c4dbfdb43ab7e8104ccb64e974b4bf',
  schema='cho105-full-frame0-ABI6-rx-ut4-source-v1'),
 'centered':dict(parent='centered_auxiliary_source_v1',output='centered_rx_ut4_source_v1',
  manifest='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb',
  kernel='25a61065b1ef7592ea731b0900159129a6290372b5dc26c418d04949e413eb07',
  schema='cho105-centered-paired-auxiliary-rx-ut4-source-v1')}
DECL=b'const exchange_out_ut = @get_ut_id(2);\n'
NEWDECL=DECL+b'const exchange_in_ut = @get_ut_id(4);\n'
LOAD=b'.{ .async = true, .activate = RECV_TASK });'
NEWLOAD=b'.{ .async = true, .activate = RECV_TASK, .ut_id = exchange_in_ut });'
MOV=b'@mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true });'
NEWMOV=b'@mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true, .ut_id = exchange_in_ut });'
ARTIFACTS={'h32_csr.npz','permutation.npz','initializer-manifest.json','matrix-arrays.npz'}

def need(ok,label):
 if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
 p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_size<16*1024**2,'Bounded preserved file '+str(p));return p.read_bytes()
def encode(v):return (json.dumps(v,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def correct(old):
 need(old.count(DECL)==1 and old.count(LOAD)==4 and old.count(MOV)==4,'Exact four RX call sites')
 need(b'exchange_in_ut' not in old,'Correction not already applied')
 new=old.replace(DECL,NEWDECL).replace(LOAD,NEWLOAD).replace(MOV,NEWMOV)
 need(new.replace(NEWDECL,DECL).replace(NEWLOAD,LOAD).replace(NEWMOV,MOV)==old,'Exact inverse source bytes')
 return new
def collect(variant):
 v=VARIANTS[variant];parent=CHO/v['parent']/'candidate-v1'
 raw=read(parent/'manifest.json');need(ident(raw)['sha256']==v['manifest'],'Exact parent candidate')
 meta=json.loads(raw);need(len(meta['sources'])==39,'Complete39 source tree')
 sources={n:read(parent/'source'/n) for n in meta['sources']}
 need({n:ident(b) for n,b in sources.items()}==meta['sources'],'All frozen parent source bytes')
 need({p.relative_to(parent/'source').as_posix() for p in (parent/'source').rglob('*') if p.is_file()}==set(sources),'Closed source inventory')
 need(ident(sources['kernel.csl'])['sha256']==v['kernel'],'Exact source kernel')
 need(set(meta['carried_parent_files'])==ARTIFACTS,'Four source artifacts')
 carried={n:read(parent/n) for n in ARTIFACTS}
 need({n:ident(b) for n,b in carried.items()}==meta['carried_parent_files'],'Preserved original CSR and input pins')
 new=dict(sources);new['kernel.csl']=correct(sources['kernel.csl'])
 need([n for n in sources if sources[n]!=new[n]]==['kernel.csl'],'Only kernel changes')
 return meta,sources,new,carried
def preview(variant):
 v=VARIANTS[variant];meta,old,new,carried=collect(variant)
 tests=json.loads(read(HERE/'tests-v1/result.json'))
 need(tests.get('passed') is True and tests.get('returncode')==0 and tests.get('known_terminated') is True and tests.get('failure') is None,'Bounded source tests passed')
 out=CHO/v['output']/'review-v1';need(not out.exists(),'Exclusive review directory')
 diff=''.join(difflib.unified_diff(old['kernel.csl'].decode().splitlines(True),new['kernel.csl'].decode().splitlines(True),fromfile=v['parent']+'/kernel.csl',tofile=v['output']+'/kernel.csl')).encode()
 files={'kernel.csl':new['kernel.csl'],'layout.csl':new['layout.csl'],'changes.diff':diff}
 result=dict(schema='cho105-rx-ut4-review-v1',status='PASS_SOURCE_PREVIEW_ONLY',variant=variant,
  parent_candidate=dict(path=str((CHO/v['parent']/'candidate-v1').resolve()),manifest_sha256=v['manifest']),
  future_candidate_schema=v['schema'],sources={n:ident(b) for n,b in new.items()},carried_parent_files={n:ident(b) for n,b in carried.items()},
  files={n:ident(b) for n,b in files.items()},changed_sources=['kernel.csl'],unchanged_source_files=38,
  correction=dict(TX_microthread=2,RX_microthread=4,receive_loads_changed=4,receive_moves_changed=4,
   runtime_storage_added_bytes=0,arithmetic_changed=False,callbacks_changed=False,clock_boundaries_changed=False),
  qualification_files={n:ident(read(HERE/n)) for n in ('PLAN.md','derive.py','test_source.py','tests-v1/result.json')},
  native_execution=False,compiler_invocations=0,complete_candidate_frozen=False,native_transport_qualified=False)
 out.mkdir(parents=True)
 for n,b in files.items():
  with (out/n).open('xb') as f:f.write(b)
 with (out/'manifest.json').open('xb') as f:f.write(encode(result))
 collect(variant)
 return dict(variant=variant,output=str(out),manifest=ident(read(out/'manifest.json')),kernel=ident(new['kernel.csl']))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--variant',choices=tuple(VARIANTS),required=True);a=p.parse_args();print(json.dumps(preview(a.variant),indent=2))
