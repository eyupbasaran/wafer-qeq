"""One local ABI28 source-only deletion; never compiles or executes science."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'continuation_research_20260928/sdk_resident_candidate_v1/candidate-v1'
BASE_SHA = '6bc46cbec27541c57c5d9f1e0293b33065a55c26caa2a7ac5b0901db30c9bc74'
KERNEL_SHA = '07573804ab77d3d51d2ae7b508306bf04b540aaa197e1ae219636b17f980d243'
BLOCK = '''    if (wrapper_phase == Q_READY) {
        for (@range(u16, 3)) |j| { q_ready_result[j] = collective[j]; }
        if (collective[0] != @as(f32, P) or
            collective[1] != @as(f32, P * epoch_config[0]) or collective[2] != 0.0) {
            record_wrapper_error(); finish_body(); return;
        }
        wrapper_phase = BODY;
        wrapper_status[2] = wrapper_phase;
        spmv_mod.begin_carry();
        return;
    }
'''


def need(ok, message):
    if not ok: raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def lexical(code):
    # The source has no nested block comments. Keep newlines for line numbers.
    def blank(m): return ''.join('\n' if c=='\n' else ' ' for c in m.group())
    return re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"', blank, code, flags=re.S)


def phase_proof(code):
    clean = lexical(code)
    constants = {n:int(v) for n,v in re.findall(r'\bconst\s+(\w+)\s*:\s*u32\s*=\s*(\d+)\s*;',clean)}
    need(constants.get('Q_READY') == 8, 'Expected rejected phase8')
    refs=[]; assignments=[]; declarations=[]
    for m in re.finditer(r'\bwrapper_phase\b',clean):
        before=clean[:m.start()].rstrip();after=clean[m.end():]
        line=clean.count('\n',0,m.start())+1
        if after.lstrip().startswith(':'):
            d=re.match(r'\s*:\s*u32\s*=\s*(\w+)\s*;',after)
            need(d is not None and before.endswith('var'), 'Single scalar declaration')
            declarations.append(d.group(1));kind='initializer';value=d.group(1)
        elif re.match(r'\s*=(?!=)',after):
            d=re.match(r'\s*=\s*(\w+)\s*;',after)
            need(d is not None,'Literal named-state assignment only')
            value=d.group(1);kind='assignment';assignments.append(value)
        elif re.match(r'\s*(?:==|!=)\s*[A-Z_]+\b',after):
            kind='comparison';value=None
        elif re.match(r'\s*;',after) and before.endswith('='):
            kind='by-value read';value=None
        else:
            raise ValueError('Unreviewed alias/export/mutation/reference at line '+str(line))
        refs.append(dict(line=line,kind=kind,value=value))
    need(declarations==['IDLE'],'Exact scalar initial state')
    names=declarations+assignments
    need(names and all(n in constants for n in names),'All assigned states are integer constants')
    values=sorted({constants[n] for n in names})
    need(8 not in values,'Phase8 unreachable by every source assignment')
    need('wrapper_phase' not in re.findall(r'@export_symbol\([^;]+;',code),'No direct phase export')
    return dict(initial='IDLE',initial_value=constants['IDLE'],assigned_values=values,
                assigned_names=sorted(set(names)),references=refs,
                no_address_taken_or_pointer_alias=True,no_external_phase_export=True,
                proof_scope='Source-level valid execution with normal compiler semantics and no memory corruption; not a machine-code or runtime proof.')


def read_base():
    raw=(BASE/'manifest.json').read_bytes();need(ident(raw)['sha256']==BASE_SHA,'Pinned parent manifest')
    manifest=json.loads(raw); files={}
    actual={p.relative_to(BASE/'source').as_posix() for p in (BASE/'source').rglob('*') if p.is_file()}
    need(actual==set(manifest['sources']) and len(actual)==1009,'Closed1009 parent source files')
    for name,item in manifest['sources'].items():
        p=BASE/'source'/name;need(not p.is_symlink(),'No source symlinks')
        data=p.read_bytes();need(ident(data)==item,'Parent identity '+name);files[name]=data
    need(ident(files['kernel.csl'])['sha256']==KERNEL_SHA,'Pinned parent kernel')
    return manifest,files


def transform(raw):
    code=raw.decode('utf-8');need(code.count(BLOCK)==1,'Exact unique stale block')
    before=phase_proof(code);new=code.replace(BLOCK,'',1);after=phase_proof(new)
    need('spmv_mod.begin_carry();' not in new,'No ordered carry entry in kernel')
    need(before['assigned_values']==after['assigned_values'],'State set unchanged')
    # All full-controller functions, arithmetic, guards, exports, matrices,
    # scalar thresholds and native code lie outside the deleted block.
    return new.encode('utf-8'),dict(before=before,after=after)


def prepare(out):
    need(not out.exists(),'Exclusive fresh candidate')
    manifest,files=read_base();old=files['kernel.csl'];new,proof=transform(old)
    for name,raw in files.items():
        if name!='kernel.csl':
            need('wrapper_phase' not in lexical(raw.decode('utf-8')),'Kernel-local phase symbol only '+name)
    files['kernel.csl']=new
    result=dict(manifest)
    result['schema']='sdk-resident-cold-qeq-dead-qready-compile-only-source-v1'
    result['sources']={n:ident(v) for n,v in sorted(files.items())}
    result['pruning_parent_manifest']=dict(path=BASE.relative_to(ROOT).as_posix()+'/manifest.json',
                                          sha256=BASE_SHA)
    result['source_edit']={'only_file':'kernel.csl','operation':'delete unreachable Q_READY branch in barrier_done',
                          'deleted_bytes':len(old)-len(new),'other_source_files_identical':1008,
                          'ABI_changed':False,'input_or_operator_changed':False,
                          'correctness_or_measurement_contract_changed':False}
    result['source_reachability_proof']=proof
    result['derivation_tool']=ident(Path(__file__).read_bytes())
    result['compiled_fit']=False;result['runtime_qualified']=False;result['publication_claim']=False
    # No host fixture/reference/expected-output files enter this source tree.
    out.mkdir()
    for name,data in files.items():
        p=out/'source'/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)
    diff=''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
                                    fromfile='frozen-ABI28/source/kernel.csl',tofile='pruned-ABI28/source/kernel.csl'))
    with (out/'kernel.diff').open('x',newline='\n') as f:f.write(diff)
    with (out/'manifest.json').open('x',newline='\n') as f:json.dump(result,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')
    print(json.dumps(dict(path=str(out),manifest=ident((out/'manifest.json').read_bytes()),
                          kernel=ident(new),changed_source_files=['kernel.csl'],source_files=len(files),
                          compiler_invocations=0,runtime_sessions=0),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=HERE/'candidate-v1')
    prepare(parser.parse_args().output)
