"""Read-only exact initialized-object verification in original compiler ELFs."""
import hashlib
from pathlib import Path
import struct


def need(ok, message):
    if not ok:
        raise ValueError(message)


def initialized_objects(data):
    need(len(data) >= 64 and data[:6] == b'\x7fELF\x02\x01', 'ELF64 little endian')
    header = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    _, _, version, _, poff, soff, _, ehsize, psize, pcount, ssize, scount, names = header
    need(version == 1 and ehsize == 64 and psize == 56 and ssize == 64, 'ELF header shape')
    need(poff + psize * pcount <= len(data) and soff + ssize * scount <= len(data), 'ELF table bounds')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, soff + ssize * i) for i in range(scount)]
    need(0 < names < len(sections), 'Section names index')
    n = sections[names]
    strings = data[n[4]:n[4] + n[5]]
    def string(table, index):
        need(0 <= index < len(table) and b'\0' in table[index:], 'String bounds')
        return table[index:].split(b'\0', 1)[0].decode()
    loads = [struct.unpack_from('<IIQQQQQQ', data, poff + psize * i) for i in range(pcount)]
    objects = {}
    for section in sections:
        if section[1] != 2:
            continue
        need(section[9] == 24 and section[5] % 24 == 0 and section[4] + section[5] <= len(data), 'Symbol table bounds')
        need(section[6] < len(sections), 'Symbol names link')
        symnames = sections[section[6]]
        table = data[symnames[4]:symnames[4] + symnames[5]]
        for offset in range(section[4], section[4] + section[5], 24):
            nameidx, info, other, shidx, address, size = struct.unpack_from('<IBBHQQ', data, offset)
            name = string(table, nameidx)
            if name not in ('initialized_f32', 'initialized_u16'):
                continue
            need(name not in objects and info & 15 == 1 and 0 < shidx < len(sections), 'Unique object symbol')
            owner = sections[shidx]
            need(owner[1] == 1 and owner[2] & 3 == 3, 'Initialized allocated writable PROGBITS object')
            need(owner[3] <= address and address + size <= owner[3] + owner[5] <= 49152, 'Object section bounds')
            file_offset = owner[4] + address - owner[3]
            need(file_offset + size <= len(data), 'Object payload bounds')
            covering = [p for p in loads if p[0] == 1 and p[3] <= address
                        and address + size <= p[3] + p[5]
                        and p[2] + address - p[3] == file_offset]
            need(covering, 'Object bytes covered by PT_LOAD file payload')
            objects[name] = dict(address=address, bytes=size, hex=data[file_offset:file_offset + size].hex(),
                 section=string(strings, owner[0]), section_flags=owner[2],
                 initialized=True, mutable_section=True)
    need(set(objects) == {'initialized_f32', 'initialized_u16'}, 'Both named mutable objects required')
    return objects


def inspect_build(build, fixture):
    need(fixture['schema'] == 'public-csl-static-initialization-smoke-v1', 'Exact fixture schema')
    need((fixture['width'], fixture['height']) == (2, 1) and len(fixture['tiles']) == 2, 'Two-PE fixture')
    expected = {i: dict(initialized_f32=struct.pack('<4I', *tile['f32_bits']).hex(),
                       initialized_u16=struct.pack('<6H', *tile['u16']).hex())
                for i, tile in enumerate(fixture['tiles'])}
    images = sorted(Path(build).joinpath('bin').glob('*.elf'))
    need(len(images) == 2 and all(not p.is_symlink() for p in images), 'Two distinct compiler compute images')
    records = []
    seen = set()
    for path in images:
        raw = path.read_bytes()
        found = initialized_objects(raw)
        need(found['initialized_f32']['bytes'] == 16 and found['initialized_u16']['bytes'] == 12,
             'No extra array storage in named objects')
        bits = {name: item['hex'] for name, item in found.items()}
        matches = [i for i, value in expected.items() if bits == value]
        need(len(matches) == 1 and matches[0] not in seen, 'Unique complete per-PE initialized payload')
        seen.add(matches[0])
        records.append(dict(file=path.relative_to(build).as_posix(), sha256=hashlib.sha256(raw).hexdigest(),
                            fixture_tile=matches[0], objects=found))
    need(seen == {0, 1}, 'Both per-PE payloads compiled')
    return dict(status='PASS_STATIC_INITIALIZERS_IN_WRITABLE_ELF_DATA', images=records,
                initialized_bytes_per_pe=28, scientific_operator_qualified=False,
                runtime_placement_verified=False,
                limitations=['Named object sizes are exact; other compiler-generated copies are not excluded.',
                             'PT_LOAD bytes and writable section flags are observed. Runtime readback must verify loading and placement.'])
