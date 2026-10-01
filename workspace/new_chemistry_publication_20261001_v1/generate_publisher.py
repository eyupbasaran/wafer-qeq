"""Exact mechanical adaptation of the preserved private publication workflow."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
source=ROOT/'library_controls_publication_20261001_v1/publish.py'
text=source.read_text()
changes={
"BRANCH='research/library-host-controls-v1'":"BRANCH='research/new-chemistry-sources-v1'",
"TAG='research-library-host-controls-2026-10-01'":"TAG='research-new-chemistry-sources-2026-10-01'",
"PARENT='552b6fd4b5bd3e0085f4f6ccdae3f3c32e4fc573'":"PARENT='a69c7e3779d35bf0590ae58cb9dbc74223dd4600'",
"PASS_ALL_MEMBERS_AND_900_COST_RECORDS":"PASS_ALL_MEMBERS_AND_48_SOURCE_REFERENCES",
"if src.suffix=='.npz':binary+=1;continue":"if src.suffix in ('.npz','.wqeq') or src.stat().st_size>524288 or name.endswith('/retrieval-v1/stdout.txt'):binary+=1;continue",
"'workspace/'+STUDY.name,'workspace/'+HERE.name,'workspace/noon_source_inventory_20261001_v1'":"'workspace/'+STUDY.name,'workspace/'+HERE.name",
"Test hoisted PCG against standard library-return CG and MINRES controls":"Qualify three prospectively prescribed QEq chemistry trajectories and independent references",
"Standard library QEq controls with complete accepted-cost evidence":"Three new QEq chemistry sources with complete raw evidence",
}
for old,new in changes.items():
    assert text.count(old)==1,old;text=text.replace(old,new)
compile(text,'new-source-publisher','exec')
with (HERE/'publish.py').open('x',newline='\n') as f:f.write(text)
print('GENERATED',hashlib.sha256(source.read_bytes()).hexdigest(),hashlib.sha256(text.encode()).hexdigest())
