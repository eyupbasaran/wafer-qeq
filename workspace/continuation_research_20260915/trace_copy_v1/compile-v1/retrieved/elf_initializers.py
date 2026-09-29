"""Stdlib-only exact seed0-permuted matrix initializer proof; never changes ELF files.

Per-image ownership is attributed by the complete nine-array payload hash.
Physical-address coordinate decoding remains a reported inference, not a gate.
"""
import hashlib
import re
from pathlib import Path
import struct

MATRIX = {'mat_vals_buf':(1380,'f4'), 'mat_rows_buf':(1380,'u2'),
          'mat_col_idx_buf':(75,'u2'), 'mat_col_loc_buf':(75,'u2'),
          'mat_col_len_buf':(75,'u2'), 'y_rows_init_buf':(120,'u2'),
          'local_nnz':(1,'u2'), 'local_nnz_cols':(1,'u2'), 'local_nnz_rows':(1,'u2')}
INPUT_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def string(table, index):
    need(0 <= index < len(table) and b'\0' in table[index:], 'Bounded ELF string')
    return table[index:].split(b'\0', 1)[0].decode()


def canonical_matrix_symbol(name):
    """Accept only bare matrix names or the observed CSL base-address spelling."""
    if name in MATRIX:
        return name
    match = re.fullmatch(r"\$\$csl_base_address\$\$[0-9]+\$\$([a-z_][a-z0-9_]*)", name)
    if match is not None and match.group(1) in MATRIX:
        return match.group(1)
    return None


def initialized_objects(data):
    need(len(data) >= 64 and data[:6] == b'\x7fELF\x02\x01', 'ELF64 little endian')
    header = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    _, _, version, _, poff, soff, _, ehsize, psize, pcount, ssize, scount, names = header
    need(version == 1 and ehsize == 64 and psize == 56 and ssize == 64, 'ELF header shape')
    need(pcount > 0 and scount > 0 and poff >= 64 and soff >= 64
         and poff + psize*pcount <= len(data) and soff + ssize*scount <= len(data), 'ELF table bounds')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, soff+ssize*i) for i in range(scount)]
    for section in sections:
        if section[1] != 8:
            need(section[4]+section[5] <= len(data), 'Section file bounds')
    need(0 < names < len(sections) and sections[names][1] == 3, 'Section names table')
    row = sections[names]
    section_strings = data[row[4]:row[4]+row[5]]
    loads = [struct.unpack_from('<IIQQQQQQ', data, poff+psize*i) for i in range(pcount)]
    for segment in loads:
        need(segment[2]+segment[5] <= len(data), 'Program payload bounds')
    objects = {}
    payloads = {}
    for symtable in sections:
        if symtable[1] != 2:
            continue
        need(symtable[9] == 24 and symtable[5] % 24 == 0, 'ELF symbol entries')
        need(symtable[6] < len(sections) and sections[symtable[6]][1] == 3, 'Symbol name link')
        row = sections[symtable[6]]
        namestrings = data[row[4]:row[4]+row[5]]
        for offset in range(symtable[4], symtable[4]+symtable[5], 24):
            nameidx, info, _, section_index, address, size = struct.unpack_from('<IBBHQQ', data, offset)
            raw_name = string(namestrings, nameidx)
            name = canonical_matrix_symbol(raw_name)
            if name is None:
                continue
            need(name not in objects and info & 15 == 1 and 0 < section_index < len(sections), 'Unique matrix object: '+name)
            section = sections[section_index]
            need(section[1] == 1 and section[2] & 3 == 3, 'Initialized writable allocated PROGBITS: '+name)
            expected_extent, kind = MATRIX[name]
            expected_bytes = expected_extent*(4 if kind == 'f4' else 2)
            need(size == expected_bytes, 'Exact declared object size: '+name)
            need(section[3] <= address and address+size <= section[3]+section[5] <= 49152, 'Matrix object SRAM section bounds')
            file_offset = section[4]+address-section[3]
            need(file_offset+size <= len(data), 'Matrix initialized byte bounds')
            covers = [p for p in loads if p[0] == 1 and p[3] <= address
                      and address+size <= p[3]+p[5]
                      and p[2]+address-p[3] == file_offset]
            need(covers, 'Full matrix object covered by file-backed PT_LOAD: '+name)
            raw = data[file_offset:file_offset+size]
            objects[name] = dict(address=address, bytes=size, extent=expected_extent, dtype=kind,
                 elf_symbol_name=raw_name,
                 sha256=digest(raw), section=string(section_strings, section[0]), section_flags=section[2],
                 file_offset=file_offset, pt_load_destination_tokens=sorted({hex(p[4]) for p in covers}))
            payloads[name] = raw
    need(set(objects) == set(MATRIX), 'All nine matrix object symbols required')
    ranges = sorted((v['address'], v['address']+v['bytes'], n) for n,v in objects.items())
    need(all(a[1] <= b[0] for a,b in zip(ranges,ranges[1:])), 'Matrix objects do not overlap')
    aggregate = hashlib.sha256()
    for name in MATRIX:
        aggregate.update(payloads[name])
    tokens = sorted({p[4] for p in loads if p[0] == 1})
    return dict(objects=objects, payload_sha256=aggregate.hexdigest(),
                load_destination_tokens=[hex(t) for t in tokens],
                candidate_fabric_coordinates=sorted({((t >> 40) % 47, (t >> 40) // 47) for t in tokens}))


def verify_manifest(manifest):
    need(manifest['schema'] == 'full3000-public-csl-permuted-matrix-v1'
         and manifest['status'] == 'PASS_GENERATED_EXACT_PERMUTED_STATIC_MATRIX_SOURCES_ONLY', 'Exact generated initializer gate')
    need(manifest['input_archive'] == dict(bytes=5508605, sha256=INPUT_SHA), 'Exact frozen input archive')
    need((manifest['width'],manifest['height'],manifest['n'],manifest['nnz']) == (40,25,3000,1259670), 'Exact matrix geometry')
    need(manifest['matrix_symbol_order'] == list(MATRIX), 'Closed native array order')
    need(manifest['logical_elements_checked'] == 3108000 and manifest['matrix_bytes_checked'] == 8976000,
         'Complete input counts')
    need(manifest['seed'] == 0 and manifest['capacities'] == dict(max_local_nnz=1380, max_local_nnz_cols=75, max_local_nnz_rows=120),
         'Exact seed0 candidate capacities')
    tiles = manifest['tiles']
    need(len(tiles) == manifest['tile_count'] == manifest['unique_tile_payloads'] == 1000, 'All unique authored tiles')
    by_payload = {}
    for owner,tile in enumerate(tiles):
        y,x = divmod(owner,40)
        need((tile['owner'],tile['x'],tile['y']) == (owner,x,y), 'Authored row-major PE binding')
        need(tile['module'] == 'matrix/pe_%04d.csl' % owner, 'Authored per-PE data module')
        need(set(tile['arrays']) == set(MATRIX), 'Nine expected arrays')
        for name,(extent,kind) in MATRIX.items():
            spec = tile['arrays'][name]
            need(spec['extent'] == extent and spec['dtype'] == kind
                 and spec['bytes'] == extent*(4 if kind == 'f4' else 2), 'Expected native object ABI')
            need(spec['all_zero'] is False, 'This frozen input has no wholly zero native array')
            need(isinstance(spec['sha256'],str) and len(spec['sha256']) == 64, 'Expected exact array digest')
        payload = tile['payload_sha256']
        need(payload not in by_payload, 'Unique whole-PE data payload required')
        by_payload[payload] = tile
    return by_payload


def inspect_build(build, manifest):
    build = Path(build)
    by_payload = verify_manifest(manifest)
    paths = sorted((build/'bin').glob('*.elf'))
    need(len(paths) == 1000 and all(not p.is_symlink() for p in paths), 'One thousand preserved compute images')
    seen = set()
    records = []
    total_elements = total_bytes = 0
    for path in paths:
        raw = path.read_bytes()
        parsed = initialized_objects(raw)
        tile = by_payload.get(parsed['payload_sha256'])
        need(tile is not None and tile['owner'] not in seen, 'Image has one unique expected complete payload')
        seen.add(tile['owner'])
        for name,item in parsed['objects'].items():
            spec = tile['arrays'][name]
            need(item['bytes'] == spec['bytes'] and item['sha256'] == spec['sha256'], 'Every native array exact initialized bytes')
            total_elements += item['extent']; total_bytes += item['bytes']
        expected_coord = [tile['x']+4, tile['y']+1]
        candidate = [list(v) for v in parsed['candidate_fabric_coordinates']]
        records.append(dict(file=path.relative_to(build).as_posix(), bytes=len(raw), sha256=digest(raw),
             owner=tile['owner'], authored_x=tile['x'], authored_y=tile['y'],
             payload_sha256=parsed['payload_sha256'], objects=parsed['objects'],
             load_destination_tokens=parsed['load_destination_tokens'],
             candidate_fabric_coordinates=candidate,
             candidate_coordinates_equal_authored_target=(candidate == [expected_coord])))
    need(seen == set(range(1000)) and total_elements == 3108000 and total_bytes == 8976000,
         'Complete matrix initializer coverage')
    return dict(status='PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS', compute_images=1000,
                logical_elements_checked=total_elements, matrix_bytes_checked=total_bytes,
                images=records, runtime_placement_verified=False,
                authoritative_paddr_coordinate_encoding_verified=False,
                ownership_attribution='Unique exact nine-array payload digest to authored logical PE',
                candidate_paddr_decoding='linear=p_paddr>>40; x=linear%47; y=linear//47; descriptive only',
                all_candidate_coordinates_equal_authored_targets=all(r['candidate_coordinates_equal_authored_target'] for r in records),
                numerical_operator_qualified=False,
                limitations=['Complete initialized object bytes are authenticated; independent runtime checks establish actual loading and placement.',
                             'This proof does not rule out additional compiler-generated constant copies or establish total SRAM safety.'])

