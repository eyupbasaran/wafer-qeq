"""Three reversible noinline prefixes; selected stub grid must never run."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
RESIDENT = WORKSPACE/'continuation_research_20260914/resident_pcg_v1'
OLD_GENERATOR = RESIDENT/'outline_inspect_v1/generation.py'
OLD_SHA = '380c0a9830776566300cac9e854e7643cf26d7ae9ac89efedd4e7f0c19aa4170'
FUNCTIONS = ('pilot_inspect', 'pilot_sum', 'pilot_dot')
KERNEL_SHA = 'dcdb969c41d1a81ca30e58a798399feede682db2f41b35f3f9df9ca2d876b278'
FRAGMENT_SHA = '9c9730ae64f6921f2135f24d664327bf3d0d5ca661e5eb7537c6659382ed508c'

def need(ok, message):
    if not ok: raise ValueError(message)

def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

def parent_module():
    need(identity(OLD_GENERATOR.read_bytes())['sha256']==OLD_SHA, 'Pinned unchanged parent generator')
    spec=importlib.util.spec_from_file_location('preserved_inspect_generation', OLD_GENERATOR)
    value=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value

def transform(raw, expected_sha):
    need(identity(raw)['sha256']==expected_sha, 'Exact original bytes')
    need(b'noinline fn ' not in raw, 'Original contains no noinline flags')
    changed=raw
    for name in FUNCTIONS:
        before=('\nfn '+name+'(').encode()
        after=('\nnoinline fn '+name+'(').encode()
        need(changed.count(before)==1, 'One function definition '+name)
        changed=changed.replace(before, after, 1)
    need(len(changed)==len(raw)+27, 'Exactly three nine-byte insertions')
    need(reverse(changed, expected_sha)==raw, 'Exact reversible source edit')
    return changed

def reverse(raw, expected_sha=KERNEL_SHA):
    need(raw.count(b'noinline fn ')==3, 'Exactly three outlined functions')
    restored=raw
    for name in FUNCTIONS:
        after=('\nnoinline fn '+name+'(').encode()
        before=('\nfn '+name+'(').encode()
        need(restored.count(after)==1, 'Exact outlined function '+name)
        restored=restored.replace(after, before, 1)
    need(identity(restored)['sha256']==expected_sha, 'Reverse restores pinned original')
    return restored

def generate(output):
    output=Path(output)
    need(not output.exists() and not output.is_symlink(), 'Fresh output required')
    g=parent_module()
    data, selection, receipt_raw, selection_raw=g.lineage()
    old_fragment=g.pinned(g.FRAGMENT, FRAGMENT_SHA)
    old_kernel=g.pinned(g.FULL_KERNEL, KERNEL_SHA)
    need(old_kernel==data['kernel.csl'], 'Original selected and full kernels identical')
    new_kernel=transform(old_kernel, KERNEL_SHA)
    new_fragment=transform(old_fragment, FRAGMENT_SHA)
    checks=g.helpers()
    ps, mk=checks['prepare_source'], checks['make_kernel']
    original_base=(ps.BASE/'source/kernel.csl').read_bytes()
    rebuilt, _=mk.transform(original_base, new_fragment)
    need(rebuilt==new_kernel, 'Unchanged transformer exactly reproduces new kernel')
    ps.validate_fragment_abi(new_fragment)
    abi=checks['capture_audit'].audit_source_abi(new_kernel.decode(), data['hypersparse_spmv/pe.csl'].decode())
    for name, sha in mk.UNCHANGED_MODULES.items():
        need(identity(data[name])['sha256']==sha, 'Native module unchanged '+name)
    # Reuse the qualified layout/lineage checks on their exact supported
    # inspect-only input, then prove the new input differs only in two vector-helper flags.
    inspected=g.outline(old_kernel, KERNEL_SHA)
    inspected_fragment=g.outline(old_fragment, FRAGMENT_SHA)
    parent_audit=g.validate_variant(data, inspected, old_fragment, inspected_fragment, checks)
    leaf_restored=new_kernel
    for name in ('pilot_sum', 'pilot_dot'):
        leaf_restored=leaf_restored.replace(('\nnoinline fn '+name+'(').encode(), ('\nfn '+name+'(').encode(), 1)
    need(leaf_restored==inspected, 'New candidate differs from measured inspect candidate only at two vector-helper boundaries')
    need(abi==parent_audit['abi'], 'Unchanged actual-source ABI')
    assertions={name:True for name in ('only_kernel_changed','reverse_keyword_restores_parent',
        'kernel_restored_byte_identical','layout_and_stubs_unchanged','all_1000_matrix_modules_unchanged',
        'selected_owners_unchanged','abi_unchanged','protocol_hooks_unchanged')}
    source_files={n:identity(new_kernel if n=='kernel.csl' else raw) for n,raw in data.items()}
    result=dict(schema='resident-pcg-vector-outline-source-v1',
        status='PASS_SOURCE_ONLY_THREE_KEYWORD_ABLATION_NOT_COMPILED',
        source_files=source_files,parent_source_files={n:identity(v) for n,v in data.items()},
        assertions=assertions,parent_kernel=identity(old_kernel),output_kernel=identity(new_kernel),
        parent_fragment=identity(old_fragment),output_fragment=identity(new_fragment),
        lineage=dict(paired_receipt=identity(receipt_raw),selection_manifest=identity(selection_raw)),
        selected_owners=[0,41,519,999],width=40,height=25,assignments=1000,stub_assignments=996,
        change=dict(functions=list(FUNCTIONS),inserted_bytes=27,relative_to_inspect_only_added=['pilot_sum','pilot_dot']),
        source_audits=dict(abi=abi,unchanged_transformer_reproduces_variant=True,
            parent_selection_checks=parent_audit,leaf_reversal_restores_measured_inspect_source=True),
        source_manifest_scope='source/source-manifest.json is preserved parent lineage; outer manifest describes this candidate',
        compiler_invocations=0,runtime_sessions=0,network_connections=0,
        compiled_fit_proven=False,full_grid_fit_proven=False,numerical_correctness_proven=False,
        compiled_abi_and_dynamic_stack_proven=False,stub_grid_must_never_run=True)
    output.mkdir(parents=True,exist_ok=False)
    for name, raw in data.items():
        p=output/'source'/name; p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(new_kernel if name=='kernel.csl' else raw)
    for name, raw in [('pilot_math.csl',new_fragment), ('manifest.json',json.dumps(result,indent=2).encode())]:
        with (output/name).open('xb') as f:f.write(raw)
    provenance=output/'provenance'; provenance.mkdir(exist_ok=False)
    for name,raw in [('paired-retrieval-manifest.json',receipt_raw),('parent-selection.json',selection_raw),
                     ('parent-kernel.csl',old_kernel),('parent-pilot_math.csl',old_fragment)]:
        with (provenance/name).open('xb') as f:f.write(raw)
    need({p.relative_to(output/'source').as_posix():identity(p.read_bytes()) for p in (output/'source').rglob('*') if p.is_file()}==source_files, 'Closed written source inventory')
    need(g.lineage()[0]==data, 'All preserved evidence unchanged')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE/'candidate-v1')
    args=parser.parse_args()
    result=generate(args.output)
    print(json.dumps({k:result[k] for k in ('status','output_kernel','output_fragment','change','assertions')},indent=2))

