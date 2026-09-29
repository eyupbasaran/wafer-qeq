"""Read-only comparison of two retained dense builds; one fresh local JSON."""
import collections
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parents[1]
CASES = {
    'old_checked_dense': (WINDOW / 'dense_natural_compile_v1/retrieval-v1/retrieved',
                          WINDOW / 'dense-natural-elf-audit-v1/result.json',
                          '4a88750646916e07756b5fc5cee586e79716b808fb0f21a849ff20730504abc1'),
    'new_prevalidated_dense': (HERE.parent / 'dense_compile_v1/retrieval-v1/retrieved',
                               HERE.parent / 'dense-elf-audit-v1/result.json',
                               'b9a8ccd573dca43f89d588d89d67fba4858eb7baf3fe98af7da8c85b3fccfa57')}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    need(path.is_file() and not path.is_symlink(), 'Regular evidence ' + str(path))
    return path.read_bytes()


def string(table, index):
    need(0 <= index < len(table) and b'\0' in table[index:], 'Bounded ELF string')
    return table[index:].split(b'\0', 1)[0].decode()


def elf(raw):
    need(len(raw) >= 64 and raw[:6] == b'\x7fELF\x02\x01', 'ELF64 little endian')
    h = struct.unpack_from('<HHIQQQIHHHHHH', raw, 16)
    _, _, version, _, poff, soff, _, ehsize, psize, pcount, ssize, scount, names = h
    need(version == 1 and ehsize == 64 and psize == 56 and ssize == 64, 'ELF formats')
    need(poff + psize * pcount <= len(raw) and soff + ssize * scount <= len(raw), 'Bounded tables')
    sections = [struct.unpack_from('<IIQQQQIIQQ', raw, soff + ssize * i) for i in range(scount)]
    loads = [struct.unpack_from('<IIQQQQQQ', raw, poff + psize * i) for i in range(pcount)]
    need(0 < names < scount and sections[names][1] == 3, 'ELF section strings')
    ns = sections[names]
    strings = raw[ns[4]:ns[4] + ns[5]]
    sec = {}
    for item in sections:
        name = string(strings, item[0])
        need(name not in sec, 'Unique section name')
        if item[1] != 8:
            need(item[4] + item[5] <= len(raw), 'Bounded section contents')
        sec[name] = dict(address=item[3], bytes=item[5], type=item[1], flags=item[2],
                         sha256=None if item[1] == 8 else ident(raw[item[4]:item[4]+item[5]])['sha256'])
    functions = {}
    for table in sections:
        if table[1] != 2:
            continue
        need(table[9] == 24 and table[5] % 24 == 0 and table[6] < scount, 'Bounded symbol table')
        st = sections[table[6]]
        need(st[1] == 3, 'Linked symbol string table')
        names_raw = raw[st[4]:st[4]+st[5]]
        for offset in range(table[4], table[4]+table[5], 24):
            ni, info, _, si, address, size = struct.unpack_from('<IBBHQQ', raw, offset)
            if info & 15 != 2 or size == 0 or not 0 < si < scount:
                continue
            name = string(names_raw, ni)
            s = sections[si]
            need(s[1] != 8 and s[3] <= address and address+size <= s[3]+s[5], 'Bounded function range')
            pos = s[4] + address - s[3]
            need(name not in functions, 'Unique defined function name')
            functions[name] = dict(address=address, bytes=size, sha256=ident(raw[pos:pos+size])['sha256'])
    low_loads = [p for p in loads if p[0] == 1 and p[3] < 49152]
    need(low_loads and all(p[5] <= p[6] and p[2]+p[5] <= len(raw) for p in loads), 'PT_LOAD bounds')
    return sec, functions, max(p[3]+p[6] for p in low_loads)


def stats(values):
    values = list(values)
    counts = collections.Counter(values)
    return dict(minimum=min(values), maximum=max(values), counts={str(k): v for k, v in sorted(counts.items())})


def inspect(name, paths):
    root, proof_path, expected_manifest = paths
    receipt_raw = read(root / 'retrieval-manifest.json')
    receipt = json.loads(receipt_raw)
    evidence = {str(root / 'retrieval-manifest.json'): ident(receipt_raw)}
    def doc(relative):
        raw = read(root / relative)
        need(ident(raw) == receipt['files'][relative], 'Receipt-pinned ' + relative)
        evidence[str(root / relative)] = ident(raw)
        return json.loads(raw)
    memory = doc('memory.json')
    loads = doc('load-headroom.json')
    candidate = doc('candidate-manifest.json')
    need(evidence[str(root / 'candidate-manifest.json')]['sha256'] == expected_manifest, 'Pinned exact candidate')
    proof_raw = read(proof_path)
    evidence[str(proof_path)] = ident(proof_raw)
    proof = json.loads(proof_raw)
    need(proof['status'] == 'PASS_ALL1000_EXACT_OPERATOR_ELF_INITIALIZERS' and proof['arm'] == 'dense'
         and proof['compute_images'] == 1000 and proof['initialized_objects_checked'] == 4000, 'All-owner initializer proof')
    need(proof['candidate_manifest']['sha256'] == expected_manifest, 'Initializer proof candidate identity')
    need(len(proof['images']) == 1000 and {p['owner'] for p in proof['images']} == set(range(1000)), 'Exact owner bijection')
    m = {v['file']: v for v in memory['images']}
    l = {v['file']: v for v in loads['images']}
    need(len(m) == len(memory['images']) and len(l) == len(loads['images']), 'Unique image paths')
    owners = {}
    for image in proof['images']:
        filename = image['file']
        raw = read(root / 'build' / filename)
        pin = ident(raw)
        need(pin == {k: image[k] for k in ('bytes', 'sha256')}
             == {k: m[filename][k] for k in ('bytes', 'sha256')}
             == receipt['files']['build/' + filename], 'Actual ELF filename+SHA+size joins all evidence')
        sections, functions, low_load = elf(raw)
        low_sections = {k: v for k, v in sections.items() if v['flags'] & 2 and v['bytes'] and v['address'] < 49152}
        actual_end = max(v['address'] + v['bytes'] for v in low_sections.values())
        need(actual_end == m[filename]['low_memory_end'] and low_load == l[filename]['max_low_load_end'], 'Reparsed actual low section/load high-water marks')
        for record in m[filename]['allocated_low_sections']:
            need(all(sections[record['name']][key] == record[key] for key in ('address', 'bytes', 'type')), 'Exact allocated section record')
        owners[image['owner']] = dict(file=filename, **pin, low_memory_end=actual_end,
                                      max_low_load_end=low_load, sections=low_sections,
                                      functions=functions, objects=image['objects'])
    excluded = sorted(set(m) - {v['file'] for v in owners.values()})
    return dict(name=name, compute_owners=1000, excluded_unattributed_SDK_images=excluded,
                reported_all_images_minimum=memory['min_low_memory_end'],
                compute_low_memory_end=stats(v['low_memory_end'] for v in owners.values()),
                compute_low_load_end=stats(v['max_low_load_end'] for v in owners.values()),
                compute_text_bytes=stats(v['sections']['.text']['bytes'] for v in owners.values()),
                compute_text_address=stats(v['sections']['.text']['address'] for v in owners.values()),
                compute_data_bytes=stats(v['sections']['.data']['bytes'] for v in owners.values()),
                compute_bss_bytes=stats(v['sections']['.bss']['bytes'] for v in owners.values()),
                minimum_headroom_below_48KiB=49152-max(v['max_low_load_end'] for v in owners.values()),
                minimum_headroom_below_reserved_48128_boundary=48128-max(v['max_low_load_end'] for v in owners.values()),
                evidence=evidence, owners=owners, candidate=candidate)


def main():
    output = HERE / 'MEM_AND_CODE_REVIEW.json'
    need(not output.exists(), 'Fresh comparison output')
    old = inspect('old_checked_dense', CASES['old_checked_dense'])
    new = inspect('new_prevalidated_dense', CASES['new_prevalidated_dense'])
    fields = ('bytes', 'shape', 'dtype', 'sha256')
    comparison = dict(owner_filename_changed=0, whole_ELF_identical=0, text_bytes_identical=0,
                      text_address_changed=0, any_static_object_address_changed=0,
                      initializer_payloads_all_equal=True, function_summaries={})
    low_deltas = []; text_deltas = []; obj_deltas = []
    fn = collections.defaultdict(list)
    for owner in range(1000):
        a, b = old['owners'][owner], new['owners'][owner]
        comparison['owner_filename_changed'] += a['file'] != b['file']
        comparison['whole_ELF_identical'] += a['sha256'] == b['sha256']
        comparison['text_bytes_identical'] += a['sections']['.text']['sha256'] == b['sections']['.text']['sha256']
        comparison['text_address_changed'] += a['sections']['.text']['address'] != b['sections']['.text']['address']
        comparison['any_static_object_address_changed'] += any(a['objects'][k]['address'] != b['objects'][k]['address'] for k in a['objects'])
        for key in a['objects']:
            need(all(a['objects'][key][f] == b['objects'][key][f] for f in fields), 'Same exact initialized object for logical owner')
        low_deltas.append(b['low_memory_end']-a['low_memory_end'])
        text_deltas.append(b['sections']['.text']['bytes']-a['sections']['.text']['bytes'])
        obj_deltas.append(b['objects']['csr_values']['address']-a['objects']['csr_values']['address'])
        for name in set(a['functions']) | set(b['functions']):
            av, bv = a['functions'].get(name), b['functions'].get(name)
            fn[name].append((av, bv))
    for name, rows in sorted(fn.items()):
        both = [(a, b) for a, b in rows if a is not None and b is not None]
        comparison['function_summaries'][name] = dict(owners_with_name_in_either=len(rows), owners_with_name_in_both=len(both),
            old_owners=sum(a is not None for a,b in rows), new_owners=sum(b is not None for a,b in rows),
            identical_function_bytes=sum(a['sha256']==b['sha256'] for a,b in both),
            moved_function_address=sum(a['address']!=b['address'] for a,b in both),
            old_size=stats(a['bytes'] for a,b in rows if a is not None),
            new_size=stats(b['bytes'] for a,b in rows if b is not None)) if both else dict(
                owners_with_name_in_either=len(rows), owners_with_name_in_both=0,
                old_owners=sum(a is not None for a,b in rows), new_owners=sum(b is not None for a,b in rows))
    comparison.update(low_memory_end_delta=stats(low_deltas), text_bytes_delta=stats(text_deltas), csr_values_address_delta=stats(obj_deltas))
    for data in (old, new):
        # Retain exact per-owner joins and section/function hashes, not the large
        # source manifest itself; its exact identity is already in evidence.
        data.pop('candidate')
    result = dict(status='PASS_LOCAL_DENSE_MEMORY_AND_CODE_IDENTITY_REVIEW',
                  scope='1000 owner-tagged compute ELFs in each retained build; helper tiles excluded',
                  native_runtime_executed=False, identical_H_machine_instructions_proven=False,
                  equal_performance_proven=False, complete_solver_memory_proven=False,
                  old=old, new=new, comparison=comparison, review_source=ident(read(Path(__file__))))
    with output.open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    brief = {k: v for k,v in comparison.items() if k != 'function_summaries'}
    print(json.dumps(dict(status=result['status'], output=ident(read(output)),
                         old={k:v for k,v in old.items() if k not in ('owners','evidence')},
                         new={k:v for k,v in new.items() if k not in ('owners','evidence')},
                         comparison=brief, function_summaries=comparison['function_summaries']), indent=2))


if __name__ == '__main__':
    main()
