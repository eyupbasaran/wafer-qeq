"""Create a review companion and execute its pure-Python cells in order.

No Jupyter kernel is installed in the working Python environment. The cells use
only stdlib, and are executed with compile/exec in a shared fresh namespace.
Their actual stdout and execution counts are saved in a schema-validated ipynb.
"""
from pathlib import Path
import contextlib
import hashlib
import io
import json
import nbformat

HERE=Path(__file__).resolve().parent

def main():
    output=HERE/'notebook-v1'; output.mkdir()
    md=nbformat.v4.new_markdown_cell; code=nbformat.v4.new_code_cell
    cells=[
      md('''# Water3000: resident-memory feasibility

## tl;dr

Three rows per PE is the first prototype candidate. Six rows leaves a smaller
implementation budget; twelve rows is rejected in several declared storage
contracts. No proposed halo backend has been compiled or certified to fit.
The unchanged CHO105 backend cannot accept water3000 and uses full-vector gathers.

This is a local memory audit of one source-qualified starting frame, dated
9 September 2026. It contains no new solver, simulator or hardware result.'''),
      md('''## Context & Methods

Compare input ordering, atom-coordinate Morton and a standard strength-greedy
grouping at 3, 6 and 12 rows per owner. Count within each owner, then take the
maximum. Positive remaining bytes are an unqualified budget for implementation.

### Key Assumptions

FP32 values, u16 owned+halo indices and u32 CSR pointers, four-byte array
alignment; one owner-sized triangular factor. Seven paired solver arrays,
separate charge/eta/IDs and block scratch, owned+halo input staging, arrival
bitmap, send descriptors, declared 512-byte control arena and packet staging.
The table below uses cold starts and source-major tagged messages. Code,
library state, routing, linker gaps and stack remain unqualified. The optional
four-frame history and destination-batched alternatives are saved in the model.
The 512-byte arena is a design reservation, not measured runtime occupancy.'''),
      md('### 1. Locate and authenticate the evidence'),
      code('''from pathlib import Path
import hashlib, json
here = Path.cwd()
if not (here / "counts-v1/counts.json").is_file():
    here = here.parent
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
counts_path = here / "counts-v1/counts.json"
model_path = here / "model-v1/memory-model.json"
counts = json.loads(counts_path.read_bytes())
model = json.loads(model_path.read_bytes())
assert counts["status"] == "PASS_COUNTS_ONLY"
assert model["counts_sha256"] == digest(counts_path)
assert len(counts["records"]) == len(model["records"]) == 9
assert all(sum(p["total_nnz"] for p in r["per_owner"]) == 1259866 for r in counts["records"])
print("Nine exact-source configurations; 1,259,866 nonzeros per configuration.")
print("Source matrix SHA-256:", counts["inputs"]["matrix_sha256"])
print("Model SHA-256:", digest(model_path))'''),
      md('''## Data

One 3,000-atom periodic water starting frame, 1,000 O and 2,000 H. Source
qualification is in `water3000_source_qualification_20260909/v1/validation-v1`.
The permutations and complete input/output subscription lists are saved in
`counts-v1/*.npz`. Existing code/ELF observations are in `CODE_MEMORY_AUDIT.md`.
No molecular partition labels are inferred from atom order.'''),
      md('## Results\n\n### 2. Joint peak data and remaining implementation budget'),
      code('''print(f"{'Configuration':24s} {'PEs':>5s} {'Data B':>10s} {'Remaining B':>12s}")
for record in model["records"]:
    case = next(c for c in record["halo_contract_cases"]
        if c["communication"] == "source_major"
        and c["allocation"] == "owner_specialized" and not c["history"])
    assert max(p["data_bytes"] for p in case["owners"]) == case["maximum_data_bytes"]
    print(f"{record['name']:24s} {record['owner_count']:5d} "
          f"{case['maximum_data_bytes']:10,d} "
          f"{case['minimum_remaining_for_code_runtime_routes_stack_bytes']:12,d}")
print("Capacity: 49,152 bytes. Remaining bytes are NOT a compiled fit result.")'''),
      md('### 3. A simple uniform-capacity, destination-batched prototype'),
      code('''print(f"{'Configuration':24s} {'Data B':>10s} {'Remaining B':>12s}")
for record in model["records"]:
    if record["rows_per_owner"] != 3:
        continue
    case = next(c for c in record["halo_contract_cases"]
        if c["communication"] == "peer_major"
        and c["allocation"] == "uniform_global_capacities" and not c["history"])
    print(f"{record['name']:24s} {case['maximum_data_bytes']:10,d} "
          f"{case['minimum_remaining_for_code_runtime_routes_stack_bytes']:12,d}")
print("Historical CHO105 unroll2 maximum .text: 23,712 bytes.")
print("That is context, not a bound or prediction for the proposed new program.")'''),
      md('### 4. Current full-gather storage cannot be substituted for the halo model'),
      code('''print(f"{'Rows/PE':>7s} {'ELL+gather+trace B':>20s} {'Before code remaining B':>24s}")
for record in model["records"]:
    if record["ordering"] != "identity":
        continue
    c = record["current_backend"]
    print(f"{record['rows_per_owner']:7d} {c['partial_lower_bound_bytes']:20,d} "
          f"{c['remaining_after_partial_lower_bound_bytes']:24,d}")
print("This partial source-array inventory excludes other local arrays and all code.")
print("Current layout also explicitly fixes N=105; no water compile was attempted.")'''),
      md('### 5. Locality changes depend on the owner size'),
      code('''for record in counts["records"]:
    print(record["name"], "aggregate scalar halo inputs:", record["global"]["total_halo_inputs"])
print("At three rows, Morton has more aggregate halo inputs than input ordering.")
print("At six rows, the direction reverses. These counts do not select a fastest method.")'''),
      md('''## Takeaways

1. Start with a three-row, generic CSR/halo correctness prototype. Require a
   compiled code/data/resource audit before calling it feasible.
2. Preserve input order and Morton as controls alongside standard strength
   grouping. No graph-partition optimum or speed winner was established.
3. Count outbound descriptors, allocation padding and validation state; the
   earlier matrix+halo-only budget was incomplete.
4. A transport microtest must verify full FP32 payloads, exact reception,
   receive/send completion, queue/color compatibility and buffer liveness.
   A memory-only shell compile would not establish those properties.

Sources: [SDK memory appendix](https://cerebras-sdk-docs-140.netlify.app/csl/language/appendix),
[SDK message-passing API](https://cerebras-sdk-docs-140.netlify.app/csl/language/libraries_wse3).

Execution: these pure-Python cells were executed sequentially in a fresh shared
namespace by `make_notebook.py`, with actual stdout captured. `nbformat` validated
the resulting notebook. A native Jupyter kernel was not used or installed.''')
    ]
    book=nbformat.v4.new_notebook(cells=cells,metadata={'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},
        'language_info':{'name':'python','version':'3.11'},'execution_method':'sequential pure-Python compile/exec; no Jupyter kernel'})
    namespace={'__name__':'__notebook__'}
    index=0
    with contextlib.chdir(HERE):
        for cell in book.cells:
            if cell.cell_type!='code': continue
            index+=1; captured=io.StringIO()
            with contextlib.redirect_stdout(captured): exec(compile(cell.source,f'<notebook-cell-{index}>','exec'),namespace)
            cell.execution_count=index
            cell.outputs=[nbformat.v4.new_output('stream',name='stdout',text=captured.getvalue())]
    nbformat.validate(book)
    target=output/'Memory_Feasibility.ipynb'
    with target.open('x',encoding='utf8') as f: nbformat.write(book,f)
    result={'status':'ALL_PYTHON_CELLS_EXECUTED','cell_count':index,
            'native_jupyter_kernel_used':False,'nbformat_schema_valid':True,
            'notebook_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    with (output/'execution.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
