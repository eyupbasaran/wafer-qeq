"""Additive explicit receive microthread correction; no compiler/SDK/network."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'concurrent_halo_native_v2/review-v1'
PARENT_SHA='76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0'
DECL=b'const exchange_out_ut = @get_ut_id(2);'
NEWDECL=DECL+b'\nconst exchange_in_ut = @get_ut_id(4);'
LOAD=b'@load_to_dsr(exchange_src1_dsr_recv, fab, .{ .async = true, .activate = RECV_TASK });'
NEWLOAD=b'@load_to_dsr(exchange_src1_dsr_recv, fab, .{ .async = true, .activate = RECV_TASK, .ut_id = exchange_in_ut });'
MOV=b'@mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true });'
NEWMOV=b'@mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true, .ut_id = exchange_in_ut });'
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def need(v,label):
    if not v:raise ValueError(label)
def correct(raw):
    need(raw.count(DECL)==1 and raw.count(LOAD)==4 and raw.count(MOV)==4,'Exact four implicit receive operations')
    new=raw.replace(DECL,NEWDECL).replace(LOAD,NEWLOAD).replace(MOV,NEWMOV)
    need(new.replace(NEWDECL,DECL).replace(NEWLOAD,LOAD).replace(NEWMOV,MOV)==raw,'Reversible UT declarations/options only')
    return new
def derive():
    raw=(PARENT/'manifest.json').read_bytes();need(ident(raw)['sha256']==PARENT_SHA,'Pinned observed-failure source')
    m=json.loads(raw);sources={};changes=[]
    for name,pin in m['sources'].items():
        old=(PARENT/'source'/name).read_bytes();need(ident(old)==pin,'Exact parent source '+name)
        new=correct(old) if name=='kernel.csl' else old;sources[name]=new
        changes.extend(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='v2/'+name,tofile='v3/'+name))
    need(sum(ident(v)!=m['sources'][n] for n,v in sources.items())==1,'Only kernel microthread ownership changes')
    return m,sources,''.join(changes)
def main():
    m,sources,diff=derive();out=HERE/'review-v1';need(not out.exists(),'Exclusive corrected source preview')
    result=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(result['passed'] is True and result['returncode']==0 and result['known_terminated'] is True and result['failure'] is None,'Bounded source tests passed')
    out.mkdir()
    def put(name,raw):
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    for name,raw in sources.items():put('source/'+name,raw)
    for name,key in [('metadata.npz','metadata_archive'),('initializer-manifest.json','initializer_manifest')]:
        raw=(PARENT/name).read_bytes();need(ident(raw)==m[key],'Unchanged '+name);put(name,raw)
    m['sources']={n:ident(v) for n,v in sources.items()}
    m['earlier_source_correction']=m['source_correction']
    m['source_correction']=dict(parent_manifest_sha256=PARENT_SHA,
        description='Add explicit RX UT4 to the four fabric receive descriptor loads and four asynchronous receive moves; TX remains UT2. No routes, packets, buffers, arithmetic, stages, ABI or metadata change.',
        implementation=ident((HERE/'prepare.py').read_bytes()),tests=ident((HERE/'tests-v1/result.json').read_bytes()),
        changed_source_files=1,added_UT_constants=1,modified_DSD_options=8,
        native_liveness_verified=False,native_bitwise_transport_verified=False)
    put('changes.diff',diff.encode());put('manifest.json',(json.dumps(m,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps(dict(status='PASS_LOCAL_EXPLICIT_RX_UT_CORRECTION_ONLY',manifest=ident((out/'manifest.json').read_bytes()),kernel=m['sources']['kernel.csl'],source_delta=1)))
if __name__=='__main__':main()
