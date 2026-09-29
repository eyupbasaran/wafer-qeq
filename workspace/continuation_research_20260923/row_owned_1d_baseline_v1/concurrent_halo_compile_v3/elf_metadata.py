"""Read-only 12-owner metadata initializer gate; handles authenticated BSS zeros.

ELF/PT_LOAD checks follow the retained complete-row initializer inspector. No
coordinate decoding is promoted to proof of physical placement.
"""
import hashlib
import re
import struct
from pathlib import Path

OBJECTS = {'local_masks': (3, '<u4'), 'farther_masks': (4, '<u4'),
           'rank_prefix': (4, '<u2'), 'incoming_counts': (2, '<u2'),
           'outgoing_counts': (4, '<u2'), 'owner_tag': (1, '<u4')}
STATUS = 'PASS_ALL12_COMPILED_HALO_METADATA_INITIALIZERS'

def need(ok, label):
    if not bool(ok): raise ValueError(label)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def string(table, at):
    need(0 <= at < len(table) and b'\0' in table[at:], 'Bounded ELF string')
    return table[at:].split(b'\0', 1)[0].decode()
def symbol(raw):
    if raw in OBJECTS: return raw
    m = re.fullmatch(r'\$\$csl_base_address\$\$[0-9]+\$\$([a-z_][a-z0-9_]*)', raw)
    return m[1] if m and m[1] in OBJECTS else None

def verify_manifest(m):
    need(m['schema'] == 'concurrent-halo-initializers-v1' and m['owner_count'] == 12
         and m['exact_ELF_initializers_verified'] is False and m['expected_total_bytes'] == 624,
         'Exact source-only metadata schema/count')
    need(len(m['entries']) == 72, 'All72 owner/array records')
    owners = {o: {} for o in range(12)}
    for e in m['entries']:
        o = e['owner']; name = e['symbol']
        need(type(o) is int and 0 <= o < 12 and (e['x'], e['y']) == (o%4, o//4), 'Authored owner coordinates')
        need(name in OBJECTS and name not in owners[o], 'Unique owner object')
        extent, kind = OBJECTS[name]
        need(e['shape'] == [extent] and e['dtype'] == kind and e['bytes'] == extent*int(kind[-1]), 'Exact initialized object ABI')
        need(re.fullmatch('[0-9a-f]{64}', e['sha256']) is not None, 'Exact object digest')
        need(e['initializer_name'] == ('local_rank_prefix' if name == 'rank_prefix' else name), 'Exact initializer/symbol join')
        if name == 'owner_tag': need(e['sha256'] == sha(struct.pack('<I', o)), 'Owner tag exact bytes')
        owners[o][name] = e
    need(all(set(v) == set(OBJECTS) for v in owners.values()), 'All six objects at every owner')
    return owners

def initialized_objects(data):
    need(len(data) >= 64 and data[:6] == b'\x7fELF\x02\x01', 'ELF64 little endian')
    h = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    _, _, version, _, poff, soff, _, ehsize, psize, pcount, ssize, scount, names = h
    need(version == 1 and ehsize == 64 and psize == 56 and ssize == 64, 'ELF table formats')
    need(0 < pcount <= 4096 and 0 < scount <= 4096 and poff >= 64 and soff >= 64
         and poff+psize*pcount <= len(data) and soff+ssize*scount <= len(data), 'Bounded ELF tables')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, soff+ssize*i) for i in range(scount)]
    loads = [struct.unpack_from('<IIQQQQQQ', data, poff+psize*i) for i in range(pcount)]
    for s in sections:
        if s[1] != 8: need(s[4]+s[5] <= len(data), 'Section bytes in file')
    for p in loads:
        need(p[5] <= p[6] and p[2]+p[5] <= len(data), 'Program filesz/memsz/file bounds')
    need(0 < names < scount and sections[names][1] == 3, 'Section name table')
    ns = sections[names]; strings = data[ns[4]:ns[4]+ns[5]]
    result = {}; payload = {}
    for symtab in sections:
        if symtab[1] != 2: continue
        need(symtab[9] == 24 and symtab[5] % 24 == 0, 'ELF symbol shape')
        need(symtab[6] < scount and sections[symtab[6]][1] == 3, 'Symbol string link')
        st = sections[symtab[6]]; stbytes = data[st[4]:st[4]+st[5]]
        for offset in range(symtab[4], symtab[4]+symtab[5], 24):
            ni, info, _, si, address, size = struct.unpack_from('<IBBHQQ', data, offset)
            raw_name = string(stbytes, ni); name = symbol(raw_name)
            if name is None: continue
            need(name not in result and info & 15 == 1 and 0 < si < scount, 'Unique named allocated object '+name)
            sec = sections[si]; extent, kind = OBJECTS[name]
            need(size == extent*int(kind[-1]) and sec[2] & 3 == 3 and sec[1] in (1, 8), 'Exact writable metadata object ABI')
            need(sec[3] <= address and address+size <= sec[3]+sec[5] <= 49152, 'Metadata SRAM range')
            if sec[1] == 1:
                pos = sec[4]+address-sec[3]
                covers = [p for p in loads if p[0] == 1 and p[3] <= address and address+size <= p[3]+p[5]
                          and p[2]+address-p[3] == pos]
                need(covers and pos+size <= len(data), 'File-backed PT_LOAD covers all object bytes')
                raw = data[pos:pos+size]; origin = 'PROGBITS_file_bytes'
            else:
                file_covers = [p for p in loads if p[0] == 1 and p[3] <= address and address+size <= p[3]+p[5]]
                if file_covers:
                    # NOBITS section bytes need not exist, but a complete PT_LOAD file image can explicitly supply them.
                    positions = [p[2]+address-p[3] for p in file_covers]
                    views = [data[q:q+size] for q in positions]
                    need(all(len(v) == size and v == views[0] for v in views), 'Unambiguous NOBITS file-backed payload')
                    raw = views[0]; pos = positions[0]; origin = 'NOBITS_explicit_PT_LOAD_file_bytes'
                    need(raw == bytes(size), 'Actual NOBITS load bytes are zero, never synthesized')
                    for p in loads:
                        if p[0] != 1: continue
                        lo = max(address, p[3]); hi = min(address+size, p[3]+p[5])
                        if lo < hi:
                            need(data[p[2]+lo-p[3]:p[2]+hi-p[3]] == raw[lo-address:hi-address], 'No conflicting overlapping NOBITS file payload')
                else:
                    covers = [p for p in loads if p[0] == 1 and p[3]+p[5] <= address and address+size <= p[3]+p[6]]
                    need(covers, 'NOBITS fully inside PT_LOAD zero-fill tail')
                    need(not any(p[0] == 1 and max(address, p[3]) < min(address+size, p[3]+p[5]) for p in loads),
                         'No conflicting file-backed payload over NOBITS')
                    raw = bytes(size); pos = None; origin = 'NOBITS_PT_LOAD_zero_fill'
            result[name] = dict(address=address, bytes=size, shape=[extent], dtype=kind, sha256=sha(raw),
                elf_symbol_name=raw_name, section=string(strings, sec[0]), section_type=sec[1],
                file_offset=pos, initialization_origin=origin)
            payload[name] = raw
    need(set(result) == set(OBJECTS), 'All six metadata object symbols required')
    ranges = sorted((x['address'], x['address']+x['bytes']) for x in result.values())
    need(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), 'Metadata objects nonoverlapping')
    owner = struct.unpack('<I', payload['owner_tag'])[0]
    tokens = sorted({p[4] for p in loads if p[0] == 1})
    return dict(owner=owner, objects=result, load_destination_tokens=[hex(t) for t in tokens],
                candidate_fabric_coordinates=[list(x) for x in sorted({((t >> 40)%11, (t >> 40)//11) for t in tokens})])

def inspect_build(build, manifest):
    expected = verify_manifest(manifest); build = Path(build)
    paths = sorted((build/'bin').glob('*.elf'))
    need(len(paths) == 12 and all(p.is_file() and not p.is_symlink() for p in paths), 'Twelve unique owner-tagged compute images')
    seen = set(); records = []
    for path in paths:
        need(path.stat().st_size <= 16*1024**2, 'Bounded compute image')
        raw = path.read_bytes(); parsed = initialized_objects(raw); owner = parsed['owner']
        need(owner in expected and owner not in seen, 'Exactly one authenticated image per owner tag')
        seen.add(owner)
        for name, obj in parsed['objects'].items():
            want = expected[owner][name]
            need(all(obj[k] == want[k] for k in ('bytes', 'shape', 'dtype', 'sha256')), 'Every compiled metadata byte matches source '+name)
        records.append(dict(file=path.relative_to(build).as_posix(), bytes=len(raw), sha256=sha(raw), **parsed))
    need(seen == set(range(12)), 'All twelve logical owners covered')
    return dict(status=STATUS, compute_images=12, initialized_objects_checked=72,
                initialized_bytes_checked=624, logical_elements_checked=216, images=records,
                owner_attribution='Exact initialized owner_tag plus all five mask/rank/count arrays',
                runtime_placement_verified=False, authoritative_paddr_coordinate_encoding_verified=False,
                candidate_paddr_decoding='linear=p_paddr>>40; x=linear%11; y=linear//11; descriptive only',
                native_transport_qualified=False, solver_qualified=False, performance_claimed=False)
