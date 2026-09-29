"""Read-only ELF64 little-endian ET_REL memory comparison, never a linked-fit gate.

Explicit complete.o paths are attributed only by all nine frozen matrix arrays.
No filename, temporary-directory number or ELF machine coordinate implies owner.
The CLI writes one exclusive fresh result directory; it runs no external tool.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
MANIFEST = WORKSPACE / 'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/initializer-manifest.json'
MANIFEST_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
SELECTED = (0, 41, 519, 999)
CAPACITY = 49152
MATRIX = {'mat_vals_buf': 5520, 'mat_rows_buf': 2760,
          'mat_col_idx_buf': 150, 'mat_col_loc_buf': 150,
          'mat_col_len_buf': 150, 'y_rows_init_buf': 240,
          'local_nnz': 2, 'local_nnz_cols': 2, 'local_nnz_rows': 2}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def read_regular(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular nonsymlink evidence file: ' + str(path))
    return path.read_bytes()


def canonical(name):
    match = re.fullmatch(r'\$\$csl_base_address\$\$[0-9]+\$\$(.+)', name)
    return match.group(1) if match else name


def _string(table, index):
    need(0 <= index < len(table), 'ELF string index bounds')
    end = table.find(b'\0', index)
    need(end >= 0, 'ELF string terminator')
    return table[index:end].decode('utf8', errors='strict')


def parse_rel(data):
    """Parse byte offsets directly; no relocation application or layout simulation."""
    need(len(data) >= 64 and data[:7] == b'\x7fELF\x02\x01\x01', 'ELF64 little-endian version 1 required')
    h = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    etype, machine, version, entry, poff, soff, flags, ehsize, psize, pcount, ssize, scount, names = h
    need(etype == 1, 'ET_REL required; linked ET_EXEC/ET_DYN images are rejected')
    need(version == 1 and ehsize == 64 and ssize == 64, 'ELF header shape')
    need(entry == 0 and pcount == 0 and poff == 0, 'Relocatable object has no entry point or program segments')
    need(0 < scount < 0xff00 and 0 < names < scount, 'Ordinary section indexing required; extended indexes unsupported')
    need(soff >= 64 and soff + scount * 64 <= len(data), 'Section table bounds')
    raw_sections = [struct.unpack_from('<IIQQQQIIQQ', data, soff + i * 64) for i in range(scount)]
    sections = []
    for i, row in enumerate(raw_sections):
        name, kind, sf, address, offset, size, link, info, align, entsize = row
        need(align == 0 or align & (align - 1) == 0, 'Power-of-two section alignment')
        need(kind == 8 or (offset <= len(data) and size <= len(data) - offset), 'Section file bounds')
        need(not (sf & 2 and sf & 0x800), 'Compressed allocated sections unsupported')
        sections.append(dict(index=i, name_index=name, type=kind, flags=sf,
                             address=address, file_offset=offset, bytes=size,
                             link=link, info=info, alignment=align, entry_bytes=entsize))
    need(sections[0]['type'] == 0 and sections[0]['bytes'] == 0, 'Null section')
    need(sections[names]['type'] == 3, 'Section-name string table')
    ns = sections[names]
    strings = data[ns['file_offset']:ns['file_offset'] + ns['bytes']]
    for section in sections:
        section['name'] = _string(strings, section.pop('name_index'))
        section['allocated'] = bool(section['flags'] & 2)
        section['writable'] = bool(section['flags'] & 1)
        section['executable'] = bool(section['flags'] & 4)
        section['category'] = ('code' if section['executable'] else
                               'bss' if section['type'] == 8 else 'initialized_data')
    symbols = []
    symtables = {}
    for section in sections:
        if section['type'] not in (2, 11):
            continue
        need(section['entry_bytes'] == 24 and section['bytes'] % 24 == 0, 'Symbol table entry shape')
        need(0 < section['link'] < scount and sections[section['link']]['type'] == 3, 'Symbol name table link')
        ns = sections[section['link']]
        strings = data[ns['file_offset']:ns['file_offset'] + ns['bytes']]
        count = section['bytes'] // 24
        need(section['info'] <= count, 'Symbol local/global boundary')
        symtables[section['index']] = count
        for idx in range(count):
            row = struct.unpack_from('<IBBHQQ', data, section['file_offset'] + idx * 24)
            nameidx, info, other, shidx, value, size = row
            need(shidx != 0xffff, 'Extended symbol section index unsupported')
            name = _string(strings, nameidx)
            item = dict(name=name, canonical_name=canonical(name), type=info & 15,
                        binding=info >> 4, visibility=other & 3, section_index=shidx,
                        section_offset=value, bytes=size, symbol_table=section['index'], symbol_index=idx)
            if 0 < shidx < scount:
                target = sections[shidx]
                # ET_REL st_value is section-relative, never an absolute SRAM address.
                if item['type'] in (1, 2):
                    need(value <= target['bytes'] and size <= target['bytes'] - value,
                         'Object/function symbol exceeds its section: ' + name)
                item.update(section=target['name'], allocated=target['allocated'],
                            section_type=target['type'], section_flags=target['flags'])
            else:
                need(shidx in (0, 0xfff1, 0xfff2), 'Unsupported special symbol section index')
                item.update(section={0: 'UNDEFINED', 0xfff1: 'ABSOLUTE', 0xfff2: 'COMMON'}[shidx], allocated=False)
            symbols.append(item)
    need(symtables, 'At least one symbol table required for payload attribution')
    relocations = []
    for section in sections:
        if section['type'] not in (4, 9):
            continue
        entry_bytes = 24 if section['type'] == 4 else 16
        need(section['entry_bytes'] == entry_bytes and section['bytes'] % entry_bytes == 0,
             'Relocation table entry shape')
        need(section['link'] in symtables and 0 < section['info'] < scount, 'Relocation symbol/target links')
        target = sections[section['info']]
        for offset in range(section['file_offset'], section['file_offset'] + section['bytes'], entry_bytes):
            site, info = struct.unpack_from('<QQ', data, offset)
            need(site < target['bytes'] and info >> 32 < symtables[section['link']], 'Relocation bounds')
            relocations.append(dict(section_index=target['index'], section_offset=site,
                                    relocation_type=info & 0xffffffff, symbol_index=info >> 32))
    return dict(elf_type='ET_REL', machine=machine, elf_flags=flags,
                sections=sections, symbols=symbols, relocations=relocations)


def matrix_payload(data, parsed):
    """Authenticate the observed raw object snapshot, not post-link coefficients."""
    objects, payloads = {}, {}
    for name, required_bytes in MATRIX.items():
        matches = [s for s in parsed['symbols'] if s['canonical_name'] == name]
        need(matches, 'Missing exact matrix symbol; unknown spellings are not guessed: ' + name)
        need(all(s['type'] == 1 for s in matches), 'Matrix symbol must be STT_OBJECT: ' + name)
        unique = {(s['section_index'], s['section_offset'], s['bytes']): s for s in matches}
        need(len(unique) == 1, 'Distinct duplicate matrix objects: ' + name)
        obj = next(iter(unique.values()))
        need(obj['allocated'] and obj['section_type'] == 1 and obj['section_flags'] & 3 == 3,
             'Matrix initialized allocated writable PROGBITS required: ' + name)
        need(obj['bytes'] == required_bytes, 'Exact matrix byte extent: ' + name)
        section = parsed['sections'][obj['section_index']]
        start = obj['section_offset']
        # A site inside an array prevents even a qualified raw-owner attribution.
        # Other same-section sites do not discard useful raw diagnostics, but their
        # unknown target-specific widths leave final matrix relocation safety open.
        need(not any(r['section_index'] == obj['section_index'] and
                     start <= r['section_offset'] < start + required_bytes
                     for r in parsed['relocations']),
             'Relocation site falls inside raw matrix array: ' + name)
        file_offset = section['file_offset'] + start
        raw = data[file_offset:file_offset + required_bytes]
        need(len(raw) == required_bytes, 'Complete matrix payload bytes')
        objects[name] = dict(bytes=required_bytes, sha256=identity(raw)['sha256'],
                             section_index=obj['section_index'], section=section['name'],
                             section_offset=start, file_offset=file_offset,
                             symbol_aliases=sorted({s['name'] for s in matches}))
        payloads[name] = raw
    ranges = sorted((o['section_index'], o['section_offset'], o['section_offset'] + o['bytes'], n)
                    for n, o in objects.items())
    need(all(a[0] != b[0] or a[2] <= b[1] for a, b in zip(ranges, ranges[1:])), 'Matrix objects must not overlap')
    matrix_sections = {o['section_index'] for o in objects.values()}
    nearby = [r for r in parsed['relocations'] if r['section_index'] in matrix_sections]
    return dict(objects=objects, payload_sha256=identity(b''.join(payloads[n] for n in MATRIX))['sha256'],
                attribution_basis='Exact observed nine-array raw ET_REL payload only',
                matrix_section_relocations=nearby, matrix_relocation_safety_verified=not nearby,
                relocation_write_widths_known=False, postlink_coefficient_identity_verified=False)


def manifest_index(raw, expected_sha=MANIFEST_SHA):
    need(identity(raw)['sha256'] == expected_sha, 'Exact frozen seed0 initializer manifest hash')
    manifest = json.loads(raw)
    need(manifest['schema'] == 'full3000-public-csl-permuted-matrix-v1' and manifest['seed'] == 0,
         'Seed0 initializer schema')
    need((manifest['width'], manifest['height'], manifest['n'], manifest['nnz']) == (40, 25, 3000, 1259670),
         'Frozen full-grid matrix geometry')
    need(manifest['matrix_symbol_order'] == list(MATRIX) and len(manifest['tiles']) == 1000,
         'Closed nine-array manifest and owner inventory')
    by_payload = {}
    for owner, tile in enumerate(manifest['tiles']):
        need((tile['owner'], tile['x'], tile['y']) == (owner, owner % 40, owner // 40), 'Row-major manifest owner')
        need(set(tile['arrays']) == set(MATRIX), 'Exactly nine arrays per owner')
        for name, size in MATRIX.items():
            need(tile['arrays'][name]['bytes'] == size, 'Frozen array extent')
            need(re.fullmatch('[0-9a-f]{64}', tile['arrays'][name]['sha256']) is not None, 'Array digest shape')
        digest = tile['payload_sha256']
        need(re.fullmatch('[0-9a-f]{64}', digest) is not None and digest not in by_payload, 'Unique complete payload digest')
        by_payload[digest] = tile
    return by_payload


def inspect_object(data, name, by_payload):
    parsed = parse_rel(data)
    matrix = matrix_payload(data, parsed)
    tile = by_payload.get(matrix['payload_sha256'])
    need(tile is not None and tile['owner'] in SELECTED, 'Payload must identify one selected authored owner')
    for key, obj in matrix['objects'].items():
        spec = tile['arrays'][key]
        need(obj['bytes'] == spec['bytes'] and obj['sha256'] == spec['sha256'], 'Exact nine-array match: ' + key)
    allocated = [s for s in parsed['sections'] if s['allocated']]
    categories = {k: sum(s['bytes'] for s in allocated if s['category'] == k)
                  for k in ('code', 'initialized_data', 'bss')}
    symbols = sorted([s for s in parsed['symbols'] if s['allocated'] and s['type'] in (1, 2)],
                     key=lambda s: (-s['bytes'], s['name'], s['section_index'], s['section_offset']))
    raw_sum = sum(s['bytes'] for s in allocated)
    return dict(file=name, **identity(data), owner=tile['owner'], authored_x=tile['x'], authored_y=tile['y'],
                elf_type=parsed['elf_type'], machine=parsed['machine'], elf_flags=parsed['elf_flags'],
                matrix=matrix, allocated_sections=allocated, category_bytes=categories,
                raw_allocated_section_bytes=raw_sum, architectural_capacity_bytes=CAPACITY,
                raw_sum_minus_capacity_bytes=raw_sum - CAPACITY, raw_sum_exceeds_capacity=raw_sum > CAPACITY,
                maximum_section_alignment=max((s['alignment'] for s in allocated), default=0),
                object_symbols=[s for s in symbols if s['type'] == 1],
                function_symbols=[s for s in symbols if s['type'] == 2],
                common_symbols=[s for s in parsed['symbols'] if s['section_index'] == 0xfff2],
                relocation_count=len(parsed['relocations']),
                linked_endpoint=None, linked_overflow_bytes=None, linked_fit_proven=False)


def inspect_set(paths, by_payload):
    need(len(paths) == len(SELECTED), 'Exactly four explicitly selected complete object files required')
    records = [inspect_object(read_regular(p), str(Path(p).resolve()), by_payload) for p in paths]
    need({r['owner'] for r in records} == set(SELECTED), 'Exactly one payload-authenticated object for each selected owner')
    return sorted(records, key=lambda r: r['owner'])


def _section_totals(record):
    totals = {}
    for s in record['allocated_sections']:
        totals[s['name']] = totals.get(s['name'], 0) + s['bytes']
    return totals


def compare(baseline, pilot):
    need(len(baseline) == len(pilot) == len(SELECTED), 'Complete paired representative inventory')
    old, new = ({r['owner']: r for r in rows} for rows in (baseline, pilot))
    need(set(old) == set(new) == set(SELECTED), 'Paired owners are exact selected set')
    pairs = []
    for owner in SELECTED:
        a, b = old[owner], new[owner]
        need((a['machine'], a['elf_flags']) == (b['machine'], b['elf_flags']), 'Matched object target identity')
        need(a['matrix']['payload_sha256'] == b['matrix']['payload_sha256'], 'Paired exact matrix payload')
        for name in MATRIX:
            need((a['matrix']['objects'][name]['sha256'], a['matrix']['objects'][name]['bytes']) ==
                 (b['matrix']['objects'][name]['sha256'], b['matrix']['objects'][name]['bytes']), 'Paired nine-array identity')
        sa, sb = _section_totals(a), _section_totals(b)
        pairs.append(dict(owner=owner,
                          raw_allocated_bytes_delta=b['raw_allocated_section_bytes'] - a['raw_allocated_section_bytes'],
                          section_bytes={name: dict(baseline=sa.get(name, 0), pilot=sb.get(name, 0),
                                                   delta=sb.get(name, 0) - sa.get(name, 0))
                                         for name in sorted(set(sa) | set(sb))},
                          category_bytes_delta={k: b['category_bytes'][k] - a['category_bytes'][k] for k in a['category_bytes']},
                          exact_raw_matrix_payload_matched=True,
                          matrix_relocation_safety_verified=(a['matrix']['matrix_relocation_safety_verified'] and
                                                             b['matrix']['matrix_relocation_safety_verified']),
                          postlink_coefficient_identity_verified=False))
    return pairs


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', nargs='+', type=Path, required=True)
    p.add_argument('--pilot', nargs='+', type=Path, required=True)
    p.add_argument('--manifest', type=Path, default=MANIFEST)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(argv)
    need(args.output.resolve().parent == HERE, 'Output must be a fresh direct child of memory_probe_v1')
    args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_RELOCATABLE_OBJECT_MEMORY_INSPECTION', compiler_invoked=False,
                  runtime_executed=False, source_modified=False, producer=identity(read_regular(__file__)),
                  manifest_sha256=MANIFEST_SHA, selected_owners=list(SELECTED),
                  transport_custody_verified=False, linked_fit_proven=False,
                  representative_sample_proves_all_pe_fit=False, scientific_correctness_proven=False)
    try:
        by_payload = manifest_index(read_regular(args.manifest))
        result['baseline'] = inspect_set(args.baseline, by_payload)
        result['pilot'] = inspect_set(args.pilot, by_payload)
        result['pairs'] = compare(result['baseline'], result['pilot'])
        result['status'] = 'PASS_RELOCATABLE_OBJECT_MEMORY_COMPARISON_ONLY'
    except Exception as exc:
        result['error'] = repr(exc)
    result['limitations'] = [
        'ET_REL section bytes are raw allocated input amounts, not linked SRAM endpoints or overflow sizes.',
        'Alignment, linker scripts, relaxation, discarded/merged sections, additional objects and task tables can change final storage.',
        'COMMON symbols are reported separately and excluded from allocated-section totals; their eventual allocation is unknown.',
        'Symbol sizes can overlap through aliases and do not partition section bytes; zero-size symbols reveal no body extent.',
        'Payload hashes attribute authored owner from exact raw ET_REL matrix bytes, not post-link coefficients, source provenance or transport custody.',
        'Matrix-section relocations outside array start/end intervals are reported with safety unverified because target write widths are unknown.',
        'Four representative owners cannot establish all-PE fit, stack safety, runtime correctness or scientific performance.'
    ]
    with (args.output / 'result.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps({k: result[k] for k in ('status', 'error', 'pairs') if k in result}, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
