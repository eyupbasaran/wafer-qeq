"""Checked mechanical adaptation of the immediately preceding private publisher."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'matched_projected_publication_20261001_v1'
def emit(name,changes):
    text=(OLD/name).read_text()
    for before,after,count in changes:
        assert text.count(before)==count,(name,before,text.count(before));text=text.replace(before,after)
    compile(text,name,'exec')
    with (HERE/name).open('x',newline='\n') as f:f.write(text)
emit('package.py',[
    ('matched_projected_controls_20261001_v1','neutralized_controls_20261001_v1',1),
    ('QEq_MATCHED_PROJECTED_CONTROLS_PARTIAL_20261001.zip','QEq_BOUNDED_NEUTRALIZATION_PARTIAL_20261001.zip',1),
    ('907','914',3),('906','913',1),('1193','1186',1),
    ("('AuO',0,'projected-jacobi',6)","('AuO',0,'projected-jacobi',13)",1),
    ("p=read('saved-neutrality-probe-v1/RESULT.json')\n        assert p['source_trace_sha256']==rejected['trace_sha256'] and p['original_rejection_unchanged'] and not p['full_online_H_gate_recomputed']\n        assert read('audit-capture-water-p0-v2/result.json')['passed'] is False",
     "p=read('saved-comparison-v1/RESULT.json')\n        assert p['source_trace_sha256']==rejected['trace_sha256'] and p['P2_fixed_point'] and p['same_parent_trace_count']==900\n        assert read('audit-capture-water-p0-v2/result.json')['passed'] is True\n        assert sum(r['neutrality_corrections'] for r in records)==5",1),
    ("'research-new-chemistry-sources-2026-10-01','research-library-host-controls-2026-10-01'", "'research-matched-projected-controls-2026-10-01','research-new-chemistry-sources-2026-10-01'",1)])
emit('publish.py',[
    ('research/matched-projected-controls-v1','research/bounded-neutralization-controls-v1',1),
    ('research-matched-projected-controls-2026-10-01','research-bounded-neutralization-controls-2026-10-01',1),
    ('f1ed0c515ce63d1f7ea0b3775be2ef61799ea0c3','57bdda66fd90c9f17ef103b96bfce20cc34484ed',1),
    ('PASS_ALL_MEMBERS_AND_907_PARTIAL_RECORDS','PASS_ALL_MEMBERS_AND_914_PARTIAL_RECORDS',1),
    ("*sorted(prep['copied']))","*sorted({'/'.join(n.split('/')[:2]) for n in prep['copied']}))",1),
    ('Preserve matched projected controls, completed-case results and AuO gate rejection','Preserve bounded endpoint correction failure, complete cost evidence and exact fixed point',1),
    ('Matched projected controls and exact AuO neutrality diagnosis','Bounded QEq endpoint correction and its AuO fixed-point failure',1)])
print('GENERATED_PUBLICATION')
