"""Read ELF section sizes from retrieved builds; no code execution or SDK needed."""
import argparse
import json
from pathlib import Path
import struct


def sections(path):
    data=path.read_bytes()
    assert data[:6]==b'\x7fELF\x02\x01', 'Expected ELF64 little endian'
    header=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    offset,size,count,string_index=header[5],header[10],header[11],header[12]
    assert size==64 and 0<string_index<count and offset+size*count<=len(data)
    rows=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)]
    table=rows[string_index]
    strings=data[table[4]:table[4]+table[5]]
    result=[]
    for row in rows:
        name=strings[row[0]:].split(b'\0',1)[0].decode()
        if row[2]&2 and row[3]<48*1024:
            assert row[3]+row[5]<=48*1024, f'Low-memory section crosses 48KiB: {name}'
            result.append({'name':name,'address':row[3],'bytes':row[5],'type':row[1]})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    arms={}
    for arm in ('baseline','vector210','allbuffers'):
        paths=sorted((args.root/'builds'/arm/'bin').glob('*.elf'))
        assert len(paths)==105
        rows=[]
        for path in paths:
            items=sections(path)
            rows.append({'file':path.name,'sections':items,
                         'low_memory_high_water_bytes':max(x['address']+x['bytes'] for x in items),
                         'text_bytes':sum(x['bytes'] for x in items if x['name']=='.text'),
                         'bss_bytes':sum(x['bytes'] for x in items if x['name']=='.bss')})
        arms[arm]={'pes':len(rows),'max_low_memory_high_water_bytes':max(r['low_memory_high_water_bytes'] for r in rows),
                   'max_text_bytes':max(r['text_bytes'] for r in rows),'max_bss_bytes':max(r['bss_bytes'] for r in rows),
                   'per_pe':rows}
    result={'schema':'qeq-zero-fill-elf-section-inventory-v1','arms':arms,
            'caveat':'Read-only allocated low-address section inventory, not a stack bound or DSR liveness proof. Hardware configuration sections above48KiB excluded.'}
    with args.output.open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps({arm:{k:v for k,v in info.items() if k!='per_pe'} for arm,info in arms.items()},indent=2))


if __name__=='__main__':main()
