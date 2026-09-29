"""Preserved tests adapted only for final parser path and valid stored BSS zeros."""
import hashlib
from pathlib import Path

BASE=Path(__file__).with_name('test_static_audit.py')
data=BASE.read_bytes()
if hashlib.sha256(data).hexdigest()!='77c88d761a47a159c0c99ba20b8eb4f39a08f3768d3e28f9928d4059626a92e8':
    raise ValueError('Exact preserved first static test')
source=data.decode().replace("HERE/'audit_elf.py'","HERE/'audit_elf_v2.py'")
old="""    changed=synthetic(True);struct.pack_into('<Q',changed,64+32,32)
    reject(lambda:a.zero_object(bytes(changed)))"""
new="""    changed=synthetic(True);struct.pack_into('<Q',changed,64+32,32)
    need(a.zero_object(bytes(changed))['initialization']=='file_backed_zero_bytes','Explicit stored SDK BSS zeros')
    changed[256]=1;reject(lambda:a.zero_object(bytes(changed)))
    mixed=synthetic(True);struct.pack_into('<Q',mixed,64+32,16)
    obj=a.zero_object(bytes(mixed))
    need(obj['initialization']=='mixed_file_backed_zeros_and_zero_fill' and
         obj['load_initialization']==[dict(file_backed_bytes=16,zero_fill_bytes=16)],'Explicit mixed zero provenance')"""
if source.count(old)!=1:raise ValueError('Unique NOBITS test correction')
source=source.replace(old,new,1).replace('file-backed NOBITS ambiguity','nonzero file-backed NOBITS')
exec(compile(source,str(BASE)+'::v2-test','exec'),globals())
