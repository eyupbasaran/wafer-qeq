"""Local fixed-order storage feasibility; four predeclared 1000-PE shapes only.

No candidate source, compiler, simulator, solve, reorder or numeric threshold
search. Exact sparse matrix bits are preserved. Output directory is exclusive.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import time

import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only/h32_csr.npz'
H_SHA = '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
PART = ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'
PERM_SHA = '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
ARCHIVE_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
AUDIT = ROOT/'continuation_research_20260928/cho105_review_v1/elf-audit-v2/result.json'
AUDIT_SHA = 'd7f78f96fa876fbe8efadd9791a45e56570170a8ca2a6652035409d8c3029fad'
BUILD = ROOT/'continuation_research_20260928/cho105_compile_v1/retrieval-v1/retrieved/build'
GEOMETRIES = ((20,50),(25,40),(40,25),(50,20))
MATRIX = ('mat_vals_buf','mat_rows_buf','mat_col_idx_buf','mat_col_loc_buf','mat_col_len_buf',
          'y_rows_init_buf','local_nnz','local_nnz_cols','local_nnz_rows')
ROW_SCRATCH = {'y_vals_north_buf':4,'y_rows_north_buf':2,'y_vals_south_buf':4,'y_rows_south_buf':2,
               'y_corr_north_buf':4,'y_corr_south_buf':4,'y_vals_west_buf':4,'y_rows_west_buf':2,
               'y_vals_east_buf':4,'y_rows_east_buf':2,'y_rows_west_scratch':2,'y_rows_east_scratch':2}


def need(ok, label):
    if not ok: raise ValueError(label)


def ident(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(path, sha):
    need(path.is_file() and not path.is_symlink(), 'Regular input')
    raw=path.read_bytes();need(ident(raw)['sha256']==sha,'Pinned '+str(path));return raw


def count_blocks(h,width,height):
    n=h.shape[0];need(n%width==0 and n%height==0 and width*height==1000,'Fixed full coverage')
    rb,cb=n//height,n//width;blocks=[];details=[]
    for y in range(height):
        for x in range(width):
            block=h[rb*y:rb*(y+1),cb*x:cb*(x+1)].tocsc();block.sort_indices()
            rows=np.unique(block.indices);cols=np.flatnonzero(np.diff(block.indptr))
            need(block.has_sorted_indices and block.has_canonical_format,'Canonical CSC block')
            details.append(dict(owner=y*width+x,x=x,y=y,nnz=block.nnz,rows=len(rows),cols=len(cols)))
            blocks.append((block,rows,cols))
    need(sum(v['nnz'] for v in details)==1259670,'All coefficients preserved')
    nz=max(v['nnz'] for v in details);nr=max(v['rows'] for v in details);nc=max(v['cols'] for v in details)
    need(nz<65536 and nr<=rb and nc<=cb,'Native16-bit count capacities')
    arrays={name:[] for name in MATRIX}
    # Exact native CSC arrays, including zero capacity padding, as used by the
    # existing implementation. These are not saved as runtime/candidate inputs.
    for block,rows,cols in blocks:
        arr={'mat_vals_buf':np.zeros(nz,dtype='<f4'),'mat_rows_buf':np.zeros(nz,dtype='<u2'),
             'mat_col_idx_buf':np.zeros(nc,dtype='<u2'),'mat_col_loc_buf':np.zeros(nc,dtype='<u2'),
             'mat_col_len_buf':np.zeros(nc,dtype='<u2'),'y_rows_init_buf':np.zeros(nr,dtype='<u2'),
             'local_nnz':np.array([block.nnz],dtype='<u2'),'local_nnz_cols':np.array([len(cols)],dtype='<u2'),
             'local_nnz_rows':np.array([len(rows)],dtype='<u2')}
        arr['mat_vals_buf'][:block.nnz]=block.data
        arr['mat_rows_buf'][:block.nnz]=np.searchsorted(rows,block.indices)
        arr['mat_col_idx_buf'][:len(cols)]=cols
        arr['mat_col_loc_buf'][:len(cols)]=block.indptr[cols]
        arr['mat_col_len_buf'][:len(cols)]=np.diff(block.indptr)[cols]
        arr['y_rows_init_buf'][:len(rows)]=rows
        # Independently restore the full CSC block from emitted active arrays.
        for k,col in enumerate(cols):
            at=int(arr['mat_col_loc_buf'][k]);size=int(arr['mat_col_len_buf'][k])
            np.testing.assert_array_equal(rows[arr['mat_rows_buf'][at:at+size]],block.indices[block.indptr[col]:block.indptr[col+1]])
            np.testing.assert_array_equal(arr['mat_vals_buf'][at:at+size].view('<u4'),block.data[block.indptr[col]:block.indptr[col+1]].view('<u4'))
        for name in MATRIX: arrays[name].append(arr[name])
    arrays={name:np.stack(value).reshape(height,width,-1) for name,value in arrays.items()}
    counts=np.array([r['nnz'] for r in details]);matrix_bytes=6*nz+6*nc+2*nr+6
    row_scratch=36*nr;hq_packet=4*(2*rb+1);column_observation=4*cb
    return dict(width=width,height=height,PEs=1000,local_vector_rows=3,row_block=rb,column_block=cb,
                max_local_nnz=nz,max_local_rows=nr,max_local_cols=nc,min_nnz=int(counts.min()),
                mean_nnz=float(counts.mean()),imbalance=float(counts.max()/counts.mean()),
                worst_owners=[r['owner'] for r in details if r['nnz']==nz],
                nine_matrix_bytes=matrix_bytes,row_scratch_declared_bytes=row_scratch,
                ordered_packet_declared_bytes=hq_packet,column_observation_declared_bytes=column_observation,
                total_explicit_scaling_bytes=matrix_bytes+row_scratch+hq_packet+column_observation,
                retained_u32_gather_mask_adaptation_needed=height>32,blocks=details),arrays


def elf_objects(raw):
    need(raw[:6]==b'\x7fELF\x02\x01','ELF64LE')
    h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
    sections=[struct.unpack_from('<IIQQQQIIQQ',raw,h[5]+h[10]*i) for i in range(h[11])]
    def string(table,at):
        need(0<=at<len(table) and b'\0' in table[at:],'String bounds')
        return table[at:].split(b'\0',1)[0].decode()
    names=sections[h[12]];st=raw[names[4]:names[4]+names[5]]
    section_rows=[dict(name=string(st,s[0]),type=s[1],flags=s[2],address=s[3],bytes=s[5]) for s in sections]
    objects=[]
    for s in sections:
        if s[1]!=2:continue
        names=sections[s[6]];strings=raw[names[4]:names[4]+names[5]]
        need(s[9]==24 and s[5]%24==0,'Symbol shape')
        for at in range(s[4],s[4]+s[5],24):
            ni,info,_,si,address,size=struct.unpack_from('<IBBHQQ',raw,at)
            if info&15!=1 or not size or not 0<si<len(sections) or address>=49152:continue
            name=string(strings,ni)
            canonical=re.sub(r'^\$\$csl_base_address\$\$\d+\$\$', '',name)
            objects.append(dict(name=canonical,symbol=name,address=address,bytes=size,section=section_rows[si]['name']))
    return objects,section_rows


def main(out):
    started=time.monotonic();need(not out.exists(),'Fresh output')
    pinned(FROZEN,H_SHA);pinned(PART/'permutation.npz',PERM_SHA);pinned(PART/'input-v1/arrays.npz',ARCHIVE_SHA)
    audit=json.loads(pinned(AUDIT,AUDIT_SHA))
    h=sparse.load_npz(FROZEN)
    need(h.shape==(3000,3000) and h.nnz==1259670 and h.dtype==np.float32,'Original complete matrix')
    with np.load(PART/'permutation.npz') as z: p=z['new_to_old'].copy()
    need(p.dtype==np.int64 and np.array_equal(np.sort(p),np.arange(3000)),'Preserved permutation bijection')
    matrix=h[p,:][:,p].tocsr();matrix.sort_indices()
    rows=[];archive={}
    for width,height in GEOMETRIES:
        row,arrays=count_blocks(matrix,width,height)
        if (width,height)==(40,25):
            with np.load(PART/'input-v1/arrays.npz',allow_pickle=False) as old:
                for name in MATRIX:
                    need(arrays[name].tobytes()==old['input_'+name].tobytes(),'Exact retained40x25 packing '+name)
            need(row['nine_matrix_bytes']==8976 and row['max_local_nnz']==1380,'Baseline capacity reproduction')
        row['array_families']={name:dict(shape=list(a.shape),dtype=a.dtype.str,**ident(a.tobytes())) for name,a in arrays.items()}
        archive[f'counts_{width}x{height}']=np.array([[v['nnz'],v['rows'],v['cols']] for v in row['blocks']],dtype='<u4')
        rows.append(row)
    observed=[]
    wanted=set(MATRIX)|set(ROW_SCRATCH)|{'q_column_bits','hq_packet'}
    for item in audit['images']:
        data=pinned(BUILD/item['file'],item['sha256']);objects,sections=elf_objects(data)
        tracked=[o for o in objects if o['name'] in wanted]
        observed.append(dict(file=item['file'],owner=item['owner'],memory_end=item['low_memory_end'],
                             tracked=tracked,low_sections=[s for s in sections if s['flags']&2 and s['bytes'] and s['address']<49152]))
    need(len(observed)==35,'All35 anchor images parsed')
    anchor=dict(nine_matrix_bytes=1926,row_scratch_declared_bytes=36*15,
                ordered_packet_declared_bytes=4*31,column_observation_declared_bytes=4*21,memory_end=42032)
    anchor['explicit_scaling_bytes']=sum(anchor[k] for k in ('nine_matrix_bytes','row_scratch_declared_bytes','ordered_packet_declared_bytes','column_observation_declared_bytes'))
    for row in rows:
        row['matrix_only_extrapolated_end']=42032-1926+row['nine_matrix_bytes']
        row['full_declared_scaling_extrapolated_end']=42032-anchor['explicit_scaling_bytes']+row['total_explicit_scaling_bytes']
        row['matrix_only_over_reserved_ceiling']=row['matrix_only_extrapolated_end']-48128
        row['full_declared_over_reserved_ceiling']=row['full_declared_scaling_extrapolated_end']-48128
    result=dict(schema='four-fixed-sdk1000-geometries-storage-feasibility-v1',
                input_order='existing authenticated seed-0 symmetric permutation; no new reorder',
                original_H_sha256=H_SHA,permutation_sha256=PERM_SHA,retained_packing_sha256=ARCHIVE_SHA,
                CHO105_anchor_audit_sha256=AUDIT_SHA,predeclared_geometries=GEOMETRIES,
                rows=rows,CHO105_anchor=anchor,actual_anchor_images=observed,
                source_generated=False,compiler_invocations=0,runtime_sessions=0,solves=0,
                linked_fit_proven=False,projection_is_bound=False,wall_seconds=time.monotonic()-started,
                script=ident(Path(__file__).read_bytes()))
    out.mkdir()
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    with (out/'counts.npz').open('xb') as f:np.savez_compressed(f,**archive)
    print(json.dumps({'output':str(out),'rows':[{k:v for k,v in r.items() if k not in ('blocks','array_families')} for r in rows],
                      'anchor':anchor,'wall_seconds':result['wall_seconds']},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=HERE/'evidence-v1')
    main(parser.parse_args().output)
