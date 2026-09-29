"""Fixed complete-CHO105 source preview; no compiler, runtime or solver calls."""
import difflib,hashlib,importlib.util,json,re
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
PARENTS={5:('strict_full_progress_source_v1/candidate-v1','2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'),
    6:('constraint_residual_update_native_v1/candidate-v1','539cd442847af7a81a439e4cc7dd1bb19d7597b45deee3c2a81310fe1a7df351')}
PACKER=BASE/'source_tools/prepare.py'
PACKER_SHA='985d9233dcc295f35134d83151f0185546143f345724a35e0209c3a8d40d5ecf'
MODEL=BASE/'exact_gather_source_v1/model.py'
MODEL_SHA='7a9b0d68d58c84e4864b273e1f2ed2c5094fd21276c55e62a3010d5416dfed77'
N,W,H,CAP=105,7,5,196

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def module(path,name,pin=None):
    raw=Path(path).read_bytes()
    if pin:need(identity(raw)['sha256']==pin,'Pinned helper '+name)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(path),'exec'),m.__dict__);return m
def parent(abi):
    rel,pin=PARENTS[abi];root=BASE/rel;raw=(root/'manifest.json').read_bytes()
    need(identity(raw)['sha256']==pin,'Exact parent manifest')
    meta=json.loads(raw);sources={}
    for name in ('kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'):
        data=(root/'source'/name).read_bytes();need(identity(data)==meta['sources'][name],'Exact parent '+name);sources[name]=data
    return meta,sources

def geometry_changes():
    # Exact dimension-bearing anchors. Phase IDs24/25 and the 24-word status stay unchanged.
    return [('const N: u16 = 3000;','const N: u16 = 105;'),
        ('const OWNERS: u32 = 1000;','const OWNERS: u32 = 35;'),
        ('const CAP: u16 = 1310;','const CAP: u16 = 196;'),
        ('const OWNER: u16 = py * 40 + px;','const OWNER: u16 = py * 7 + px;'),
        ('const IS_ROOT: bool = px == 39 and py == 24;','const IS_ROOT: bool = px == 6 and py == 4;'),
        ('|i|{120} -> global_q[i]','|i|{21} -> global_q[i]'),
        ('.extent = 120,','.extent = 21,'),
        ('px < 39 and k <= px','px < 6 and k <= px'),
        ('3 * (40 * py +','3 * (7 * py +'),
        ('px + k < 40','px + k < 7'),
        ('py < 24 and k <= py','py < 4 and k <= py'),
        ('exchange_send_south(120 *','exchange_send_south(21 *'),
        ('py + k < 25','py + k < 5'),
        ('exchange_send_north(120 *','exchange_send_north(21 *'),
        ('px + k + 1 < 40','px + k + 1 < 7'),
        ('exchange_recv_north(120 *','exchange_recv_north(21 *'),
        ('py + k + 1 < 25','py + k + 1 < 5'),
        ('exchange_recv_south(120 *','exchange_recv_south(21 *'),
        ('exchange_stage_index < 39','exchange_stage_index < 6'),
        ('exchange_stage_index == 39','exchange_stage_index == 6'),
        ('exchange_stage_index < 24','exchange_stage_index < 4'),
        ('exchange_stage_index == 24','exchange_stage_index == 4'),
        ('exchange_row_stages != 39','exchange_row_stages != 6'),
        ('exchange_column_stages != 24','exchange_column_stages != 4'),
        ('} else if (px == 39) {','} else if (px == 6) {'),
        ('} else if (py == 24) {','} else if (py == 4) {'),
        ('pilot_div(total, 3000.0)','pilot_div(total, 105.0)'),
        ('collective[1] != 1000.0','collective[1] != 35.0'),
        ('@comptime_assert(px < 40 and py < 25);','@comptime_assert(px < 7 and py < 5);')]

def kernel(raw):
    old=raw.decode();out=old;counts=[]
    for a,b in geometry_changes():
        n=out.count(a);need(n>0,'Present dimension anchor '+a);counts.append(n);out=out.replace(a,b)
    restored=out
    for (a,b),n in reversed(list(zip(geometry_changes(),counts))):
        need(restored.count(b)==n,'Unambiguous reversible dimension anchor');restored=restored.replace(b,a)
    need(restored==old,'Every non-geometry source byte preserved')
    need(not re.search(r'\b(3000|1000|1310|120|40|39)\b',out),'No retained large-case dimensions')
    return out.encode(),counts

def layout(raw):
    old=raw.decode();head,rest=old.split('    @set_tile_code(',1)
    head=head.replace('Fixed40x25','Fixed7x5').replace('pcols == 40 and prows == 25 and nrows == 3000 and ncols == 3000 and max_row_group_nnz == 1310','pcols == 7 and prows == 5 and nrows == 105 and ncols == 105 and max_row_group_nnz == 196')
    tail='    @export_name('+rest.split('    @export_name(',1)[1]
    rows=[]
    for owner in range(35):
        x,y=owner%7,owner//7
        rows.append(f'    @set_tile_code({x}, {y}, "kernel.csl", .{{ .memcpyParams = memcpy.get_params({x}), .reduceParams = reduce.get_params({x}, {y}), .px = @as(u16, {x}), .py = @as(u16, {y}), .initialization_module = "matrix/pe_{owner:04d}.csl" }});\n')
    out=head+''.join(rows)+tail
    need(out.count('@set_tile_code(')==35 and '@comptime_assert(pcols == 7 and prows == 5' in out,'Exact35 tile layout')
    need(tail==old[old.index('    @export_name('):],'Export ABI unchanged')
    return out.encode()

def packet():
    # Input loader reads only full frame0 matrix/chi and never source/reference charges.
    data=module(HERE.parent/'fixture_tools/data.py','cho105_input_only').load_frame()
    h=data['h32'];need(h.shape==(105,105) and h.nnz==4239 and data['capacity']==196,'Exact complete CHO105 frame0')
    p=module(PACKER,'qualified_complete_row_packer',PACKER_SHA)
    arrays=p.pack(h,CAP);p.same_matrix(p.decode(arrays,N),h)
    matrix={}
    for owner in range(35):
        name=f'matrix/pe_{owner:04d}.csl';raw=p.render_tile(owner,arrays);parsed=p.parse_tile(raw)
        need(all(parsed[k].tobytes()==arrays[k][owner].tobytes() for k in arrays),'Every rendered coefficient/column/rowptr bit')
        matrix[name]=raw
    result={}
    for abi in (5,6):
        meta,src=parent(abi);k,counts=kernel(src['kernel.csl']);out=dict(src);out['kernel.csl']=k;out['layout.csl']=layout(src['layout.csl']);out.update(matrix)
        need(len(out)==39,'35 matrix modules and4 program/library files')
        result[abi]=dict(sources=out,parent_manifest_sha256=PARENTS[abi][1],geometry_replacement_counts=counts,
            parent_kernel=src['kernel.csl'],parent_layout=src['layout.csl'])
    a=result[5]['sources']['kernel.csl'].split(b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN')[0]
    b=result[6]['sources']['kernel.csl'].split(b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN')[0]
    # Variant-specific header prose is the only allowed difference before math.
    need(a.split(b'param memcpyParams;',1)[1]==b.split(b'param memcpyParams;',1)[1],'Shared exact H/gather implementation')
    need(all(result[5]['sources'][n]==result[6]['sources'][n] for n in result[5]['sources'] if n!='kernel.csl'),'Identical layout/matrices/SDK in both arms')
    return result,arrays,data['provenance']

def preview():
    out=HERE/'review-v1';need(not out.exists(),'Exclusive source preview')
    variants,arrays,provenance=packet();out.mkdir()
    record=dict(status='PASS_LOCAL_CHO105_SOURCE_PREVIEW_ONLY',frame=0,geometry=dict(width=7,height=5,owners=35,n=105,rows_per_owner=3),capacity=196,nnz=4239,
        input_provenance=provenance,arithmetic='naive Hp / Neumaier Hq; exact gather; separately-rounded arithmetic',
        strict_online_tolerance=5e-7,endpoint_residual=1e-6,endpoint_charge=1e-6,neutrality=2**-24,
        matrix_checked_every_H=True,full_replica_checked_every_H=True,zero_fill_every_H=True,
        compiler_invocations=0,runtime_sessions=0,fit_proven=False,native_accepted=False,performance_claimed=False,variants={})
    for abi,v in variants.items():
        arm=out/f'abi{abi}';arm.mkdir();source=arm/'source';source.mkdir()
        # Review is intentionally just program/library source; no candidate freeze.
        for name,raw in v['sources'].items():
            if name.startswith('matrix/'):continue
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        diff=''.join(difflib.unified_diff(v['parent_kernel'].decode().splitlines(True),v['sources']['kernel.csl'].decode().splitlines(True),fromfile='frozen3000/kernel.csl',tofile=f'CHO105-ABI{abi}/kernel.csl'))
        (arm/'changes.diff').write_text(diff)
        record['variants'][str(abi)]=dict(parent_manifest_sha256=v['parent_manifest_sha256'],sources={n:identity(raw) for n,raw in v['sources'].items()},geometry_replacement_counts=v['geometry_replacement_counts'])
    (out/'manifest.json').write_text(json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print(json.dumps(dict(status=record['status'],manifest=identity((out/'manifest.json').read_bytes()),kernel_pins={k:v['sources']['kernel.csl']['sha256'] for k,v in record['variants'].items()}),indent=2))
if __name__=='__main__':preview()
