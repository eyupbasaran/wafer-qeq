"""Fresh geometry-specific resident sources and exact input packing; no compiler."""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import time

import numpy as np
from scipy import sparse
import geometry as geo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/'continuation_research_20260915/ordinary_specialization_v1/candidate-v1'
FROZEN=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only'
PERM=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/permutation.npz'
PINS={'h32_csr.npz':'762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
      'solver-inputs.npz':'6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'}
BASE_SHA='8dadcee859287e9429684567696db295369b445f891d5b0d118ad1b1b5dc29ba'
PERM_SHA='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
MATRIX_NAMES=('mat_vals_buf','mat_rows_buf','mat_col_idx_buf','mat_col_loc_buf','mat_col_len_buf',
              'y_rows_init_buf','local_nnz','local_nnz_cols','local_nnz_rows')
need=geo.need


def ident(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(path,sha):
    path=Path(path); need(path.is_file() and not path.is_symlink(),'Regular source '+str(path))
    raw=path.read_bytes(); need(ident(raw)['sha256']==sha,'Source SHA '+str(path)); return raw


def helper(relative,sha,name):
    path=ROOT/relative; pinned(path,sha)
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec); sys.modules[name]=module; spec.loader.exec_module(module)
    return module


def json_bytes(value):
    return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def matrix_module(arrays,owner,width):
    y,x=divmod(owner,width); lines=[f'// Exact matrix data for owner {owner} at ({x},{y}).\n']
    specs={}; combined=hashlib.sha256()
    for name in MATRIX_NAMES:
        a=arrays[name][y,x]; kind='f32' if a.dtype==np.dtype('float32') else 'u16'
        need(a.dtype in (np.dtype('float32'),np.dtype('uint16')),'Matrix element type')
        data=a.astype('<f4' if kind=='f32' else '<u2',copy=False).tobytes()
        combined.update(data)
        specs[name]=dict(extent=len(a),dtype='f4' if kind=='f32' else 'u2',**ident(data),all_zero=not any(data))
        literals=([f'@bitcast(f32, @as(u32, 0x{int(v):08x}))' for v in a.view('u4')]
                  if kind=='f32' else [str(int(v)) for v in a])
        lines.append(f'const {name} = [{len(a)}]{kind}{{\n')
        lines.extend('    '+', '.join(literals[i:i+16])+',\n' for i in range(0,len(a),16))
        lines.append('};\n')
    raw=''.join(lines).encode()
    # Decode textual initializers independently, including every inactive slot.
    for name in MATRIX_NAMES:
        a=arrays[name][y,x]; kind='f32' if a.dtype==np.dtype('float32') else 'u16'
        matches=re.findall(r'const '+name+r' = \['+str(len(a))+r'\]'+kind+r'\{(.*?)\};',raw.decode(),re.S)
        need(len(matches)==1,'Unique literal backing '+name)
        values=(np.asarray([int(v,16) for v in re.findall(r'0x([0-9a-f]{8})',matches[0])],dtype='<u4')
                if kind=='f32' else np.asarray([int(v) for v in re.findall(r'\d+',matches[0])],dtype='<u2'))
        need(values.tobytes()==a.tobytes(),'Exact emitted literal readback '+name)
    return raw,specs,combined.hexdigest()


def render_layout(parent,g,selector,selected):
    parsed=selector.parse_layout(parent,1000,('kernel.csl','stub.csl'))
    text=parsed['text']; blocks=parsed['blocks']; template=blocks[0]['text']
    prefix=text[:blocks[0]['start']]
    old='@comptime_assert(prows == 25 and pcols == 40);'
    need(prefix.count(old)==1,'Original shape assertion')
    prefix=prefix.replace(old,f'@comptime_assert(prows == {g["height"]} and pcols == {g["width"]});')
    suffix=text[blocks[-1]['end']:]
    produced=[]
    for owner in range(g['owners']):
        y,x=divmod(owner,g['width']); body=template
        for before,after in (('const pcol_id: u16 = 0;',f'const pcol_id: u16 = {x};'),
                             ('const prow_id: u16 = 0;',f'const prow_id: u16 = {y};'),
                             ('matrix/pe_0000.csl',f'matrix/pe_{owner:04d}.csl')):
            need(body.count(before)==1,'Tile template anchor'); body=body.replace(before,after,1)
        need(body.count('"kernel.csl"')==1,'Template full kernel')
        if selected is not None and owner not in selected:
            body=body.replace('"kernel.csl"','"stub.csl"')
        produced.append(body)
    result=(prefix+'\n    '.join(produced)+suffix).encode()
    need(result.count(b'@set_tile_code(')==g['owners'],'Exactly one assignment per owner')
    need(result.count(b'"kernel.csl"')==(g['owners'] if selected is None else len(selected)),'Real owner count')
    return result


def generate(output,width,height,full=False):
    import csl_transform
    started=time.monotonic(); output=Path(output)
    need(not output.exists() and output.resolve().parent==HERE,'Exclusive fresh output under grid_pilot_v1')
    g=geo.geometry(width,height); schedule=geo.schedule(g)
    baseline=json.loads(pinned(BASE/'manifest.json',BASE_SHA))
    parent={}
    for name,pin in baseline['source_files'].items():
        if not name.startswith('matrix/') and name!='source-manifest.json':
            parent[name]=pinned(BASE/'source'/name,pin['sha256'])
            need(ident(parent[name])==pin,'Complete parent source identity')
    for name,digest in PINS.items():pinned(FROZEN/name,digest)
    permutation_raw=pinned(PERM,PERM_SHA)
    with np.load(io.BytesIO(permutation_raw),allow_pickle=False) as z:
        p=z['new_to_old'].copy(); inverse=z['old_to_new'].copy()
    need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Exact permutation bijection')
    bundle=helper('overnight_research_20260910/sdk_baseline_v1/host/native_bundle.py',
        'a73f9eb244d96bcbf041e691bcadec644aa4c63b8c41df3a08185d3534971ea0','grid_native_bundle')
    decoder=helper('continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/generate.py',
        '6ddd7aec9a9adf086dbe1c6f027cd3f43be7624d0dccc32a365db2f86dd64e48','grid_original_decoder')
    selector=helper('continuation_research_20260914/resident_pcg_v1/memory_probe_v1/selection.py',
        '3525b4794f1d80591e206d2e0287b4959b0d7842bc9788cb072328372071ac4a','grid_stub_helper')
    original=sparse.load_npz(FROZEN/'h32_csr.npz'); bundle.validate_csr(original)
    need(original.shape==(3000,3000) and original.nnz==1259670,'Exact frozen scientific system')
    matrix=original[p,:][:,p].tocsr(); matrix.sort_indices()
    upstream,adapter=bundle.load_helpers()
    info,_,roundtrip=bundle.pack_matrix(matrix,width,height,upstream,adapter)
    caps={k:int(info[k]) for k in ('max_local_nnz','max_local_nnz_cols','max_local_nnz_rows')}
    if (width,height)==(50,30):need(list(caps.values())==[953,60,100],'Prospective 50x30 capacities')
    arrays={name:info[name].copy() for name in MATRIX_NAMES}
    decoded=decoder.original_coordinate_check(arrays,p,original,width,height)
    l=g['local_size']; inputs=np.empty((height,width,2*l),dtype='<u4')
    with np.load(FROZEN/'solver-inputs.npz',allow_pickle=False) as z:
        need(set(z.files)=={'chi','B','w'},'Only actual source inputs')
        need(np.array_equal(z['B'].view('u4'),z['w'].view('u4')) and np.all(z['B']>0),'Jacobi B equals w')
        for i,name in enumerate(('chi','B')):
            v=z[name]; need(v.shape==(3000,) and v.dtype==np.dtype('float32') and np.isfinite(v).all(),'Input shape/type')
            inputs[:,:,i*l:(i+1)*l]=v[p].view('u4').reshape(height,width,l)
            need(np.array_equal(inputs[:,:,i*l:(i+1)*l].reshape(3000)[inverse],v.view('u4')),'Exact input inverse')
    changed=csl_transform.transform_sources(parent['kernel.csl'],parent['hypersparse_spmv/pe.csl'],
        width=width,height=height,local_size=l,max_local_nnz=caps['max_local_nnz'],phase_counts=tuple(schedule['phase_counts']))
    largest=int(np.argmax(arrays['local_nnz'][:,:,0]))
    selected=None if full else sorted({0,width-1,width+1,(height//2)*width+width//2,g['owners']-width,g['owners']-1,largest})
    files={n:raw for n,raw in parent.items() if n not in ('stub.csl','kernel.csl','layout.csl','hypersparse_spmv/pe.csl','ownership_layout.csl','protocol.csl')}
    files['kernel.csl']=changed['kernel']; files['hypersparse_spmv/pe.csl']=changed['native']
    files['ownership_layout.csl']=geo.render_ownership(schedule)
    files['protocol.csl']=geo.render_protocol(parent['protocol.csl'],g)
    files['layout.csl']=render_layout(parent['layout.csl'],g,selector,selected)
    if not full:files['stub.csl'],stub_proof=selector.make_stub(files['layout.csl'],files['kernel.csl'])
    else:stub_proof=None
    tiles=[]; payloads=set()
    for owner in range(g['owners']):
        raw,specs,payload=matrix_module(arrays,owner,width)
        need(payload not in payloads,'Unique owner payload'); payloads.add(payload)
        name=f'matrix/pe_{owner:04d}.csl'; files[name]=raw
        y,x=divmod(owner,width); tiles.append(dict(owner=owner,x=x,y=y,module=name,payload_sha256=payload,arrays=specs))
    matrixbuf=io.BytesIO(); np.savez_compressed(matrixbuf,**arrays)
    inputbuf=io.BytesIO(); np.savez_compressed(inputbuf,pilot_input_bits=inputs)
    input_raw=inputbuf.getvalue(); matrix_raw=matrixbuf.getvalue()
    files['source-manifest.json']=json_bytes(dict(schema='qeq-resident-grid-csl-v1',
        status='GENERATED_UNCOMPILED',geometry=g,outputs={n:ident(raw) for n,raw in files.items()},
        selected_owners=selected,stub_grid_must_never_run=not full,
        source_matrix_sha256=PINS['h32_csr.npz'],permutation_sha256=PERM_SHA))
    manifest=dict(schema='qeq-resident-grid-source-v1',status='PASS_SOURCE_PREPARATION_ONLY',geometry=g,capacities=caps,
        params=dict(nrows=3000,ncols=3000,pcols=width,prows=height,**caps,local_vec_sz=l,local_out_vec_sz=l,y_pad_start_row_idx=g['row_band']),
        nnz=1259670,selected_owners=selected,real_owner_count=g['owners'] if full else len(selected),
        stub_count=0 if full else g['owners']-len(selected),stub_grid_must_never_run=not full,
        source_matrix_sha256=PINS['h32_csr.npz'],permutation_sha256=PERM_SHA,parent_manifest_sha256=BASE_SHA,
        original_coordinate_check=decoded,packing_roundtrip=roundtrip,csl_transformation=changed['manifest'],
        input_archive=ident(input_raw),matrix_archive=ident(matrix_raw),matrix_symbol_order=list(MATRIX_NAMES),tiles=tiles,
        sources={n:ident(raw) for n,raw in files.items()},stub_proof=stub_proof,
        helper_sources={n:ident((HERE/n).read_bytes()) for n in ('generate.py','geometry.py','csl_transform.py')},
        compiler_invocations=0,runtime_sessions=0,H_products=0,solver_runs=0,static_limit_bytes=48128,
        numerical_equivalence_to_old_trajectory_claimed=False,performance_claimed=False,full_grid_fit_proven=False,
        changed_geometry_requires_new_numerical_replay=True,wall_seconds=time.monotonic()-started)
    writes={'source/'+n:raw for n,raw in files.items()}
    writes.update({'input/arrays.npz':input_raw,'input/matrix.npz':matrix_raw,'schedule.json':json_bytes(schedule),
                   'pilot_math.csl':changed['fragment']})
    manifest['files']={n:ident(raw) for n,raw in writes.items()}
    writes['manifest.json']=json_bytes(manifest)
    for name,digest in PINS.items():pinned(FROZEN/name,digest)
    output.mkdir(exist_ok=False)
    for name,raw in writes.items():
        path=output/name; path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
        need(path.read_bytes()==raw,'Written artifact verification '+name)
    print(json.dumps({k:manifest[k] for k in ('status','geometry','capacities','selected_owners','stub_count','wall_seconds')},indent=2))
    return manifest


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--width',type=int,default=50);ap.add_argument('--height',type=int,default=30)
    ap.add_argument('--full',action='store_true');a=ap.parse_args();generate(a.output,a.width,a.height,a.full)
