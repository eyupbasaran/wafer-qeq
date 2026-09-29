"""Narrow static-parser correction for SDK's file-backed zero NOBITS arrays.

The full object must still be covered by a PT_LOAD memory extent, and every
file-backed byte must equal zero. Section type alone does not tell us whether
the SDK stores BSS zeros in p_filesz. Preserve both provenance cases explicitly.
"""
import hashlib
from pathlib import Path

BASE=Path(__file__).with_name('audit_elf.py')
BASE_SHA='c47124a71157f07eb8bdc6f49f24e9fe270aeef88fd346712043c37f8a669f01'
data=BASE.read_bytes()
if BASE.is_symlink() or hashlib.sha256(data).hexdigest()!=BASE_SHA:
    raise ValueError('Exact preserved static-auditor v1 required')
source=data.decode()
changes=[
    ("                else:\n                    need(address>=p[3]+p[5],'NOBITS object lies entirely in zero-fill tail')",
     "                # SDK NOBITS may contain explicit zero bytes in PT_LOAD;\n                # payload equality above authenticates both filesz and zero-fill."),
    ("initialization='PT_LOAD_zero_fill' if s[1]==8 else 'file_backed_zero_bytes',",
     "initialization=('file_backed_zero_bytes' if all(address+size<=p[3]+p[5] for p in covering) else\n                                                'PT_LOAD_zero_fill' if all(address>=p[3]+p[5] for p in covering) else\n                                                'mixed_file_backed_zeros_and_zero_fill'),\n                                load_initialization=[dict(file_backed_bytes=max(0,min(size,p[5]-(address-p[3]))),\n                                                          zero_fill_bytes=size-max(0,min(size,p[5]-(address-p[3])))) for p in covering],"),
]
for old,new in changes:
    if source.count(old)!=1:raise ValueError('Unique reviewed zero-initializer correction')
    source=source.replace(old,new,1)
exec(compile(source,str(BASE)+'::v2-zero-load-format','exec'),globals())
