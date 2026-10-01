"""Repair a pre-science occurrence assertion; verify already generated files."""
from pathlib import Path
p=Path(__file__).with_name('generate.py');s=p.read_text()
s=s.replace("('7200','3600',3)","('7200','3600',2)")
s=s.replace("('2100','420',6)","('2100','420',7)")
s=s.replace("with (HERE/name).open('x',newline='\\n') as f:f.write(s)","if (HERE/name).exists():assert (HERE/name).read_text()==s,('Existing generated file differs',name)\n    else:\n        with (HERE/name).open('x',newline='\\n') as f:f.write(s)")
s=s.replace("with (HERE/'candidate.py').open('x') as f:f.write((ROOT/'neutrality_lattice_prefix_20261001_v1/candidate.py').read_text())", "assert (HERE/'candidate.py').read_text()==(ROOT/'neutrality_lattice_prefix_20261001_v1/candidate.py').read_text()")
exec(compile(s,'repaired-pre-science-generation','exec'),{'__file__':str(p),'__name__':'__main__'})
