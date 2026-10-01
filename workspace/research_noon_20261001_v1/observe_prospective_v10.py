"""Read-only post-failure census, including disk-free bytes in raw result."""
from pathlib import Path
p=Path(__file__).with_name('observe_matched_v3.py')
s=p.read_text();assert s.count('134')==2
s=s.replace('134','135').replace('vm-census-matched-v3','vm-census-prospective-v10')
exec(compile(s,str(p),'exec'))
