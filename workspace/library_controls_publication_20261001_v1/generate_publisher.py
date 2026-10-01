"""Retain previous private-only, no-force, no-retry publication safeguards."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
source=(ROOT/'equal_stop_publication_20261001_v1/publish.py').read_text()
changes=[('research/equal-stop-host-controls-v1','research/library-host-controls-v1'),
 ('research-equal-stop-host-controls-2026-10-01','research-library-host-controls-2026-10-01'),
 ('775494064fd4e12352662883cb69b17aa29fec27','552b6fd4b5bd3e0085f4f6ccdae3f3c32e4fc573'),
 ('PASS_ALL_MEMBERS_AND_576_COST_RECORDS','PASS_ALL_MEMBERS_AND_900_COST_RECORDS'),
 ('workspace/research_noon_20261001_v1','workspace/noon_source_inventory_20261001_v1'),
 ('Compare host solvers with every-update acceptance and direct Cholesky control','Test hoisted PCG against standard library-return CG and MINRES controls'),
 ('Every-update host QEq controls and direct Cholesky comparison','Standard library QEq controls with complete accepted-cost evidence'),
 ('dst=REPO/name;copy(src,dst);copied[name]=pin','dst=REPO/name\n            if dst.exists():\n                assert ident(dst)==pin;continue\n            copy(src,dst);copied[name]=pin')]
for before,after in changes:
    assert source.count(before)==1,before;source=source.replace(before,after)
compile(source,'library-publisher','exec')
with (HERE/'publish.py').open('x',encoding='utf-8',newline='\n') as f:f.write(source)
source=(ROOT/'equal_stop_publication_20261001_v1/sync_receipt.py').read_text()
changes=[('research/equal-stop-host-controls-v1','research/library-host-controls-v1'),
 ("PARENT='68da305d50236b235ea79f60d8bf9f1457cfcbce'", "PARENT=json.loads((HERE/'BRANCH_RECEIPT.json').read_bytes())['commit']"),
 ("    paths+=sorted(p for p in (ROOT/'noon_source_inventory_20261001_v1').rglob('*') if p.is_file())",''),
 ('Record verified equal-stop release and read-only next-cohort source inventory','Record verified standard-library control release receipt')]
for before,after in changes:
    assert source.count(before)==1,before;source=source.replace(before,after)
compile(source,'library-receipt-sync','exec')
with (HERE/'sync_receipt.py').open('x',encoding='utf-8',newline='\n') as f:f.write(source)
print('GENERATED_PUBLISH_AND_SYNC')
