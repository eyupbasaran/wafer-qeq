"""Saved-evidence synthesis check only. No solver imports or execution."""
import hashlib,json,re,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
EXTERNAL=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    paths=[EXTERNAL/'audit-v2/result.json',EXTERNAL/'standard_minres_control_v1/audit-v1/result.json']
    prior=json.loads(paths[0].read_bytes());control=json.loads(paths[1].read_bytes());report=(HERE/'REPORT_DRAFT.md').read_text(encoding='utf-8')
    assert sha(paths[0])=='910e51684a8f75ee52ca2b55748533670e5c863a24abc819a98f3b34beef52c7'
    assert prior['independent_original_equation_checks']==324 and control['independent_checks']==216
    cells=[]
    for label,audit,baseline,display in [('Exact construction',prior,'jacobi-cubic','Jacobi'),('Standard MINRES control',control,'minres-kkt-cubic','MINRES')]:
        for case,name in [('water','Water3000'),('cho','CHO105')]:
            cand=statistics.median(audit['totals'][case]['dense-fixed-cubic']);base=statistics.median(audit['totals'][case][baseline]);saving=100*(1-cand/base)
            row=f'| {label} | {name} | {cand:.6f} | {display} {base:.6f} | {saving:.2f}% | Pass |'
            assert row in report,row
            cells.append(dict(campaign=label,case=case,candidate=cand,baseline=base,reduction_percent=saving))
    links=re.findall(r'\]\(([^)]+)\)',report)
    for link in links:
        if not link.startswith('http'):assert (HERE/link).is_file(),link
    result=dict(status='PASS_FOUR_DISPLAYED_COMPARISONS_AND_READING_MAP',sources={str(p):sha(p) for p in paths},table=cells,
        local_links=len(links),report_sha256=sha(HERE/'REPORT_DRAFT.md'),new_science=False,publication_ready=False)
    with (HERE/'CHECK.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
