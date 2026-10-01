"""Small table-only audit companion; execute cells in-order without a kernel."""
import contextlib,io,json
from pathlib import Path
import nbformat
HERE=Path(__file__).resolve().parent
def main():
    cells=[nbformat.v4.new_markdown_cell('''# Complete-control cost diagnosis: runnable audit companion

## Context and methods
Read-only analysis of all 2,100 preserved accepted records, in instrumented host seconds. No solver runs. Original gates remain unchanged. The five-case small table is sufficient for this audit companion; no chart adds a separate finding. See `RESULT.md` for the complete interpretation and limitations.

Run from this directory after restoring the linked complete Release and its workspace paths. This companion reuses `analyze.calculate`; the independent check is `check.py`, not a second invocation of this notebook. The saved cells were executed sequentially in an isolated Python namespace by `build_notebook.py`, without Jupyter kernel services. No claim of notebook-viewer visual inspection is made.'''),
    nbformat.v4.new_code_cell('''from decimal import Decimal
import analyze
result = analyze.calculate()
print(result['status'], result['record_count'], 'records; solver calls:', result['solver_calls'])'''),
    nbformat.v4.new_markdown_cell('## Results\nAll five repeated measurements are retained; the alternative is retrospectively selected by median.'),
    nbformat.v4.new_code_cell('''print(f"{'Case':<7} {'Alternative':<18} {'FSAI wins/5':<13} {'H: FSAI/alt':<15}")
for case in result['cases']:
    alt = case['fastest_median_alternative']
    pairs = [x for x in case['comparisons'] if x['baseline'] == alt]
    wins = sum(Decimal(x['total_delta']) < 0 for x in pairs)
    work = case['work']
    print(f"{case['case']:<7} {alt:<18} {wins}/5           {work['constrained-fsai']['total_H']}/{work[alt]['total_H']}")'''),
    nbformat.v4.new_markdown_cell('## Position-associated common-work differences\nPercent first observation minus the median of four later observations, across all methods. One observation per method/position; these are not causal estimates.'),
    nbformat.v4.new_code_cell('''print(f"{'Case':<7} {'Total range (%)':<23} {'Common-work range (%)'}")
for case in result['cases']:
    a = [Decimal(x['first_vs_later_total_percent']) for x in case['position']]
    b = [Decimal(x['first_vs_later_common_percent']) for x in case['position']]
    print(f"{case['case']:<7} {min(a):7.2f} to {max(a):7.2f}    {min(b):7.2f} to {max(b):7.2f}")'''),
    nbformat.v4.new_markdown_cell('## Takeaway\nThe larger cases show position-associated variation in both total and common costs, while direct Cholesky wins every paired small-case comparison. A synthetic callback-lifetime witness is a testable harness mechanism, not a proven historical cause. Explicit lifecycle qualification is the next gate; native speedup and publication novelty remain unestablished.')]
    nb=nbformat.v4.new_notebook(cells=cells,metadata={'language_info':{'name':'python','version':'3.11'},'execution_mode':'sequential exec in fresh namespace; no notebook kernel'})
    namespace={'__name__':'notebook_companion'};count=0
    for cell in cells:
        if cell.cell_type!='code':continue
        count+=1;out=io.StringIO()
        with contextlib.redirect_stdout(out):exec(compile(cell.source,'cost-companion-cell-'+str(count),'exec'),namespace)
        cell.execution_count=count;cell.outputs=[nbformat.v4.new_output('stream',name='stdout',text=out.getvalue())]
        print(out.getvalue())
    nbformat.validate(nb)
    with (HERE/'DIAGNOSTIC.ipynb').open('x',encoding='utf8') as f:nbformat.write(nb,f)
    stored=nbformat.read(HERE/'DIAGNOSTIC.ipynb',as_version=4);nbformat.validate(stored)
    assert [x.outputs for x in stored.cells if x.cell_type=='code']==[x.outputs for x in cells if x.cell_type=='code']
    with (HERE/'NOTEBOOK_CHECK.json').open('x') as f:json.dump(dict(status='PASS_FORMAT_AND_SEQUENTIAL_CODE_EXECUTION',code_cells=count,kernel_used=False,viewer_visual_inspection=False,plain_text_outputs_reloaded=True),f,indent=2)
if __name__=='__main__':main()
