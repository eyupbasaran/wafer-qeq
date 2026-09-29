"""Source-only one-keyword pilot_inspect ablation; no remote/compiler/runtime.

The selected 40x25 stub grid must never execute. Preserved source manifests
remain lineage evidence; this outer manifest describes the changed kernel.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RESIDENT = HERE.parent
WORKSPACE = HERE.parents[2]
PAIRED = RESIDENT/'memory_probe_v1/paired-v1/retrieved'
FULL_KERNEL = RESIDENT/'candidate-v1/source/kernel.csl'
FRAGMENT = RESIDENT/'pilot_math.csl'
DEFAULT_OUTPUT = HERE/'candidate-v1'
RECEIPT_SHA = '9ff9a02d7007c90b7c6e46eb6741e85f6fd480ee1e61461531f9a496a5f4d05c'
SELECTION_SHA = '39f4a07293bdf2df0d5e0208a204ac09a27708eba751005e71de2c4d854d2bd6'
KERNEL_SHA = 'dcdb969c41d1a81ca30e58a798399feede682db2f41b35f3f9df9ca2d876b278'
FRAGMENT_SHA = '9c9730ae64f6921f2135f24d664327bf3d0d5ca661e5eb7537c6659382ed508c'
OLD = b'\nfn pilot_inspect(value: f32) f32 {'
NEW = b'\nnoinline fn pilot_inspect(value: f32) f32 {'
SELECTED = [0,41,519,999]
HELPERS = {
    'make_kernel':('protocol_draft/make_kernel.py','67a43136847a455360cbf4049c57e2b9650c5f641f7512978e4f5bb74318bab7'),
    'prepare_source':('protocol_draft/prepare_source.py','2225766f5f95d90c36a102ac25232006a6f2c6d0ce8afd86603b54579d0a045b'),
    'capture_audit':('memory_review/capture_audit.py','92464fb5ffdde85b86b86df0ccc6caf8e1710b5323dd47b4d712da361c8fcf39'),
    'native_reduce_model':('math_review/native_reduce_model.py','d4fc6efc1b4285a9bca766e1f5dc5ea22f279a8565d3f6e74793a880ebfcb05b'),
}


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(path,sha):
    path=Path(path)
    need(path.is_file() and not path.is_symlink(),'Regular pinned file: '+str(path))
    raw=path.read_bytes()
    need(identity(raw)['sha256']==sha,'Pinned SHA mismatch: '+str(path))
    return raw


def module(name,path,sha):
    pinned(path,sha)
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value
    spec.loader.exec_module(value)
    return value


def helpers():
    # These are existing checks, not altered copies or weakened monkeypatches.
    return {name:module(name,RESIDENT/path,sha) for name,(path,sha) in HELPERS.items()}


def outline(raw,expected_sha):
    need(identity(raw)['sha256']==expected_sha,'Original source SHA')
    need(raw.count(b'noinline fn ')==0,'No pre-existing noinline functions')
    need(raw.count(OLD)==1 and NEW not in raw,'Exactly one original pilot_inspect definition')
    changed=raw.replace(OLD,NEW,1)
    need(changed.count(NEW)==1 and changed.replace(NEW,OLD,1)==raw,'Reverse keyword restores exact original bytes')
    need(len(changed)==len(raw)+9,'Exactly nine inserted keyword bytes')
    return changed


def reverse(raw):
    need(raw.count(b'noinline fn ')==1,'Exactly one outlined helper overall')
    need(raw.count(NEW)==1 and OLD not in raw,'Exactly one outlined definition')
    restored=raw.replace(NEW,OLD,1)
    need(identity(restored)['sha256']==KERNEL_SHA,'Reversed kernel SHA')
    return restored


def lineage(paired=PAIRED):
    paired=Path(paired)
    receipt_raw=pinned(paired/'retrieval-manifest.json',RECEIPT_SHA)
    receipt=json.loads(receipt_raw)
    selection_raw=pinned(paired/'pilot/selection.json',SELECTION_SHA)
    need(identity(selection_raw)==receipt['files']['pilot/selection.json'],'Selection bound to paired receipt')
    selection=json.loads(selection_raw)
    need(selection['status']=='PASS_LOCAL_SELECTED_TILE_SOURCE_TRANSFORMATION'
         and selection['selection']['selected_owners']==SELECTED,'Exact selected pilot lineage')
    prefix='pilot/source/'
    pins={n[len(prefix):]:v for n,v in receipt['files'].items() if n.startswith(prefix)}
    need(pins==selection['output_files'] and len(pins)==1010,'Paired receipt/selection exact 1010-file source inventory')
    root=paired/'pilot/source'
    actual={}
    for p in root.rglob('*'):
        need(not p.is_symlink(),'No source links')
        if p.is_file():actual[p.relative_to(root).as_posix()]=p
    need(set(actual)==set(pins),'Closed preserved source tree')
    data={}
    for name,pin in pins.items():
        rel=PurePosixPath(name)
        need(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name and ':' not in name,'Safe source path')
        data[name]=actual[name].read_bytes()
        need(identity(data[name])==pin,'Preserved source bytes: '+name)
    need(identity(data['kernel.csl'])['sha256']==KERNEL_SHA,'Preserved selected pilot kernel')
    return data,selection,receipt_raw,selection_raw


def validate_variant(data,new_kernel,old_fragment,new_fragment,checks):
    need(reverse(new_kernel)==data['kernel.csl'],'Byte-exact kernel reversal')
    ps,mk=checks['prepare_source'],checks['make_kernel']
    original_base=(ps.BASE/'source/kernel.csl').read_bytes()
    original_rebuilt,_=mk.transform(original_base,old_fragment)
    rebuilt,_=mk.transform(original_base,new_fragment)
    need(original_rebuilt==data['kernel.csl'] and rebuilt==new_kernel,'Unchanged exact kernel transformer reproduces both variants')
    ps.validate_fragment_abi(new_fragment)
    abi=checks['capture_audit'].audit_source_abi(new_kernel.decode('utf8'),data['hypersparse_spmv/pe.csl'].decode('utf8'))
    for name,sha in mk.UNCHANGED_MODULES.items():need(identity(data[name])['sha256']==sha,'Preserved protocol/native module '+name)
    # The same selected-layout parser verifies all original 1000 assignments.
    sel=module('outline_parent_selection',PAIRED/'provenance/selection.py',
               '3525b4794f1d80591e206d2e0287b4959b0d7842bc9788cb072328372071ac4a')
    layout=sel.parse_layout(data['layout.csl'],1000,('kernel.csl','stub.csl'))
    need(sorted(b['owner'] for b in layout['blocks'] if b['kernel']=='kernel.csl')==SELECTED,'Four selected full kernels')
    need(sum(b['kernel']=='stub.csl' for b in layout['blocks'])==996,'All 996 stubs preserved')
    stub,stub_report=sel.make_stub(data['layout.csl'],new_kernel)
    need(stub==data['stub.csl'],'Existing stub generation unchanged by keyword')
    # The reduction model pins a full executable layout. The selected grid is
    # deliberately non-executable, so authenticate the exact selection relation
    # instead of substituting its hash into that existing model's pin set.
    native=checks['native_reduce_model']
    native_pins=native.authenticate_sources(RESIDENT/'candidate-v1/source')
    full_layout=(RESIDENT/'candidate-v1/source/layout.csl').read_bytes()
    selected_layout,_=sel.select_layout(full_layout)
    need(selected_layout==data['layout.csl'],'Exact full-model layout to selected-grid relation')
    for name,sha in native.SOURCE_PINS.items():
        if name!='layout.csl':need(identity(data[name])['sha256']==sha,'Variant native reduction module exact: '+name)
    return dict(abi=abi,unchanged_transformer_reproduces_variant=True,
                selected_layout_assignments=1000,full_kernel_owners=SELECTED,stub_assignments=996,
                native_module_pins=native_pins,full_layout_to_selected_layout_exact=True,
                reduction_model_scope='Original full-layout source pins and variant native modules authenticated; selected stub grid must never execute',
                test_scope='Existing transformer, ABI and selected-layout checks; no CSL compiler or runtime')


def generate(output=DEFAULT_OUTPUT,paired=PAIRED):
    output=Path(output)
    need(not output.exists() and not output.is_symlink(),'Fresh output required; no overwrite')
    data,selection,receipt_raw,selection_raw=lineage(paired)
    old_fragment=pinned(FRAGMENT,FRAGMENT_SHA)
    full_kernel=pinned(FULL_KERNEL,KERNEL_SHA)
    need(full_kernel==data['kernel.csl'],'Full pilot and selected pilot kernel identical before ablation')
    new_kernel=outline(data['kernel.csl'],KERNEL_SHA)
    new_fragment=outline(old_fragment,FRAGMENT_SHA)
    checks=helpers()
    audits=validate_variant(data,new_kernel,old_fragment,new_fragment,checks)
    output.mkdir(parents=True,exist_ok=False)
    source_files={}
    for name,raw in data.items():
        if name=='kernel.csl':raw=new_kernel
        target=output/'source'/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as handle:handle.write(raw)
        source_files[name]=identity(raw)
    provenance={'paired-retrieval-manifest.json':receipt_raw,'parent-selection.json':selection_raw,
                'parent-kernel.csl':full_kernel,'parent-pilot_math.csl':old_fragment}
    (output/'provenance').mkdir(exist_ok=False)
    for name,raw in provenance.items():
        with (output/'provenance'/name).open('xb') as handle:handle.write(raw)
    with (output/'pilot_math.csl').open('xb') as handle:handle.write(new_fragment)
    need(all(identity((output/'source'/n).read_bytes())==pin for n,pin in source_files.items()),'Fresh source rehash')
    old_files={n:identity(v) for n,v in data.items()}
    need([n for n in source_files if source_files[n]!=old_files[n]]==['kernel.csl'],'Only kernel changed')
    # Detect concurrent edits to preserved evidence; never repair or overwrite it.
    after,_,_,_=lineage(paired)
    need(after==data,'Preserved parent source unchanged throughout generation')
    assertions=dict(only_kernel_changed=True,reverse_keyword_restores_parent=True,kernel_restored_byte_identical=True,
        layout_and_stubs_unchanged=True,all_1000_matrix_modules_unchanged=True,selected_owners_unchanged=True,
        abi_unchanged=True,protocol_hooks_unchanged=True)
    result=dict(schema='resident-pcg-outline-inspect-source-v1',status='PASS_SOURCE_ONLY_ONE_KEYWORD_ABLATION_NOT_COMPILED',
        source_files=source_files,parent_source_files=old_files,assertions=assertions,
        parent_kernel=identity(full_kernel),output_kernel=identity(new_kernel),
        parent_fragment=identity(old_fragment),output_fragment=identity(new_fragment),
        lineage=dict(paired_receipt=identity(receipt_raw),selection_manifest=identity(selection_raw),full_pilot_kernel=identity(full_kernel)),
        selected_owners=SELECTED,width=40,height=25,assignments=1000,stub_assignments=996,
        change=dict(file='kernel.csl',function='pilot_inspect',old=OLD.decode().strip(),new=NEW.decode().strip(),inserted_bytes=9),
        source_manifest_scope='source/source-manifest.json is preserved parent lineage; this outer manifest describes the variant',
        source_audits=audits,native_module_pins=audits['native_module_pins'],
        compiler_invocations=0,runtime_sessions=0,network_connections=0,compiled_fit_proven=False,
        full_grid_fit_proven=False,numerical_correctness_proven=False,stub_grid_must_never_run=True)
    with (output/'manifest.json').open('x',encoding='utf8') as handle:json.dump(result,handle,indent=2)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=DEFAULT_OUTPUT)
    args=parser.parse_args()
    result=generate(args.output)
    print(json.dumps({k:result[k] for k in ('status','parent_kernel','output_kernel','output_fragment','assertions')},indent=2))
