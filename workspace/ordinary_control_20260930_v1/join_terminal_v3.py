"""Local custody join with preserved v1, valid pin, and standard module registration."""
import hashlib
from pathlib import Path
P=Path(__file__).with_name('join_terminal.py')
b=P.read_bytes()
assert hashlib.sha256(b).hexdigest()=='d205650a23651da356d1bfa735791e11f08ddb13baf19e41ff09f8456a339ec2'
s=b.decode()
changes={
 '49df3b3eaf1e47b793bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
 'm=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m':'m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m',
 'source_review_same_author=True,independent_mathematical_reference_check=True,new_external_independent_reviewer=False,':"source_review_same_author=True,independent_mathematical_reference_check=bool(numerical and numerical.get('endpoint_acceptance_evaluated')),new_external_independent_reviewer=False,",
}
for a,z in changes.items():
    assert s.count(a)==1
    s=s.replace(a,z,1)
exec(compile(s,str(P)+'::local-only-v3','exec'),globals())
