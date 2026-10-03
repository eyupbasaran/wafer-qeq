"""Run the frozen continuous MD measurement on the registered new input."""
import hashlib
from pathlib import Path

source=Path('saline_md.py').read_text()
assert hashlib.sha256(source.encode()).hexdigest()=='c298f5ea39bbea6521bb1385668014f0bb55ec4fb80d01b73fe588d58ec2f875'
for old,new in [('saline_protocol_v1.json','uniform_metal_protocol_v1.json'),
                ('saline_preparation_receipt_v1.json','uniform_metal_preparation_receipt_v1.json'),
                ('saline-preparation-v1','uniform-metal-preparation-v1')]:
    assert source.count(old)==1,(old,source.count(old))
    source=source.replace(old,new)
exec(compile(source,'registered-uniform-metal-md','exec'))
