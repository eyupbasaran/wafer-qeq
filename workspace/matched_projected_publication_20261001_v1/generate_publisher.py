"""Mechanical new-namespace adaptation of the preserved publication workflow."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
source=ROOT/'new_chemistry_publication_20261001_v1/publish.py'
text=source.read_text()
changes={
"BRANCH='research/new-chemistry-sources-v1'":"BRANCH='research/matched-projected-controls-v1'",
"TAG='research-new-chemistry-sources-2026-10-01'":"TAG='research-matched-projected-controls-2026-10-01'",
"PARENT='a69c7e3779d35bf0590ae58cb9dbc74223dd4600'":"PARENT='f1ed0c515ce63d1f7ea0b3775be2ef61799ea0c3'",
'PASS_ALL_MEMBERS_AND_48_SOURCE_REFERENCES':'PASS_ALL_MEMBERS_AND_907_PARTIAL_RECORDS',
"assert name.startswith('workspace/');src=ROOT/name[10:];assert ident(src)==pin":"if not name.startswith('workspace/'):\n                assert name.startswith('runtime-sources/');binary+=1;continue\n            src=ROOT/name[10:];assert ident(src)==pin",
"*sorted({'workspace/'+STUDY.name,'workspace/'+HERE.name})":"*sorted(prep['copied'])",
'Qualify three prospectively prescribed QEq chemistry trajectories and independent references':'Preserve matched projected controls, completed-case results and AuO gate rejection',
'Three new QEq chemistry sources with complete raw evidence':'Matched projected controls and exact AuO neutrality diagnosis',
"git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check')":"git('check-authored','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*sorted(DOCS), 'workspace/'+STUDY.name+'/RESULT.md', 'workspace/'+STUDY.name+'/README.md', 'workspace/'+HERE.name+'/*.py')",
}
for old,new in changes.items():
    assert text.count(old)==1,old;text=text.replace(old,new)
compile(text,'matched-controls-publisher','exec')
with (HERE/'publish.py').open('x',newline='\n') as f:f.write(text)
print('GENERATED',hashlib.sha256(source.read_bytes()).hexdigest(),hashlib.sha256(text.encode()).hexdigest())
