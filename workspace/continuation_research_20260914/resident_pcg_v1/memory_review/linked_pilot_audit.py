"""Independent linked pilot ABI/static-memory inspector; stdlib, no execution.

All file access is read-only except one fresh local output directory. A PASS
does not establish dynamic stack safety, loading, runtime correctness or timing.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
BASE = WORKSPACE/'continuation_research_20260912/full3000_operator_v1'
BASELINE = BASE/'permutation-compile-v1/retrieved/build'
BASELINE_RECEIPT = 'f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'
INITIALIZER_SHA = '6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'
SCANNER_SHA = '86c37908cd753d3a3188205d84d3ae13d14165e4e6b0f7ae5084bc45fb254da0'
GATE_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
MANIFEST_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
LIMIT, RESERVED_ENDPOINT = 49152, 48128
BACKINGS = {
    'pilot_input_bits': 24, 'pilot_status': 64, 'pilot_vectors': 48,
    'pilot_sums': 96, 'pilot_scalars': 184, 'pilot_h_trace': 840,
    'pilot_time': 342, 'pilot_q': 12, 'pilot_r': 12, 'pilot_p': 12,
    'pilot_z': 12, 'pilot_v': 12, 'pilot_live': 64,
    'pilot_aa': 4, 'pilot_ab': 4, 'pilot_ac': 4, 'pilot_clock': 6,
}
assert sum(BACKINGS.values()) == 1740
OPTIONAL_STATE = {'pilot_phase': 2, 'pilot_armed': 2, 'pilot_divs': 2, 'pilot_roots': 2}
POINTERS = {'pilot_input_ptr','pilot_status_ptr','pilot_vectors_ptr','pilot_sums_ptr',
            'pilot_scalars_ptr','pilot_h_trace_ptr','pilot_time_ptr'}
PARAMS = dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
              max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,
              local_out_vec_sz=3,y_pad_start_row_idx=120)


def need(ok, message):
    if not ok: raise ValueError(message)


def ident(data):
    return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'regular evidence file: '+str(path))
    return path.read_bytes()


def load(path, digest, name):
    need(ident(read(path))['sha256'] == digest, 'pinned helper: '+name)
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def helpers():
    return (load(BASE/'permutation_storage_v1/elf_initializers.py',INITIALIZER_SHA,'pilot_init_independent'),
            load(BASE/'preloaded_review_v1/memory_audit.py',SCANNER_SHA,'pilot_symbols_independent'),
            load(BASE/'compile-v3/retrieved/elf_gate.py',GATE_SHA,'pilot_lowmemory_independent'))


def canonical(name):
    match = re.fullmatch(r'\$\$csl_base_address\$\$[0-9]+\$\$(.+)',name)
    return match.group(1) if match else name


def named_backings(sections, symbols, require_pilot):
    """Pure structure checks, separately unit-tested with adversarial inventories."""
    candidates = {}
    for item in symbols:
        if item['type'] != 1: continue
        name = canonical(item['name'])
        if name.startswith('pilot_'):
            candidates.setdefault(name,[]).append(item)
    if not require_pilot:
        need(not candidates, 'baseline has no pilot backing')
        return dict(named_backing_bytes=0, backings={}, optional_state={}, pointers={}, unknown={})
    need(set(BACKINGS).issubset(candidates), 'all 17 explicit pilot backings required; missing '+
         ','.join(sorted(set(BACKINGS)-set(candidates))))
    objects, state, pointers, unknown = {}, {}, {}, {}
    for name,matches in candidates.items():
        unique = {(s['address'],s['bytes'],s['section_index']):s for s in matches}
        need(len(unique) == 1, 'multiple distinct pilot backings: '+name)
        obj = next(iter(unique.values()))
        need(obj['section_flags'] & 3 == 3 and obj['section_type'] in (1,8),
             'pilot object requires writable allocated data: '+name)
        need(0 <= obj['address'] and obj['address']+obj['bytes'] <= LIMIT,
             'pilot object low-SRAM bounds: '+name)
        row = dict(obj, symbol_aliases=sorted(s['name'] for s in matches))
        if name in BACKINGS:
            need(obj['bytes'] == BACKINGS[name], 'exact pilot backing size: '+name)
            objects[name] = row
        elif name in OPTIONAL_STATE:
            need(obj['bytes'] == OPTIONAL_STATE[name], 'exact emitted pilot state size: '+name)
            state[name] = row
        elif name in POINTERS:
            # Source pointers can fold away. Emitted storage is reported, not assumed free.
            need(obj['bytes'] in (2,4), 'unexpected emitted pointer width: '+name)
            pointers[name] = row
        else:
            unknown[name] = row
    ranges = sorted((o['address'],o['address']+o['bytes'],name)
                    for name,o in {**objects,**state,**pointers,**unknown}.items())
    need(all(a[1] <= b[0] for a,b in zip(ranges,ranges[1:])), 'pilot backing overlap')
    for name,obj in objects.items():
        for other in symbols:
            if other['type'] != 1 or other['section_index'] != obj['section_index']: continue
            if canonical(other['name']) == name: continue
            overlap = max(obj['address'],other['address']) < min(obj['address']+obj['bytes'],other['address']+other['bytes'])
            need(not overlap, 'pilot overlaps another object: '+name+'/'+other['name'])
    return dict(named_backing_bytes=sum(o['bytes'] for o in objects.values()),
                backings=objects,optional_state=state,pointers=pointers,unknown=unknown,
                optional_state_bytes=sum(o['bytes'] for o in state.values()),
                pointer_bytes=sum(o['bytes'] for o in pointers.values()),
                unknown_pilot_bytes=sum(o['bytes'] for o in unknown.values()))


def loads(data):
    h = struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    poff,psize,pcount = h[4],h[8],h[9]
    need(psize == 56 and poff+pcount*psize <= len(data),'program table shape')
    return [struct.unpack_from('<IIQQQQQQ',data,poff+i*psize) for i in range(pcount)]


def image(data, name, require_pilot, init, scanner, gate):
    memory = gate.inspect_elf(data,name,True)
    sections,symbols = scanner.parse_symbols(data)
    named = named_backings(sections,symbols,require_pilot)
    ph = loads(data)
    low_loads = [p for p in ph if p[0] == 1 and p[3] < LIMIT]
    need(low_loads,'low PT_LOAD inventory')
    for obj in named['backings'].values():
        cover = [p for p in low_loads if p[3] <= obj['address'] and obj['address']+obj['bytes'] <= p[3]+p[6]]
        need(cover,'pilot backing fully covered by PT_LOAD memory: '+obj['name'])
        if obj['section_type'] == 1:
            section = sections[obj['section_index']]
            start = section['offset']+obj['address']-section['address']
            payload = data[start:start+obj['bytes']]
            need(len(payload) == obj['bytes'] and not any(payload),'pilot @zeros PROGBITS initialization: '+obj['name'])
            need(any(p[3] <= obj['address'] and obj['address']+obj['bytes'] <= p[3]+p[5]
                     and p[2]+obj['address']-p[3] == start for p in cover),
                 'pilot initialized backing file PT_LOAD coverage: '+obj['name'])
    initializers = init.initialized_objects(data)
    # The known matrix nonzero payloads support meaningful complete-copy scans.
    # Zero-filled pilot arrays do not: many unrelated BSS ranges are also zeros.
    detail = scanner.image_detail(data,name)
    need(not detail['full_large_array_duplicate_candidates'],'duplicate complete large matrix payload')
    low = [s for s in sections if s['flags'] & 2 and s['bytes'] and s['address'] < LIMIT]
    endpoint = max(memory['low_memory_end'],max(p[3]+p[6] for p in low_loads))
    object_names = {canonical(s['name']): dict(bytes=s['bytes'],section=s['section'],type=s['type'])
                    for s in symbols if s['type'] == 1 and s['section_flags'] & 2 and s['address'] < LIMIT}
    return dict(file=name,sha256=hashlib.sha256(data).hexdigest(),static_end=endpoint,
                section_end=memory['low_memory_end'],pt_load_end=max(p[3]+p[6] for p in low_loads),
                static_headroom=LIMIT-endpoint,reserve_pass=endpoint<=RESERVED_ENDPOINT,
                named=named,sections=low,object_names=object_names,
                matrix_payload_sha256=initializers['payload_sha256'],
                matrix_objects=initializers['objects'],
                full_large_matrix_duplicate_patterns=0)


def require_preruntime_inventory(names):
    need(not set(names) & {'generated/coord.elf','generated/default.elf','generated/MEMCPY_XY_ROUTES.elf'},
         'pre-runtime build only; generated runtime auxiliary found')


def authenticate(build, receipt_sha):
    build = Path(build)
    receipt_raw = read(build.parent/'retrieval-manifest.json')
    need(ident(receipt_raw)['sha256'] == receipt_sha,'exact supplied retrieval receipt')
    receipt = json.loads(receipt_raw)
    expected = {k[6:]:v for k,v in receipt['files'].items() if k.startswith('build/')}
    need(expected,'receipt contains build inventory')
    actual = {}
    for path in build.rglob('*'):
        need(not path.is_symlink() and path.resolve().is_relative_to(build.resolve()),'closed regular build paths')
        if path.is_file(): actual[path.relative_to(build).as_posix()] = ident(read(path))
    require_preruntime_inventory(actual)
    need(actual == expected,'exact closed retrieved build inventory')
    status_raw = read(build.parent/'logs/compile.status.json')
    need(ident(status_raw) == receipt['files']['logs/compile.status.json'],'bound compiler status')
    status = json.loads(status_raw)
    need(status['known_terminated'] is True and status['returncode'] == 0,'known-terminated successful compiler')
    return dict(receipt_sha256=receipt_sha,files=actual,compiler_known_terminated=True,compiler_returncode=0)


def inspect(build, receipt_sha, require_pilot, init, scanner, gate, by_payload):
    build = Path(build)
    custody = authenticate(build,receipt_sha)
    gate.check_params(json.loads(read(build/'out.json'))['params'],PARAMS)
    paths = sorted((build/'bin').glob('*.elf'))
    need(len(paths) == 1000,'exactly 1000 compute ELF files')
    records,seen = [],set()
    for path in paths:
        name = path.relative_to(build).as_posix()
        data = read(path)
        need(ident(data) == custody['files'][name],'ELF unchanged during inspection')
        record = image(data,name,require_pilot,init,scanner,gate)
        tile = by_payload.get(record['matrix_payload_sha256'])
        need(tile is not None and tile['owner'] not in seen,'unique complete matrix-payload owner')
        seen.add(tile['owner'])
        for key,obj in record['matrix_objects'].items():
            need(obj['bytes'] == tile['arrays'][key]['bytes'] and obj['sha256'] == tile['arrays'][key]['sha256'],
                 'exact complete nine-array coefficients and padding')
        record.update(owner=tile['owner'],authored_x=tile['x'],authored_y=tile['y'])
        records.append(record)
    need(seen == set(range(1000)),'complete owner coverage')
    custody.pop('files')
    return dict(custody=custody,compute_images=1000,images=records,
                max_static_end=max(r['static_end'] for r in records),
                minimum_static_headroom=min(r['static_headroom'] for r in records),
                all_reserve_pass=all(r['reserve_pass'] for r in records))


def compare(old,new):
    old_by = {r['owner']:r for r in old['images']}
    rows = []
    for row in sorted(new['images'],key=lambda r:r['owner']):
        baseline = old_by[row['owner']]
        old_sections = {s['name']:s for s in baseline['sections']}
        new_sections = {s['name']:s for s in row['sections']}
        section_deltas = {name: dict(bytes=new_sections.get(name,{}).get('bytes',0)-old_sections.get(name,{}).get('bytes',0),
                                    baseline_address=old_sections.get(name,{}).get('address'),
                                    candidate_address=new_sections.get(name,{}).get('address'))
                          for name in sorted(set(old_sections)|set(new_sections))}
        extra_objects = {k:v for k,v in row['object_names'].items() if k not in baseline['object_names']}
        changed_objects = {k:dict(baseline=baseline['object_names'][k],candidate=v)
                           for k,v in row['object_names'].items() if k in baseline['object_names'] and v != baseline['object_names'][k]}
        rows.append(dict(owner=row['owner'],static_end_delta=row['static_end']-baseline['static_end'],
                         section_deltas=section_deltas,new_objects=extra_objects,changed_object_abis=changed_objects))
    return dict(baseline_max_static_end=old['max_static_end'],candidate_max_static_end=new['max_static_end'],
                max_static_end_delta=new['max_static_end']-old['max_static_end'],paired_images=rows)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--build',type=Path)
    parser.add_argument('--receipt-sha256')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--baseline-self-check',action='store_true')
    args=parser.parse_args()
    need(args.output.resolve().parent==HERE,'fresh output child within memory_review')
    need(args.baseline_self_check or (args.build is not None and args.receipt_sha256 is not None),'candidate path and receipt required')
    args.output.mkdir(exist_ok=False)
    result=dict(status='FAIL_LINKED_PILOT_ABI_STATIC_GATE',runtime_executed=False,compiler_invoked=False,
                dynamic_stack_or_runtime_fit_proven=False,physical_placement_proven=False,
                numerical_correctness_proven=False,raw_named_backing_bytes=1740,
                reserve_bytes=1024,required_max_static_end=RESERVED_ENDPOINT,
                producer=ident(read(Path(__file__))))
    try:
        init,scanner,gate=helpers()
        # Only this fresh imported scanner instance receives the seed0 sizes.
        scanner.MATRIX=dict(scanner.MATRIX,mat_vals_buf=5520,mat_rows_buf=2760)
        manifest_raw=read(BASE/'partition_candidate_v1/initializer-manifest.json')
        need(ident(manifest_raw)['sha256']==MANIFEST_SHA,'pinned seed0 matrix initializer manifest')
        by_payload=init.verify_manifest(json.loads(manifest_raw))
        old=inspect(BASELINE,BASELINE_RECEIPT,False,init,scanner,gate,by_payload)
        result['baseline']=old
        need(old['max_static_end']==43616,'measured seed0 baseline endpoint reproduced')
        if args.baseline_self_check:
            result['status']='PASS_LINKED_SEED0_BASELINE_SELF_CHECK_ONLY'
        else:
            new=inspect(args.build,args.receipt_sha256,True,init,scanner,gate,by_payload)
            result['candidate']=new
            result['comparison']=compare(old,new)
            need(all(r['named']['named_backing_bytes']==1740 for r in new['images']),'complete named pilot backing coverage')
            need(not any(r['named']['unknown'] for r in new['images']),'unreviewed additional pilot-named backing')
            need(new['all_reserve_pass'],'prospective 1024-byte static reserve on every compute image')
            result['status']='PASS_STATIC_PILOT_LAYOUT'
    except Exception as exc:
        result['error']=repr(exc)
    result['limitations']=[
        'Exact named symbols exclude separate same-name allocations, not anonymous/encoded compiler copies.',
        'Complete byte-pattern duplicate scanning covers the two large initialized nonzero matrix arrays, not zero-filled pilot state.',
        'Additional emitted pointer/state and other compiler objects are reported; all static bytes count toward the endpoint.',
        'New other compiler object names and ABI deltas remain available for source-level review.',
        'Static reserve is prospective engineering slack, not a proven stack/spill bound or runtime safety certificate.',
        'Author ownership comes from exact matrix payloads; physical placement and loading remain separately unproven.']
    with (args.output/'result.json').open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    compact={k:result[k] for k in ('status','error','raw_named_backing_bytes','required_max_static_end') if k in result}
    for label in ('baseline','candidate'):
        if label in result:
            compact[label]={k:result[label][k] for k in ('compute_images','max_static_end','minimum_static_headroom','all_reserve_pass')}
    print(json.dumps(compact,indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':
    raise SystemExit(main())
