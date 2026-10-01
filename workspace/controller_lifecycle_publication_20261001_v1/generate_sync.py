"""Fresh one-attempt follow-up receipt sync; no science or old ref changes."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
s=(ROOT/'controller_release_publication_20261001_v1/sync_followup.py').read_text()
changes={
 'research/controller-release-qualification-v1':'research/controller-lifecycle-intervention-v1',
 'observe_release_v5.py':'observe_lifecycle_v6.py',
 'vm-census-release-v5':'vm-census-lifecycle-v6',
 'Verify lifecycle qualification Release and preserve diagnosis source receipt':'Verify matched lifecycle intervention Release and source receipt',
 "ROOT/'lattice_cost_diagnostic_20261001_v1'/n":"HERE/n"
}
for old,new in changes.items():assert s.count(old)==1,old;s=s.replace(old,new)
compile(s,str(HERE/'sync_followup.py'),'exec')
with (HERE/'sync_followup.py').open('x',encoding='utf8') as f:f.write(s)
print('PREPARED_RECEIPT_SYNC_NO_REMOTE_ACTIONS')
