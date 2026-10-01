"""Specialize reviewed one-attempt private branch/release publishing code."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
source=ROOT/'controller_release_publication_20261001_v1/publish.py'
s=source.read_text()
changes={
    "BRANCH='research/controller-release-qualification-v1'":"BRANCH='research/controller-lifecycle-intervention-v1'",
    "TAG='research-controller-release-qualification-2026-10-01'":"TAG='research-controller-lifecycle-intervention-2026-10-01'",
    "PARENT='1764857a372f5dc7205219ecf8ee3adeb972c772'":"PARENT='44dc99ab85454aef78e82821a6739acafa08d0ee'",
    "PASS_ALL_MEMBERS_AND_420_RELEASE_QUALIFIED_RECORDS":"PASS_CAS_ALL_FILES_AND3600_RECORDS",
    "Qualify common controller release with420 exact accepted outputs and cost diagnosis":"Audit3600 matched endpoints for common controller lifecycle intervention",
    "Exact controller-release qualification and complete-control cost diagnosis":"Matched controller lifecycle intervention:3600 audited endpoints",
}
for old,new in changes.items():assert s.count(old)==1,old;s=s.replace(old,new)
with (HERE/'publish.py').open('x',encoding='utf8') as f:f.write(s)
compile(s,str(HERE/'publish.py'),'exec')
print('PUBLISHER_PREPARED_NO_REMOTE_ACTIONS')
