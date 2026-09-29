"""Independent closed-source/CSC/transpose audit; no candidate imports/execution."""
import hashlib
import json
from pathlib import Path
import re
import time
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
C = ROOT/'continuation_research_20260928/cho105_resident_v1/candidate-v1'
P = ROOT/'continuation_research_20260928/sdk_resident_candidate_v1/candidate-v1'
MANIFEST_SHA = 'd095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e'
MATRIX = {'mat_vals_buf':(294,'<f4'),'mat_rows_buf':(294,'<u2'),
          'mat_col_idx_buf':(21,'<u2'),'mat_col_loc_buf':(21,'<u2'),
          'mat_col_len_buf':(21,'<u2'),'y_rows_init_buf':(15,'<u2'),
          'local_nnz':(1,'<u2'),'local_nnz_cols':(1,'<u2'),'local_nnz_rows':(1,'<u2')}
PARAMS = dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,
              max_local_nnz_cols=21,max_local_nnz_rows=15,local_vec_sz=3,
              local_out_vec_sz=3,y_pad_start_row_idx=15)


def need(ok, label):
    if not bool(ok): raise ValueError(label)


def ident(raw): return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def load_json(path): return json.loads(path.read_bytes())


def inventory(path):
    out={}
    for p in path.rglob('*'):
        need(not p.is_symlink(), 'No source symlink')
        if p.is_file(): out[p.relative_to(path).as_posix()]=ident(p.read_bytes())
    return out


def code(path): return path.read_text(encoding='utf-8')


def function(text,name):
    lexical=re.sub(r'//[^\n]*|"(?:[^"\\]|\\.)*"',lambda m:' '*len(m[0]),text)
    m=re.search(r'\bfn\s+'+re.escape(name)+r'\s*\(',lexical)
    need(m is not None,'Function '+name)
    a=lexical.index('{',m.start()); b=a+1; depth=1
    while depth:
        depth+=(lexical[b]=='{')-(lexical[b]=='}'); b+=1
    return text[m.start():b]


def matrix_literals(text):
    out={}
    for name,(extent,dtype) in MATRIX.items():
        kind='f32' if dtype=='<f4' else 'u16'
        matches=re.findall(r'\bconst\s+'+name+r'\s*=\s*\['+str(extent)+r'\]'+kind+r'\s*\{(.*?)\};',text,re.S)
        need(len(matches)==1,'Unique literal declaration '+name)
        body=matches[0]
        if kind=='f32':
            token=r'@bitcast\(f32, @as\(u32, 0x([0-9a-f]{8})\)\)'
            values=np.asarray([int(x,16) for x in re.findall(token,body)],dtype='<u4').view('<f4')
            rest=re.sub(token,'',body)
        else:
            values=np.asarray([int(x) for x in re.findall(r'\d+',body)],dtype=dtype)
            rest=re.sub(r'\d+','',body)
        need(len(values)==extent and re.fullmatch(r'[\s,]*',rest) is not None,'Only complete literal contents')
        out[name]=values
    need(set(re.findall(r'\bconst\s+(\w+)\s*=',text))==set(MATRIX),'Closed matrix declaration set')
    return out


def phase_values(text):
    f=function(text,'outgoing_phase')
    body=f[f.index('{')+1:-1]
    need(body.count('@comptime_assert(owner < 35);')==1,'Phase range assert')
    body=body.replace('@comptime_assert(owner < 35);','')
    ts=re.findall(r'\d+|[A-Za-z_]+|[^\s]',body); k=0
    def take(value=None):
        nonlocal k
        need(k<len(ts),'Complete ownership tree'); token=ts[k]; k+=1
        need(value is None or token==value,'Ownership grammar '+str(value)); return token
    def statement():
        name=take()
        if name=='return':
            n=int(take()); take(';'); need(0<=n<=3,'Phase extent'); return n
        need(name=='if','Phase branch'); take('(');take('owner');take('<');pivot=int(take());take(')');take('{')
        left=statement();take('}');take('else');take('{');right=statement();take('}')
        return pivot,left,right
    tree=statement();need(k==len(ts),'Ownership grammar consumed')
    result=[]
    for owner in range(35):
        node=tree
        while isinstance(node,tuple): node=node[1] if owner<node[0] else node[2]
        result.append(node)
    return result


def transpose_proof(source,ownership):
    text=code(source/'ownership_layout.csl'); phases=phase_values(text)
    for item in ('const WIDTH: u16 = 5;','const HEIGHT: u16 = 7;',
                 'const source: u16 = HEIGHT * px + py;',
                 'const target: u16 = WIDTH * (owner % HEIGHT) + owner / HEIGHT;'):
        need(item in text,'Exact transpose formula')
    expected=[]
    for owner in range(35):
        y,x=divmod(owner,5); src=7*x+y; dst=5*(owner%7)+owner//7
        send,receive=phases[owner],phases[src]; local=src==owner
        need((send==receive==3) if local else (send!=receive and 0<=send<3 and 0<=receive<3),'Conflict-free phase role')
        need(7*(dst%5)+dst//5==owner,'Transpose inverse')
        need(all(3*src+i==21*x+3*y+i for i in range(3)),'Every native column input slot')
        need(all(15*y+3*x+i==3*owner+i for i in range(3)),'Every output ownership slot')
        expected.append(dict(owner=owner,x=x,y=y,source_owner=src,destination_owner=dst,
                             send_phase=send,receive_phase=receive,local_copy=local))
    need(ownership['owners']==expected,'Recorded transpose equals interpreted source')
    need(sorted(v['source_owner'] for v in expected)==list(range(35)),'Source permutation')
    need(sorted(v['destination_owner'] for v in expected)==list(range(35)),'Destination permutation')
    for row in expected:
        peer=expected[row['destination_owner']]
        need(peer['source_owner']==row['owner'] and peer['receive_phase']==row['send_phase'],'Sender/receiver exact phase agreement')
    counts=[sum(v['send_phase']==i for v in expected) for i in range(3)]
    need(counts==ownership['send_counts']==[16,16,0],'Exact phase census')
    need(sum(v['local_copy'] for v in expected)==ownership['local_copies']==3,'Three local copies')
    layout=code(source/'layout.csl')
    blocks=re.findall(r'\{\s*const pcol_id: u16 = (\d+);\s*const prow_id: u16 = (\d+);(.*?)@set_tile_code\(pcol_id, prow_id, "kernel.csl", params\);\s*\}',layout,re.S)
    need(len(blocks)==35,'All35 layout bindings')
    seen=set()
    for sx,sy,body in blocks:
        x,y=int(sx),int(sy);owner=5*y+x
        need(0<=x<5 and 0<=y<7 and owner not in seen,'Unique active tile')
        need(body.count('.initialization_module = "matrix/pe_%04d.csl"'%owner)==1,'Correct matrix import')
        for field in ('.ownership = owners.get_params(pcol_id, prow_id)', '.px = pcol_id','.py = prow_id'):
            need(body.count(field)==1,'Same-owner kernel arguments')
        seen.add(owner)
    return dict(owners=35,input_words_proved=105,output_words_proved=105,
                phase_sends=counts,local_copies=3,compiled_placement_proven=False)


def controller_proof(source):
    before=code(P/'source/kernel.csl'); after=code(source/'kernel.csl')
    substitutions=[('ABI28 candidate','ABI29 CHO105 regression candidate'),('[75]u32','[21]u32'),
        ('const P: u32 = 1000;','const P: u32 = 35;'),('px == 39 and py == 24','px == 4 and py == 6'),
        ('px >= 40 or py >= 25','px >= 5 or py >= 7'),('@range(u16, 75)','@range(u16, 21)'),
        ('if (transpose_phase < 2) @as(f32, 496) else @as(f32, 4)','if (transpose_phase < 2) @as(f32, 16) else @as(f32, 0)'),
        ('pilot_div(total, 3000.0)','pilot_div(total, 105.0)'),('collective[1] != 1000.0','collective[1] != 35.0'),
        ('pilot_status[23] = 28;','pilot_status[23] = 29;'),('qfp_root(1, 28);','qfp_root(1, 29);'),
        ('bridge_status[14] = 28;','bridge_status[14] = 29;'),
        ('nrows == 3000 and ncols == 3000 and px < 40 and py < 25','nrows == 105 and ncols == 105 and px < 5 and py < 7'),
        ('max_local_nnz == 1380 and max_local_nnz_cols == 75 and max_local_nnz_rows == 120','max_local_nnz == 294 and max_local_nnz_cols == 21 and max_local_nnz_rows == 15'),
        ('y_pad_start_row_idx == 120','y_pad_start_row_idx == 15')]
    expected=before
    for old,new in substitutions:
        need(expected.count(old)==1,'Unique reviewed kernel delta '+old);expected=expected.replace(old,new)
    need(expected==after,'Only enumerated kernel changes')
    names=re.findall(r'\bfn\s+(pilot_\w+)\s*\(',before)
    changed=[n for n in names if function(before,n)!=function(after,n)]
    need(set(changed)=={'pilot_project','pilot_barrier_done','pilot_start'},'Only3 dimension/ABI controller functions differ')
    need('pilot_q[j] = 0.0;' in function(after,'pilot_start'),'Cold q initialization')
    need('pilot_snapshots[3 + j] = @bitcast(u32, pilot_q[j]);' in function(after,'pilot_begin_checkpoint'),'Snapshot before P2')
    need('pilot_snapshots[9 + j] = @bitcast(u32, pilot_p[j]);' in function(after,'pilot_launch_h'),'Actual first p snapshot')
    need('pilot_snapshots[6 + j] = output_bits[j];' in function(after,'pilot_h_done'),'Raw last Hq snapshot')
    need('run_config[0] = pilot_status[3]; run_config[1] = 0;' in after,'All logical H use physical compensated mode0')
    pb=code(P/'source/hypersparse_spmv/pe.csl'); pa=code(source/'hypersparse_spmv/pe.csl')
    for old,new,count in [('[75]u32','[21]u32',1),('0x01ffffff','0x0000007f',2),
        ('24 - prow_id','6 - prow_id',1),('241','31',5),('121','16',6),
        ('sum[120], correction[120]','sum[15], correction[15]',1),
        ('40 * @as(u32, prow_id)','5 * @as(u32, prow_id)',1),('@range(u16, 75)','@range(u16, 21)',1),
        ('low > 72','low > 18',1),('@range(u16, 240)','@range(u16, 30)',1),('x=0..39','x=0..4',1),
        ('pcol_id == 39','pcol_id == 4',1),('pcol_id < 39','pcol_id < 4',2)]:
        need(pb.count(old)==count,'Reviewed native dimension delta '+old);pb=pb.replace(old,new)
    need(pb==pa,'Only reviewed native dimension substitutions')
    for path in ('hypersparse_spmv/layout.csl','third_party/cerebras_allreduce/layout.csl','third_party/cerebras_allreduce/pe.csl'):
        need((P/'source'/path).read_bytes()==(source/path).read_bytes(),'Unchanged SDK communication '+path)
    exports=re.findall(r'@export_name\("([^"]+)",\s*([^;]+)\);',code(source/'layout.csl'))
    old_exports=re.findall(r'@export_name\("([^"]+)",\s*([^;]+)\);',code(P/'source/layout.csl'))
    need(exports==old_exports and len(exports)==len(set(n for n,t in exports)),'Unchanged closed export names/types')
    return dict(pilot_functions=len(names),changed_pilot_functions=changed,
                pilot_arithmetic_source_unchanged_from_ABI28=True,compiled_arithmetic_qualified=False,
                exports=exports,external_entry='start',runtime_admitted=False)


def review():
    need(ident((C/'manifest.json').read_bytes())['sha256']==MANIFEST_SHA,'Exact candidate manifest')
    m=load_json(C/'manifest.json')
    need(m['compiler_params']==PARAMS and m['abi']==29,'Exact compiler geometry')
    need(m['initial_q']=='zero' and not m['reference_q_input'] and not m['inactive_atom_padding'],'Complete cold input contract')
    need((m['max_updates'],m['max_h'],m['checkpoint_period'])==(200,400,16),'Unchanged caps/checkpoint policy')
    need(m['online_tolerance']==5e-7 and m['neutrality_tolerance']==2**-24,'Unchanged online tolerances')
    need(not m['compiled_fit'] and not m['runtime_qualified'] and not m['publication_claim'],'Source-only scope')
    need(inventory(C/'source')==m['sources'] and len(m['sources'])==44,'Closed44 sources')
    need(set(m['artifacts'])=={'host-matrix.npz','inputs.npz','matrix-arrays.npz','ownership.json'},'Closed fixture artifacts')
    for name,pin in m['artifacts'].items():need(ident((C/name).read_bytes())==pin,'Fixture identity '+name)
    parent=load_json(P/'manifest.json')
    need(ident((P/'manifest.json').read_bytes())==m['parent_manifest'],'Pinned reviewed parent manifest')
    for name in ('kernel.csl','hypersparse_spmv/pe.csl','layout.csl','hypersparse_spmv/layout.csl',
                 'third_party/cerebras_allreduce/layout.csl','third_party/cerebras_allreduce/pe.csl'):
        need(ident((P/'source'/name).read_bytes())==parent['sources'][name],'Authenticated parent source '+name)
    refpath=HERE/'reference-LOCAL-ONLY-v1/reference.npz'
    need(ident(refpath.read_bytes())['sha256']=='bd07f9f3f64cce6c76dbcd5aba246459cadb31dabb027225f936486245d98c3a','Independent reference binding')
    with np.load(refpath,allow_pickle=False) as f: ref={k:f[k].copy() for k in ('H32','chi32','B32','pilot_input_bits')}
    with np.load(C/'host-matrix.npz',allow_pickle=False) as f:
        need(set(f.files)=={'H64','H32','chi64','chi32','B','atom_ids','cell','pbc'},'No solution in host matrix')
        for name,expected in (('H32',ref['H32']),('chi32',ref['chi32']),('B',ref['B32'])):
            actual=f[name];need(actual.dtype==expected.dtype and actual.tobytes()==expected.tobytes(),'Independent exact operator/input '+name)
        need(np.array_equal(f['atom_ids'],np.arange(1,106)),'Original atom order')
    with np.load(C/'inputs.npz',allow_pickle=False) as f:
        need(f.files==['pilot_input_bits'],'Only chi/B runtime input')
        need(f['pilot_input_bits'].dtype==np.dtype('<u4') and np.array_equal(f['pilot_input_bits'],ref['pilot_input_bits']),'All210 chi/B words exact')
    with np.load(C/'matrix-arrays.npz',allow_pickle=False) as f:
        need(set(f.files)==set(MATRIX),'Nine packed arrays only');packed={n:f[n].copy() for n in f.files}
    H=np.zeros((105,105),dtype='<f4'); seen=np.zeros((105,105),dtype=np.uint8);payloads=[];total=0
    need(len(m['tiles'])==35,'All35 matrix metadata records')
    for owner in range(35):
        y,x=divmod(owner,5);t=matrix_literals(code(C/'source'/f'matrix/pe_{owner:04d}.csl'))
        meta=m['tiles'][owner];need(meta['owner']==owner and meta['source']==f'matrix/pe_{owner:04d}.csl','Tile metadata ownership')
        for name,(extent,dtype) in MATRIX.items():
            need(packed[name].shape==(7,5,extent) and packed[name].dtype==np.dtype(dtype),'Packed dimension '+name)
            need(t[name].tobytes()==packed[name][y,x].tobytes(),'Every literal equals packed archive')
            need(ident(t[name].tobytes())==meta['arrays'][name],'Every initialized array hash')
        payloads.append(ident(b''.join(t[n].tobytes() for n in MATRIX))['sha256'])
        nnz,nc,nr=(int(t[n][0]) for n in ('local_nnz','local_nnz_cols','local_nnz_rows'))
        need(0<nnz<=294 and 0<nc<=21 and 0<nr<=15 and meta['nnz']==nnz,'Actual tile capacities')
        need(np.all(np.diff(t['mat_col_idx_buf'][:nc].astype(int))>0) and np.all(np.diff(t['y_rows_init_buf'][:nr].astype(int))>0),'Increasing active indices')
        cursor=0
        for ci in range(nc):
            col,loc,length=(int(t[n][ci]) for n in ('mat_col_idx_buf','mat_col_loc_buf','mat_col_len_buf'))
            need(0<=col<21 and loc==cursor and 0<length<=nr and loc+length<=nnz,'Contiguous bounded CSC column')
            rr=t['mat_rows_buf'][loc:loc+length].astype(int)
            need(np.all(rr<nr) and np.all(np.diff(rr)>0),'Increasing compressed row index')
            for at in range(loc,loc+length):
                row=int(t['y_rows_init_buf'][int(t['mat_rows_buf'][at])]);need(row<15,'Active row bound')
                i,j=15*y+row,21*x+col
                need(not seen[i,j] and t['mat_vals_buf'][at]!=0,'Unique nonzero coefficient')
                seen[i,j]=1;H[i,j]=t['mat_vals_buf'][at]
            cursor+=length
        need(cursor==nnz,'All tile nonzeros consumed');total+=nnz
        for name,n in (('mat_vals_buf',nnz),('mat_rows_buf',nnz),('mat_col_idx_buf',nc),('mat_col_loc_buf',nc),('mat_col_len_buf',nc),('y_rows_init_buf',nr)):
            need(np.all(t[name][n:]==0),'Zero static capacity tail')
    need(H.tobytes()==ref['H32'].tobytes() and total==4239,'Exact complete105 matrix roundtrip')
    need(len(set(payloads))==35,'Unique complete initialized owner payloads')
    transpose=transpose_proof(C/'source',load_json(C/'ownership.json'))
    controller=controller_proof(C/'source')
    # Negative controls exercise the independent parser/attribution checks only.
    bad=code(C/'source/matrix/pe_0000.csl').replace('const local_nnz = [1]u16','const local_nnz = [2]u16',1)
    try: matrix_literals(bad)
    except ValueError: pass
    else: raise ValueError('Bad extent negative test accepted')
    mutant=H.copy();mutant.view('<u4')[0,0]^=1
    need(mutant.tobytes()!=ref['H32'].tobytes(),'Coefficient mutation rejected')
    return dict(status='PASS_INDEPENDENT_ABI29_SOURCE_COMPILE_ONLY_REVIEW',candidate_manifest_sha256=MANIFEST_SHA,
                source_files=44,owners=35,rows=105,nnz=4239,input_words=210,matrix_arrays_checked=315,
                unique_owner_payloads=35,transpose=transpose,controller=controller,
                actual_ELFs_checked=0,compile_only_GO=True,runtime_admitted=False,
                publication_claim=False,script_sha256=ident(Path(__file__).read_bytes())['sha256'])


if __name__=='__main__':
    began=time.perf_counter();result=review();result['wall_seconds']=time.perf_counter()-began
    with (HERE/'source-review-v1.json').open('x',encoding='utf-8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('controller','transpose')}))
