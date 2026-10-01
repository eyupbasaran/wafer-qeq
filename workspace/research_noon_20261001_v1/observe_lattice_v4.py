"""Fresh root-owned read-only observation; same exact pinned boot and guard."""
from pathlib import Path
p=Path(__file__).with_name('observe_matched_v3.py');s=p.read_text()
assert s.count("'vm-census-matched-v3'")==1
s=s.replace("'vm-census-matched-v3'","'vm-census-lattice-v4'")
exec(compile(s,'lattice-read-only-observation','exec'),{'__file__':__file__,'__name__':'__main__'})
