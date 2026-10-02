"""Read ar member payload hashes; ignore only archive index/name tables."""
import hashlib
from pathlib import Path
def members(path):
    data=Path(path).read_bytes();assert data[:8]==b'!<arch>\n'
    offset=8;raw=[];names=b''
    while offset<len(data):
        header=data[offset:offset+60];assert len(header)==60 and header[58:60]==b'`\n'
        size=int(header[48:58]);name=header[:16].decode('ascii').strip()
        start=offset+60;body=data[start:start+size];assert len(body)==size
        if name=='//':names=body
        raw.append((name,body));offset=start+size+(size%2)
    assert offset==len(data)
    result=[]
    for name,body in raw:
        if name in ['/','//','/SYM64/']:continue
        if name.startswith('/') and name[1:].isdigit():
            index=int(name[1:]);suffix=names[index:];end=suffix.find(b'\0')
            if end<0:end=suffix.find(b'/\n')
            assert end>=0;name=suffix[:end].decode('utf-8')
        elif name.startswith('#1/'):
            size=int(name[3:]);name=body[:size].decode('utf-8').rstrip('\0');body=body[size:]
        else:name=name.rstrip('/')
        result.append((name,hashlib.sha256(body).hexdigest()))
    return result
