"""Frozen-input padding counterfactual only; no operator, compiler or network."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
RECEIPT_SHA = '9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173'
INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
INITIALIZER_SHA = 'a63629bae752b88b6a93aeed016a3867dc0485dd3da57bf8965a5c407c14e14a'


def need(ok, message):
    if not ok: raise ValueError(message)


def ident(raw): return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path): return json.loads(path.read_text())


def main(output):
    need(output.resolve().parent == HERE, 'Fresh analysis output must stay here')
    output.mkdir(exist_ok=False)
    root = BASE/'preloaded-compile-v1/retrieved'
    proof_raw = (root/'retrieval-manifest.json').read_bytes()
    need(ident(proof_raw)['sha256']==RECEIPT_SHA, 'Exact compile receipt')
    proof = json.loads(proof_raw)
    memory_raw = (root/'memory.json').read_bytes()
    need(ident(memory_raw)==proof['files']['memory.json'], 'Authenticated static memory')
    memory = json.loads(memory_raw)
    initializer_raw = (BASE/'preloaded_storage_v2/initialized-memory.json').read_bytes()
    need(ident(initializer_raw)['sha256']==INITIALIZER_SHA, 'Actual full storage-v2 proof')
    initializers = json.loads(initializer_raw)
    need(initializers['compute_images']==1000 and initializers['matrix_bytes_checked']==13686000,
         'Full initializer coverage')
    input_path = BASE/'input-v1/arrays.npz'
    need(ident(input_path.read_bytes())==dict(bytes=5405060,sha256=INPUT_SHA), 'Exact frozen input')
    with np.load(input_path,allow_pickle=False) as z:
        arrays = {n:z['input_'+n].copy() for n in ('local_nnz','local_nnz_cols','local_nnz_rows')}
    for value in arrays.values(): need(value.shape==(25,40,1) and value.dtype==np.dtype('u2'), 'Counter ABI')
    memory_by_name = {e['file']:e for e in memory['images'] if e['file'].startswith('bin/')}
    need(len(memory_by_name)==1000, 'Complete compute memory map')
    records=[];seen=set()
    for image in initializers['images']:
        owner=image['owner'];x=image['authored_x'];y=image['authored_y'];name=image['file']
        need(owner not in seen and (owner%40,owner//40)==(x,y), 'Unique authored owner')
        seen.add(owner)
        expected=proof['files']['build/'+name]
        need(ident((root/'build'/name).read_bytes())==expected
             and image['bytes']==expected['bytes'] and image['sha256']==expected['sha256'], 'Unchanged exact ELF')
        m=memory_by_name[name]
        counts={n:int(a[y,x,0]) for n,a in arrays.items()}
        for n,a in arrays.items():
            need(ident(a[y,x].tobytes())['sha256']==image['objects'][n]['sha256'], 'ELF count matches frozen owner')
        nz,nc,nr=(counts[n] for n in ('local_nnz','local_nnz_cols','local_nnz_rows'))
        need(0<nz<=2165 and 0<nc<=75 and 0<nr<=120, 'Fixed positive capacities')
        saving_nnz=6*(2165-nz);saving_cols=6*(75-nc);saving_rows=2*(120-nr)
        sections=m['allocated_low_sections']
        text=sum(s['bytes'] for s in sections if s['name']=='.text')
        end=m['low_memory_end']
        records.append(dict(owner=owner,x=x,y=y,file=name,nnz=nz,nnz_cols=nc,nnz_rows=nr,
            text_bytes=text,actual_static_end=end,actual_headroom=49152-end,
            nnz_raw_saving=saving_nnz,cols_raw_saving=saving_cols,rows_raw_saving=saving_rows,
            projected_nnz_only_end=end-saving_nnz,
            projected_nnz_cols_end=end-saving_nnz-saving_cols,
            projected_all_metadata_end=end-saving_nnz-saving_cols-saving_rows))
    need(seen==set(range(1000)), 'All owners represented')
    records.sort(key=lambda r:r['owner'])
    def limiting(field):
        return sorted(records,key=lambda r:(-r[field],r['owner']))[:12]
    scenarios={}
    for name,field in [('current','actual_static_end'),('nnz_only','projected_nnz_only_end'),
                       ('nnz_and_columns','projected_nnz_cols_end'),('all_stationary_metadata','projected_all_metadata_end')]:
        worst=max(r[field] for r in records)
        scenarios[name]=dict(max_static_end=worst,min_headroom=49152-worst,
            headroom_gain_vs_current=48320-worst,limiting_tiles=limiting(field),
            all_worst_owners=[r['owner'] for r in records if r[field]==worst])
    summary=dict(status='PASS_FROZEN_TILE_PADDING_COUNTERFACTUAL_ONLY',compiled_saving_measured=False,
        runtime_executed=False,scientific_outputs_accessed=False,
        compile_receipt_sha256=RECEIPT_SHA,initializer_proof_sha256=INITIALIZER_SHA,
        input_sha256=INPUT_SHA,producer=ident(Path(__file__).read_bytes()),
        interpretation='Subtract exact declared padding bytes from each actual static end; assume unchanged code/layout. No linker, alignment, stack, SDK export or numerical guarantee.',
        geometry=dict(width=40,height=25,tiles=1000),
        counts={key:dict(min=min(r[key] for r in records),max=max(r[key] for r in records),
                         mean=statistics.mean(r[key] for r in records),median=statistics.median(r[key] for r in records))
                for key in ('nnz','nnz_cols','nnz_rows')},
        total_raw_savings={key:sum(r[key] for r in records) for key in ('nnz_raw_saving','cols_raw_saving','rows_raw_saving')},
        max_nnz_tiles=[r for r in records if r['nnz']==2165],
        max_text=max(r['text_bytes'] for r in records),
        max_nnz_tile_also_max_text=any(r['nnz']==2165 and r['text_bytes']==max(x['text_bytes'] for x in records) for r in records),
        scenarios=scenarios)
    with (output/'result.json').open('x') as f:json.dump(summary,f,indent=2,allow_nan=False)
    with (output/'tiles.json').open('x') as f:json.dump(records,f,indent=2,allow_nan=False)
    print(json.dumps({k:summary[k] for k in ('status','counts','total_raw_savings','max_nnz_tiles','max_text','max_nnz_tile_also_max_text')},indent=2))
    print(json.dumps({n:{k:v for k,v in s.items() if k!='limiting_tiles'} for n,s in scenarios.items()},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    main(p.parse_args().output)
