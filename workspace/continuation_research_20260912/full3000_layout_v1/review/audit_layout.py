"""Independent CSR structure/memory/ownership audit; no SpMV or solver calls."""
import os
for _key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_key]='1'
import time
START=time.perf_counter()
import argparse
from collections import Counter
import hashlib
import importlib.util
from pathlib import Path
import sys
import traceback
import zipfile
import numpy as np

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only'
QUALIFIED=WORKSPACE/'continuation_research_20260911/warm_start_v1/review'
COMMON_PATH=QUALIFIED/'audit_common.py'
COMMON_SHA='8b0751b39a652e901756b281177ef2adc9e0dbbf7661ab46f528c47670488b48'
with COMMON_PATH.open('rb') as _f:
    if hashlib.file_digest(_f,'sha256').hexdigest()!=COMMON_SHA:raise ValueError('Pinned independent custody helper')
_spec=importlib.util.spec_from_file_location('full3000_independent_custody',COMMON_PATH)
common=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(common)
need=common.need
PINS={'manifest.json':'8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65',
      'h32_csr.npz':'762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
      'solver-inputs.npz':'6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'}
AUDIT_SHA='f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee'
OUTER_SHA='91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c'


def integer(value,label):
    need(type(value) is int and value>=0,'Nonnegative exact integer '+label)
    return value


def align4(value):return (int(value)+3)//4*4


def stock_bytes(z,c,r,lin=3,lout=3,aligned=True):
    """Enumerate separate source arrays, without counts/scratch/code/scalars."""
    sizes=[4*z,2*z,2*c,2*c,2*c,2*r]+[4*lin]*5+[4*r,2*r]*4+[4*lout]
    return sum(align4(v) for v in sizes) if aligned else sum(sizes)


def reconstruct_counts(n,width,height,indptr,indices,data,guard=lambda:None):
    need(type(n) is int and type(width) is int and type(height) is int and n>0 and width>0 and height>0,
         'Positive matrix/rectangle dimensions')
    need(n%width==n%height==0,'No matrix block padding')
    need(isinstance(indptr,np.ndarray) and indptr.ndim==1 and len(indptr)==n+1 and indptr.dtype.kind=='i', 'CSR pointer ABI')
    need(isinstance(indices,np.ndarray) and indices.ndim==1 and indices.dtype.kind=='i','CSR index ABI')
    need(isinstance(data,np.ndarray) and data.dtype==np.float32 and data.shape==indices.shape and np.isfinite(data).all(),'Finite FP32 coefficients')
    need(indptr[0]==0 and indptr[-1]==len(indices) and np.all(indptr[1:]>=indptr[:-1]),'CSR pointer closure')
    need(np.all((indices>=0)&(indices<n)),'CSR column bounds')
    by,bx=n//height,n//width
    block=np.zeros((height,width),np.int64)
    rows=np.zeros((height,width,by),np.int64)
    cols=np.zeros((height,width,bx),np.int64)
    for r in range(n):
        if r%64==0:guard()
        begin,end=int(indptr[r]),int(indptr[r+1]);columns=indices[begin:end]
        need(np.all(columns[1:]>columns[:-1]),'Canonical sorted unique CSR row')
        y,localrow=divmod(r,by)
        # Independent per-row counting; no producer/native-preprocess import.
        for rawcol in columns:
            x,localcol=divmod(int(rawcol),bx)
            block[y,x]+=1;rows[y,x,localrow]+=1;cols[y,x,localcol]+=1
    need(int(block.sum())==len(indices) and np.array_equal(rows.sum(axis=2),block) and np.array_equal(cols.sum(axis=2),block),
         'Independent entry conservation')
    capacities=dict(nnz=int(block.max()),nonempty_rows=int(np.count_nonzero(rows,axis=2).max()),
                    nonempty_cols=int(np.count_nonzero(cols,axis=2).max()),max_nnz_per_col=int(cols.max()))
    for name,value in capacities.items():need(0<=value<65535,'Native u16 capacity '+name)
    return dict(block_nnz=block,row_nnz=rows,col_nnz=cols),capacities


def expected_ownership(width,height,words=3):
    owners=width*height
    # Source owner IDs are row-major. Destination owner IDs are also physical
    # row-major, but their native-vector triplet is height*x+y.
    destination=[]
    for source in range(owners):
        dx,dy=divmod(source,height);destination.append(dy*width+dx)
    seen=set();cycles=[]
    for first in range(owners):
        if first in seen:continue
        cycle=[];v=first
        while v not in seen:
            seen.add(v);cycle.append(v);v=destination[v]
        need(v==first,'Permutation-cycle closure');cycles.append(cycle)
    need(sorted(destination)==list(range(owners)),'Rectangular destination bijection')
    fixed=[v for v,d in enumerate(destination) if v==d]
    # Both expressions enumerate identical global scalar IDs in each lane.
    rows=[words*(width*y+x)+j for y in range(height) for x in range(width) for j in range(words)]
    native=[words*(height*x+y)+j for y in range(height) for x in range(width) for j in range(words)]
    need(sorted(rows)==sorted(native)==list(range(owners*words)),'Complete scalar ownership coverage')
    for s,d in enumerate(destination):
        sy,sx=divmod(s,width);dy,dx=divmod(d,width)
        for lane in range(words):need(words*(width*sy+sx)+lane==words*(height*dx+dy)+lane,'Unchanged mapped lane')
    return destination,cycles,fixed


def check_ownership(raw,width,height):
    need(set(raw)=={'width','height','words_per_owner','destination','cycles','phases','fixed_points','tag','schedule_metrics'},'Ownership schema closure')
    need(raw['width']==width and raw['height']==height and raw['words_per_owner']==3,'Ownership dimensions')
    destination,cycles,fixed=expected_ownership(width,height)
    need(raw['destination']==destination and all(type(v) is int for v in raw['destination']),'Exact rectangular permutation')
    need(raw['cycles']==cycles,'All canonical cycles including singletons')
    need(raw['fixed_points']==fixed,'Fixed points')
    phases=raw['phases'];need(type(phases) is list and len(phases)==3,'Three matching phases')
    observed=[]
    for phase in phases:
        need(type(phase) is list,'Phase edge list');occupied=set()
        for edge in phase:
            need(type(edge) is list and len(edge)==2 and all(type(v) is int for v in edge),'Integer directed edge')
            s,d=edge;need(0<=s<width*height and 0<=d<width*height and s!=d,'Nonfixed owner bounds')
            need(destination[s]==d,'Correct permutation edge')
            need(s not in occupied and d not in occupied,'Phase is vertex-disjoint, not merely source-unique')
            occupied.update((s,d));observed.append((s,d))
    expected=[(s,d) for s,d in enumerate(destination) if s!=d]
    need(sorted(observed)==sorted(expected) and len(observed)==len(set(observed)),'Every nonfixed edge once')
    tag=raw['tag'];need(tag==dict(epoch_bits=16,kind_bits=6,owner_bits=10),'Nonoverlapping 32-bit tag fields')
    need(width*height<=2**tag['owner_bits'] and sum(tag.values())==32,'Owner and tag width limits')
    # Maximal fields occupy disjoint bits: epoch31..16, kind15..10, owner9..0.
    high=((2**16-1)<<16)|((2**6-1)<<10)|(2**10-1)
    need(high==2**32-1,'Packed tag coverage')
    metrics=dict(cycle_length_histogram={str(k):v for k,v in sorted(Counter(map(len,cycles)).items())},
        phase_packets=[len(v) for v in phases],remote_packets=len(expected),application_words_per_packet=4,
        application_words=4*len(expected),fixed_point_count=len(fixed))
    need(raw['schedule_metrics']==metrics,'Exact schedule metrics')
    if (width,height)==(40,25):need(metrics['phase_packets']==[496,496,4],'Prescribed rectangular three-phase counts')
    return metrics


def memory_counts(counts,capacities):
    z,c,r=[capacities[k] for k in ('nnz','nonempty_cols','nonempty_rows')]
    blocks=counts['block_nnz'];active_rows=np.count_nonzero(counts['row_nnz'],axis=2);active_cols=np.count_nonzero(counts['col_nnz'],axis=2)
    owners=blocks.size;stored=int(blocks.sum());slots=owners*z
    logical=stock_bytes(z,c,r,aligned=False);aligned=stock_bytes(z,c,r)
    counts_scratch=aligned+3*align4(2)+2*align4(2*r)
    specialized=max(stock_bytes(int(blocks[p]),int(active_cols[p]),int(active_rows[p])) for p in np.ndindex(blocks.shape))
    return dict(stock_logical_uniform_bytes=logical,stock_aligned_uniform_bytes=aligned,
        stock_aligned_plus_counts_and_row_scratch_bytes=counts_scratch,
        uncompiled_remaining_after_stock_counts_scratch_bytes=49152-counts_scratch,
        per_pe_specialized_stock_max_bytes=specialized,uniform_matrix_entry_slots=slots,
        stored_matrix_entries=stored,padded_matrix_entry_slots=slots-stored,matrix_entry_utilization=stored/slots if slots else 0.)


def occupancy_counts(counts):
    result={}
    for name,values in [('entries',counts['block_nnz']),('nonempty_rows',np.count_nonzero(counts['row_nnz'],axis=2)),
                        ('nonempty_cols',np.count_nonzero(counts['col_nnz'],axis=2))]:
        result[name]=dict(min=int(values.min()),max=int(values.max()),attaining_max_yx=np.argwhere(values==values.max()).tolist())
    return result


def source_value_contract(indptr,indices,data,n):
    need(np.all(data!=0),'Qualified source has no stored zero coefficients')
    for r in range(n):
        lo,hi=int(indptr[r]),int(indptr[r+1]);matches=np.flatnonzero(indices[lo:hi]==r)
        need(len(matches)==1 and data[lo+int(matches[0])]>0,'One positive source diagonal')


def load_source(matrix,custody):
    need(matrix.resolve()==(SOURCE/'h32_csr.npz').resolve(),'Fixed frame997 represented matrix path')
    prior=custody.read(QUALIFIED/'evidence-v1/result.json',AUDIT_SHA)
    outer=custody.read(QUALIFIED/'launch-v1/result.json',OUTER_SHA)
    need(prior['status']=='PASS_INDEPENDENT_WARM_START_SAVED_AUDIT','Qualified source audit')
    need(outer['passed'] is True and outer['known_terminated'] is True and outer['processes']==1 and outer['returncode']==0 and outer['failure'] is None,'Qualified source audit lifecycle')
    for name,pin in PINS.items():
        path=SOURCE/name;actual=custody.bind(path,pin)
        need(prior['inputs'][path.resolve().as_posix()]==actual,'Prior authenticated represented input')
    manifest=common.load_json(SOURCE/'manifest.json')
    need(manifest==dict(schema='temporal-fp32-solver-only-v1',case_id='R1_997',
        files={k:PINS[k] for k in ('h32_csr.npz','solver-inputs.npz')},n=3000,nnz=1259670,
        vector_names=['chi','B','w'],vector_dtype='float32'),'Exact source manifest')
    with zipfile.ZipFile(matrix) as z:
        members=z.infolist();names=[m.filename for m in members]
        need(len(names)==len(set(names)),'Unique CSR archive members')
        base={'data.npy','indices.npy','indptr.npy','shape.npy','format.npy'}
        need(set(names) in (base,base|{'_is_array.npy'}),'Closed SciPy CSR archive schema')
    keys={v[:-4] for v in names};arrays=common.archive(matrix,keys)
    need(arrays['format'].shape==() and arrays['format'].item()==b'csr','CSR archive format')
    need(arrays['shape'].shape==(2,) and arrays['shape'].dtype.kind=='i' and arrays['shape'].tolist()==[3000,3000],'Full matrix shape')
    if '_is_array' in arrays:need(arrays['_is_array'].shape==() and arrays['_is_array'].dtype==np.bool_,'SciPy array-kind flag')
    need(len(arrays['data'])==1259670,'Current frame nnz')
    return arrays


def audit(args,custody,guard):
    evidence=args.evidence.resolve();result=custody.read(evidence/'result.json')
    need(result['schema']=='full3000-layout-v1' and result['status']=='STRUCTURAL_PASS_UNCOMPILED','Count producer disposition')
    for name,want in dict(n=3000,width=40,height=25,rows_per_block=120,cols_per_block=75,nnz=1259670).items():
        need(type(result[name]) is int and result[name]==want,'Exact structural context '+name)
    for path,spec in result['inputs'].items():guard();custody.bind(Path(path),spec=spec)
    producer=HERE.parent/'host/count_frame.py'
    for source in (producer,producer.with_name('layout_model.py'),producer.with_name('test_layout.py'),COMMON_PATH):
        need(result['inputs'].get(source.resolve().as_posix())==common.identity(source),'Producer source identity '+source.name)
    outer_path=HERE.parent/'launch-v1/result.json';outer=custody.read(outer_path)
    common.outer_receipt(outer,180,producer,{'--matrix':args.matrix,'--output':evidence})
    need(result['resources']['process_cpu_seconds']<=outer['cpu_seconds'] and
         result['resources']['active_wall_seconds']<=outer['wall_seconds'],'Producer inner/outer resource accounting')
    matrix=load_source(args.matrix,custody)
    need(result['inputs'][args.matrix.resolve().as_posix()]==common.identity(args.matrix),'Producer matrix input custody')
    need(set(result['outputs'])=={'counts.npz','ownership.json'},'Closed producer outputs')
    for name,spec in result['outputs'].items():custody.bind(evidence/name,spec=spec)
    stored=common.archive(evidence/'counts.npz',{'block_nnz','row_nnz','col_nnz'})
    expected,capacities=reconstruct_counts(3000,40,25,matrix['indptr'],matrix['indices'],matrix['data'],guard)
    source_value_contract(matrix['indptr'],matrix['indices'],matrix['data'],3000)
    for name,want in expected.items():
        got=stored[name];need(got.dtype==np.int64 and got.shape==want.shape and np.array_equal(got,want),'Exact independent '+name)
    need(result['global_capacities']==capacities and all(type(v) is int for v in result['global_capacities'].values()),'Exact uniform capacity maxima')
    schedule=check_ownership(common.load_json(evidence/'ownership.json'),40,25)
    memory=memory_counts(expected,capacities);need(result['memory']==memory,'Explicit aligned/unaligned memory formulas')
    occupancy=occupancy_counts(expected);need(result['occupancy']==occupancy,'Independent occupancy extrema and attaining PEs')
    maxrow=int(np.diff(matrix['indptr']).max());empty=int(np.count_nonzero(expected['block_nnz']==0))
    need(result['maximum_global_row_entries']==maxrow and result['empty_blocks']==empty,'Global row and empty-block quantities')
    # Result is the sole control file outside the two authenticated outputs.
    present={p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}
    need(present=={'result.json','counts.npz','ownership.json'},'Exclusive structural output closure')
    return dict(status='PASS_INDEPENDENT_STRUCTURAL_AUDIT_UNCOMPILED',schema='full3000-independent-layout-audit-v1',
        n=3000,width=40,height=25,nnz=1259670,global_capacities=capacities,memory=memory,schedule_metrics=schedule,
        occupancy=occupancy,maximum_global_row_entries=maxrow,empty_blocks=empty,
        count_arrays_exact=True,rectangular_owner_bijection=True,phase_endpoint_disjointness=True,
        H_products=0,solver_calls=0,reference_reads=0,compiles=0,device_fit_qualified=False,
        scope='One represented frame only. Counted source arrays and named scratch are not complete code/runtime/solver/checkpoint occupancy; positive remaining bytes are not a fit or performance certificate.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('matrix','evidence','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(exist_ok=False)
    custody=common.Custody();guard=common.Guard(args.output,START,170)
    sources={'audit_layout.py':custody.bind(HERE/'audit_layout.py'),'audit_common.py':custody.bind(COMMON_PATH,COMMON_SHA)}
    try:result=audit(args,custody,guard);custody.postcheck(guard)
    except BaseException as error:result=dict(status='FAIL_INDEPENDENT_STRUCTURAL_AUDIT',error=repr(error),traceback=traceback.format_exc())
    result.update(inputs=custody.files,audit_sources=sources,resources=guard.report(),runtime=dict(python=sys.version,numpy=np.__version__))
    common.save(args.output/'result.json',result)
    try:guard.last=-float('inf');guard()
    except BaseException as error:common.save(args.output/'final_resource_failure.json',dict(error=repr(error)));return 2
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
