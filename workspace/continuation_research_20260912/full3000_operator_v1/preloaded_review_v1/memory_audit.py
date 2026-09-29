"""Local linked-memory review; no SDK, executable loading, compiler or network.

The separate initializer proof must bind every coefficient to the frozen input.
This review measures static sections and catches complete large duplicate array
patterns. It does not exclude fragmented/encoded compiler copies or dynamic use.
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
BASE = HERE.parent/'compile-v3/retrieved'
GATE_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
MEMORY_SHA = '8295cbf22ac5b865565ee896fa210640230f643233ff03827062936c847b8b9d'
MATRIX = {'mat_vals_buf':8660, 'mat_rows_buf':4330, 'mat_col_idx_buf':150,
          'mat_col_loc_buf':150, 'mat_col_len_buf':150, 'y_rows_init_buf':240,
          'local_nnz':2, 'local_nnz_cols':2, 'local_nnz_rows':2}


def need(ok, message):
    if not ok: raise ValueError(message)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def gate():
    need(sha(BASE/'elf_gate.py') == GATE_SHA, 'Pinned original ELF gate')
    need(sha(BASE/'memory.json') == MEMORY_SHA, 'Pinned original memory inventory')
    spec = importlib.util.spec_from_file_location('preloaded_memory_original_gate', BASE/'elf_gate.py')
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    return module


def parse_symbols(data):
    need(data[:6] == b'\x7fELF\x02\x01' and len(data) >= 64, 'ELF64 little endian')
    h = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    need(h[10] == 64 and h[11] > 0 and 0 < h[12] < h[11], 'Section header dimensions')
    need(h[5]+64*h[11] <= len(data), 'Section table bounds')
    raw = [struct.unpack_from('<IIQQQQIIQQ', data, h[5]+64*i) for i in range(h[11])]
    def payload(row):
        need(row[4]+row[5] <= len(data), 'File payload bounds')
        return data[row[4]:row[4]+row[5]]
    strings = payload(raw[h[12]])
    def string(table, start):
        need(0 <= start < len(table), 'String bounds')
        end = table.find(b'\0', start); need(end >= start, 'String termination')
        return table[start:end].decode('utf8')
    sections = []
    for index, row in enumerate(raw):
        name, typ, flags, addr, off, size, link, info, align, entsize = row
        if typ != 8: payload(row)
        sections.append(dict(index=index, name=string(strings,name), type=typ, flags=flags,
                             address=addr, offset=off, bytes=size))
    symbols = []
    for row in raw:
        if row[1] != 2: continue
        need(row[9] == 24 and row[5] % 24 == 0 and 0 < row[6] < len(raw), 'Symbol table shape')
        table = payload(raw[row[6]])
        payload(row)
        for offset in range(row[4], row[4]+row[5], 24):
            ni, info, other, index, addr, size = struct.unpack_from('<IBBHQQ',data,offset)
            if size and 0 < index < len(sections):
                sec = sections[index]
                need(sec['address'] <= addr and addr+size <= sec['address']+sec['bytes'], 'Symbol section bounds')
                symbols.append(dict(name=string(table,ni), type=info&15, address=addr, bytes=size,
                                    section_index=index, section=sec['name'], section_flags=sec['flags'], section_type=sec['type']))
    return sections, symbols


def image_detail(data, name):
    sections, symbols = parse_symbols(data)
    objects = {}
    for name_part, size in MATRIX.items():
        matches = [s for s in symbols if s['type']==1 and re.search(r'(?:^|[.$])'+name_part+r'$',s['name'])]
        unique = {(s['address'],s['bytes'],s['section_index']):s for s in matches}
        need(len(unique)==1, 'One matrix backing object: '+name_part)
        item = next(iter(unique.values()))
        need(item['bytes']==size, 'Exact matrix object extent: '+name_part)
        objects[name_part] = item
    duplicate_candidates = []
    # Scan complete patterns of the two large arrays only. Short row/column
    # maps share ordinary integer patterns and would generate false positives.
    for name_part in ('mat_vals_buf','mat_rows_buf'):
        obj = objects[name_part]; sec = sections[obj['section_index']]
        if sec['type'] == 8: continue
        begin = sec['offset']+obj['address']-sec['address']
        pattern = data[begin:begin+obj['bytes']]
        for other in sections:
            if not (other['flags']&2 and other['type']==1 and other['address']<49152): continue
            block = data[other['offset']:other['offset']+other['bytes']]
            at = block.find(pattern)
            while at >= 0:
                address = other['address']+at
                if (other['index'],address) != (obj['section_index'],obj['address']):
                    duplicate_candidates.append(dict(array=name_part, section=other['name'], address=address,
                                                      bytes=obj['bytes'], writable=bool(other['flags']&1),
                                                      executable=bool(other['flags']&4)))
                at = block.find(pattern,at+1)
    low = [s for s in sections if s['flags']&2 and s['bytes'] and s['address']<49152]
    return dict(file=name, sha256=hashlib.sha256(data).hexdigest(),
                low_memory_end=max(s['address']+s['bytes'] for s in low),
                allocated_low_bytes=sum(s['bytes'] for s in low),
                code_bytes=sum(s['bytes'] for s in low if s['flags']&4),
                readonly_noncode_bytes=sum(s['bytes'] for s in low if not(s['flags']&5)),
                writable_initialized_bytes=sum(s['bytes'] for s in low if s['flags']&1 and s['type']==1),
                uninitialized_bytes=sum(s['bytes'] for s in low if s['type']==8),
                matrix_objects=objects, matrix_declared_bytes=sum(MATRIX.values()),
                all_matrix_objects_writable_initialized=all(s['section_type']==1 and s['section_flags']&3==3 for s in objects.values()),
                full_large_array_duplicate_candidates=duplicate_candidates,
                largest_functions=sorted([s for s in symbols if s['type']==2 and s['section']=='.text'],
                                         key=lambda s:s['bytes'],reverse=True)[:12],
                sections=low)


def audit(build, require_preloaded=True):
    g = gate(); old = json.loads((BASE/'memory.json').read_text())
    paths = sorted(Path(build).joinpath('bin').glob('*.elf'))
    need(paths and all(not p.is_symlink() for p in paths), 'Compute ELF inventory')
    details = [image_detail(p.read_bytes(),p.relative_to(build).as_posix()) for p in paths]
    result = dict(status='FAIL_PRELOADED_STATIC_MEMORY_REVIEW', compute_images=len(details), images=details,
                  baseline_max_static_end=48320, candidate_max_static_end=max(d['low_memory_end'] for d in details),
                  initializer_payloads_bound_to_input=False, dynamic_stack_or_placement_proven=False,
                  fragmented_or_encoded_duplicate_copies_excluded=False)
    baseline = [e for e in old['images'] if Path(e['file']).parent.as_posix()=='bin']
    base_sections = lambda predicate:[sum(s['bytes'] for s in e['allocated_low_sections'] if predicate(s)) for e in baseline]
    result['comparison'] = dict(
        baseline_compute_images=len(baseline),
        baseline_max_text=max(base_sections(lambda s:s['name']=='.text')),
        candidate_max_text=max(sum(s['bytes'] for s in e['sections'] if s['name']=='.text') for e in details),
        baseline_max_bss=max(base_sections(lambda s:s['type']==8)),
        candidate_max_bss=max(e['uninitialized_bytes'] for e in details),
        baseline_max_initialized_data=max(base_sections(lambda s:s['name'] in ('.data','.data.lo'))),
        candidate_max_writable_initialized=max(e['writable_initialized_bytes'] for e in details),
        candidate_max_readonly_noncode=max(e['readonly_noncode_bytes'] for e in details),
        max_static_end_delta=result['candidate_max_static_end']-48320,
        minimum_static_headroom=49152-result['candidate_max_static_end'],
        interpretation='Independent worst-image summaries; filenames are not an authoritative physical-PE mapping.')
    try:
        result['original_gate_replay'] = g.inspect_build(build,old['expected_params'])
        need(len(details)==1000, 'Full 1000 distinct initialized compute images')
        if require_preloaded:
            need(all(e['all_matrix_objects_writable_initialized'] for e in details), 'All nine arrays initialized and writable in every image')
        need(not any(e['full_large_array_duplicate_candidates'] for e in details), 'Full large-array duplicate byte pattern requires review')
        result['status'] = 'PASS_PRELOADED_STATIC_MEMORY_REVIEW' if require_preloaded else 'PASS_BASELINE_MEMORY_AUDIT_SELF_CHECK'
    except Exception as exc: result['error'] = repr(exc)
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--baseline-self-check',action='store_true')
    a=p.parse_args();need(a.output.resolve().parent==HERE,'Exclusive output within review directory')
    a.output.mkdir(exist_ok=False)
    try: result=audit(a.build,not a.baseline_self_check)
    except Exception as exc: result=dict(status='FAIL_MEMORY_REVIEW_BEFORE_COMPLETE_INVENTORY',error=repr(exc))
    result['producer_sha256']=sha(Path(__file__))
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','comparison','error')},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
