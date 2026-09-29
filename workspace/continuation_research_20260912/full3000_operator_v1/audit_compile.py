"""Local byte/parameter replay and separate ELF section-bound cross-check.

No SDK/compiler/runtime imports or scientific calculations. Static bounds do
not establish dynamic-stack safety, placement semantics or runtime liveness.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

HERE=Path(__file__).resolve().parent
ROOT=HERE/'compile-v3/retrieved'
LIMIT=49152


def digest(raw):return hashlib.sha256(raw).hexdigest()


def sections(raw):
    if raw[:6]!=b'\x7fELF\x02\x01':raise ValueError('ELF64 LE')
    offset=struct.unpack_from('<Q',raw,40)[0]
    entrysize,count,names=struct.unpack_from('<HHH',raw,58)
    if entrysize!=64 or count==0 or offset+count*entrysize>len(raw):raise ValueError('Section bounds')
    rows=[struct.unpack_from('<IIQQQQIIQQ',raw,offset+i*entrysize) for i in range(count)]
    names_row=rows[names];strings=raw[names_row[4]:names_row[4]+names_row[5]]
    output=[]
    for r in rows:
        name=strings[r[0]:].split(b'\0',1)[0].decode()
        if r[2]&2 and r[5] and r[3]<LIMIT:
            if r[3]+r[5]>LIMIT:raise ValueError('Static SRAM overflow')
            output.append(dict(name=name,address=r[3],bytes=r[5]))
    return output


def main():
    out=HERE/'compile-audit-v1';out.mkdir(exist_ok=False)
    receipt=(ROOT/'retrieval-manifest.json').read_bytes()
    retrieved=json.loads((HERE/'compile-v3/result.json').read_text())
    if digest(receipt)!=retrieved['receipt_sha256']:raise ValueError('Receipt identity')
    manifest=json.loads(receipt)
    actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()}
    if actual!=set(manifest['files'])|{'retrieval-manifest.json'}:raise ValueError('Closed returned inventory')
    for name,spec in manifest['files'].items():
        p=ROOT/name
        if p.is_symlink():raise ValueError('Symlink')
        raw=p.read_bytes()
        if len(raw)!=spec['bytes'] or digest(raw)!=spec['sha256']:raise ValueError('File identity: '+name)
    intent=json.loads((HERE/'compile-v3/intent.json').read_text())
    for name,item in intent['manifest']['files'].items():
        if manifest['files'][name]!=item:raise ValueError('Source persistence')
    loader=importlib.util.spec_from_file_location('saved_elf_gate',ROOT/'elf_gate.py')
    parser=importlib.util.module_from_spec(loader);loader.loader.exec_module(parser)
    memory=json.loads((ROOT/'memory.json').read_text())
    inspected=parser.inspect_build(ROOT/'build',memory['expected_params'],fabric_width=47,offset_x=4,offset_y=1)
    if inspected!=memory:raise ValueError('Local stored-image replay differs')
    compute=[e for e in memory['images'] if e['file'].startswith('bin/')]
    cross=[]
    for image in compute:
        s=sections((ROOT/'build'/image['file']).read_bytes())
        end=max(x['address']+x['bytes'] for x in s)
        if end!=image['low_memory_end']:raise ValueError('Independent section boundary mismatch')
        cross.append(dict(file=image['file'],end=end,sections=s))
    worst=max(cross,key=lambda e:e['end'])
    result=dict(status='PASS_LOCAL_IDENTITY_REPLAY_AND_SECTION_CROSSCHECK',
                authenticated_files=len(manifest['files']),compute_images=len(compute),
                min_low_memory_end=min(e['end'] for e in cross),max_low_memory_end=worst['end'],
                static_address_headroom=LIMIT-worst['end'],worst_image=worst,
                omitted_planned_checkpoint_observation_bytes=4952,
                observations_alone_exceed_headroom_by=4952-(LIMIT-worst['end']),
                conclusion='The unmodified operator harness cannot accept the planned observation arrays, even before adding solver code/state.',
                numerical_correctness_proven=False,full_solver_fit_proven=False,
                limitation='Static stored-image bounds only; stack/spills, materialization and actual runtime remain unqualified.',
                retrieval_receipt_sha256=digest(receipt))
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
