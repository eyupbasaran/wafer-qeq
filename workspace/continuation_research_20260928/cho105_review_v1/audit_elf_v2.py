"""Narrow v2 correction: compute ELF census excludes separately checked I/O ELFs.

The reviewed v1 source/capture remain unchanged. Only the explicit census,
auxiliary-memory check and resulting coverage fields below differ. No retry is
performed by this tool; a caller must authorize and invoke a fresh local run.
"""
import hashlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE_SHA='cbbb3d7faba4c70ad4f2a39a9216b193a895cbcbe1d05e9c6b8431297e874dcc'
base=(HERE/'audit_elf.py').read_bytes()
if hashlib.sha256(base).hexdigest()!=BASE_SHA:
    raise ValueError('Exact preserved v1 source required')
source=base.decode('utf-8')

OLD="""    need(len(paths)==35 and set(p.relative_to(build).as_posix() for p in paths)==
         {n for n in build_before if n.endswith('.elf')},'Exactly35 stored compute ELFs and no extra images')"""
NEW="""    compute_names={p.relative_to(build).as_posix() for p in paths}
    need(len(paths)==35 and compute_names==
         {n for n in build_before if n.startswith('bin/') and n.endswith('.elf')},
         'Exactly35 stored compute ELFs')
    auxiliary_names={n for n in build_before if n.endswith('.elf')}-compute_names
    expected_auxiliary={f'east/bin/out_{i}_0.elf' for i in range(6)} | {f'west/bin/out_{i}_0.elf' for i in range(8)}
    need(auxiliary_names==expected_auxiliary,'Exact14 compiled I/O auxiliary images')
    auxiliaries=[]
    for name in sorted(auxiliary_names):
        data=raw(build/name);mem=memory.inspect_elf(data,name,require_compute_text=False)
        h=struct.unpack_from('<HHIQQQIHHHHHH',data,16);ends=[]
        for i in range(h[9]):
            row=struct.unpack_from('<IIQQQQQQ',data,h[4]+h[8]*i)
            if row[0]==1 and row[3]<49152:ends.append(row[3]+row[6])
        need(ends and max(ends)<=48128 and mem['low_memory_end']<=48128,'Auxiliary static reserve')
        auxiliaries.append(dict(file=name,**ident(data),low_memory_end=mem['low_memory_end'],low_load_end=max(ends)))"""
changes=[(OLD,NEW),
    ("max_low_memory_end=max(r['low_memory_end'] for r in records),",
     "max_low_memory_end=max(r['low_memory_end'] for r in records+auxiliaries),"),
    ("max_low_load_end=max(r['low_load_end'] for r in records),static_reserve_bytes=1024,",
     "max_low_load_end=max(r['low_load_end'] for r in records+auxiliaries),static_reserve_bytes=1024,"),
    ("source_inventory=source_before,build_inventory=build_before,images=records,",
     "source_inventory=source_before,build_inventory=build_before,images=records,auxiliary_images=auxiliaries,stored_auxiliary_images=14,"),
    ("runtime_admitted=False,compile_receipt_ack_join_required=True,",
     "runtime_admitted=False,compile_receipt_ack_join_required=True,prior_v1_source_sha256='"+BASE_SHA+"',correction_scope='Separate35compute_and14compiled_IO_ELFs;memory_check_all49',")]
for old,new in changes:
    if source.count(old)!=1:
        raise ValueError('Exact one-site reviewed correction required')
    source=source.replace(old,new)
exec(compile(source,str(HERE/'audit_elf.py')+' [reviewed v2 I/O census correction]','exec'),globals())
