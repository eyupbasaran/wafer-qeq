"""Preserve v1; correct its transcription-only ELF hash before local custody join."""
import hashlib
from pathlib import Path
P=Path(__file__).with_name('join_terminal.py')
b=P.read_bytes()
assert hashlib.sha256(b).hexdigest()=='d205650a23651da356d1bfa735791e11f08ddb13baf19e41ff09f8456a339ec2'
s=b.decode()
old='49df3b3eaf1e47b793bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
new='49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
assert s.count(old)==1
s=s.replace(old,new,1)
old='source_review_same_author=True,independent_mathematical_reference_check=True,new_external_independent_reviewer=False,'
new="source_review_same_author=True,independent_mathematical_reference_check=bool(numerical and numerical.get('endpoint_acceptance_evaluated')),new_external_independent_reviewer=False,"
assert s.count(old)==1
s=s.replace(old,new,1)
exec(compile(s,str(P)+'::local-only-v2','exec'),globals())
