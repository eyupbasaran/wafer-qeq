"""Capture actual all-35 CHO105 ELF objects/functions, without native execution.

Complements analyze.py's unqualified-name inventory: imported-module object
names retain the spmv_mod. prefix. Original evidence-v1 is left untouched.
"""
import hashlib
import json
from pathlib import Path
import struct

import analyze as a


def functions(raw):
    h = struct.unpack_from('<HHIQQQIHHHHHH', raw, 16)
    ss = [struct.unpack_from('<IIQQQQIIQQ', raw, h[5]+h[10]*i) for i in range(h[11])]
    out = []
    for s in ss:
        if s[1] != 2:
            continue
        names = ss[s[6]]
        strings = raw[names[4]:names[4]+names[5]]
        for at in range(s[4], s[4]+s[5], s[9]):
            ni, info, _, si, address, size = struct.unpack_from('<IBBHQQ', raw, at)
            if info & 15 != 2 or not size or not 0 < si < len(ss) or address >= 49152:
                continue
            name = strings[ni:].split(b'\0', 1)[0].decode()
            out.append(dict(name=name, address=address, bytes=size))
    return out


def main():
    dest = a.HERE / 'anchor-symbols-v1.json'
    a.need(not dest.exists(), 'Fresh symbol capture')
    audit = json.loads(a.pinned(a.AUDIT, a.AUDIT_SHA))
    rows = []
    for item in audit['images']:
        raw = a.pinned(a.BUILD/item['file'], item['sha256'])
        objects, sections = a.elf_objects(raw)
        wanted = set(a.MATRIX) | set(a.ROW_SCRATCH) | {'hq_packet', 'q_column_bits'}
        tracked = [o for o in objects if o['name'].removeprefix('spmv_mod.') in wanted]
        matrix = [o for o in tracked if o['name'] in a.MATRIX]
        scratch = [o for o in tracked if o['name'].removeprefix('spmv_mod.') in a.ROW_SCRATCH]
        packet = [o for o in tracked if o['name'] == 'spmv_mod.hq_packet']
        qcol = [o for o in tracked if o['name'] == 'q_column_bits']
        a.need(len(matrix) == 9 and sum(o['bytes'] for o in matrix) == 1926, 'Exact matrix retained')
        a.need(len(scratch) == 12 and sum(o['bytes'] for o in scratch) == 540, 'Exact scratch retained')
        a.need(len(packet) == 1 and packet[0]['bytes'] == 124, 'Packet retained')
        a.need(len(qcol) == 1 and qcol[0]['bytes'] == 84, 'q-column retained')
        rows.append(dict(file=item['file'], sha256=item['sha256'], owner=item['owner'],
                         end=item['low_memory_end'], tracked=tracked,
                         tracked_bytes=sum(o['bytes'] for o in tracked), objects=objects,
                         functions=functions(raw),
                         low_sections=[s for s in sections if s['flags'] & 2 and s['bytes'] and s['address'] < 49152]))
    result = dict(schema='cho105-all35-memory-symbol-capture-v1', audit_sha256=a.AUDIT_SHA,
                  input_pinned_actual_ELFs=True, images=rows, script=a.ident(Path(__file__).read_bytes()),
                  compiler_invocations=0, runtime_sessions=0,
                  caveat='Symbol sizes describe existing CHO105 ELF only; not a fit prediction for another source or geometry.')
    with dest.open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps(dict(file=str(dest), sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                          images=len(rows), tracked_bytes=sorted({r['tracked_bytes'] for r in rows})), indent=2))


if __name__ == '__main__':
    main()
