"""Normalize only source line endings in a pre-science qualification check."""
from pathlib import Path
p=Path(__file__).with_name('qualify_pipeline.py');s=p.read_text()
old="(HERE/'candidate.py').read_bytes()==(probe/'candidate.py').read_bytes()"
assert s.count(old)==1
s=s.replace(old,"(HERE/'candidate.py').read_text()==(probe/'candidate.py').read_text()")
s=s.replace("'Exact qualified prefix implementation'","'Exact qualified prefix text after newline normalization; both byte hashes retained'")
s=s.replace("HERE/'engine-qualification-v1.json'","HERE/'engine-qualification-v2.json'")
exec(compile(s,'newline-normalized-qualification','exec'),{'__file__':str(p),'__name__':'__main__'})
