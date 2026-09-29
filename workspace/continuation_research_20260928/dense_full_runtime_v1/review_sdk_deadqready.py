"""Local-only independent exact-delta review of an ABI28 dead-Q_READY prune.

No import of candidate generators, compiler, SDK, simulator, solver, or network.
Proves source-level unreachability in valid executions, not behavior under memory
corruption, actual compiler elimination, image fit, runtime or numerical success.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PARENT=ROOT/'continuation_research_20260928/sdk_resident_candidate_v1/candidate-v1'
PARENT_MANIFEST_SHA='6bc46cbec27541c57c5d9f1e0293b33065a55c26caa2a7ac5b0901db30c9bc74'
BRANCH='''    if (wrapper_phase == Q_READY) {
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


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    need(path.is_file() and not path.is_symlink(),'Regular file '+str(path))
    before=path.stat();raw=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable file')
    return raw


def inventory(root):
    need(root.is_dir() and not root.is_symlink(),'Regular source directory')
    result={}
    for p in root.rglob('*'):
        need(not p.is_symlink(),'No source link')
        if p.is_file():result[p.relative_to(root).as_posix()]=identity(read(p))
    return result


def masked(source):
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:[^"\\]|\\.)*"',lambda m:' '*len(m[0]),source,flags=re.S)


def function(source,name):
    text=masked(source);matches=list(re.finditer(r'\bfn\s+'+name+r'\s*\(',text))
    need(len(matches)==1,'Unique function '+name);start=matches[0].start();opening=text.index('{',start)
    i=opening+1;depth=1
    while depth:
        need(i<len(text),'Complete function body');depth+=(text[i]=='{')-(text[i]=='}');i+=1
    return source[start:i]


def reachability(source):
    text=masked(source)
    need(len(re.findall(r'\bvar\s+wrapper_phase\s*:\s*u32\s*=\s*IDLE\s*;',text))==1,'Unique private initialized phase')
    need(not re.search(r'&\s*wrapper_phase\b',text),'No phase address escape')
    need(not re.search(r'@export_\w+\([^;]*\bwrapper_phase\b',text),'No exported phase')
    write_pattern=r'\bwrapper_phase(?:\s*:\s*u32)?\s*(?:=(?!=)|\+=|-=|\*=|/=|\|=|&=|\^=|\+\+|--)'
    allwrites=list(re.finditer(write_pattern,text))
    fixedwrites=list(re.finditer(r'\bwrapper_phase(?:\s*:\s*u32)?\s*=(?!=)\s*([A-Z_]+)\s*;',text))
    need([m.start() for m in allwrites]==[m.start() for m in fixedwrites],'Every phase write is an enumerated constant assignment')
    names=sorted(set(m[1] for m in fixedwrites));constants={}
    for name in names+['Q_READY']:
        matches=re.findall(r'\bconst\s+'+name+r'\s*:\s*u32\s*=\s*(\d+)\s*;',text)
        need(len(matches)==1,'Unique integer phase constant '+name);constants[name]=int(matches[0])
    need(constants['Q_READY']==8 and 8 not in [constants[n] for n in names],'Q_READY cannot be assigned or initialized')
    need(set(names)=={'READY','DONE','IDLE','BODY','TRANSPOSE_INIT','TRANSPOSE_PAYLOAD','TRANSPOSE_BARRIER','BRIDGE_BOOT','BRIDGE_SETUP'},'Closed reachable phase state set')
    # Export pointer/status words are separate storage; no call passes private
    # phase by value as an output lvalue, and fixed pinned code has no aliases.
    return dict(initial_state='IDLE',written_states=names,state_values={n:constants[n] for n in names},
                assignments_including_initialization=len(fixedwrites),excluded_state='Q_READY',excluded_value=8,
                phase_has_no_address_or_export_escape=True,source_valid_execution_only=True)


def review(candidate,candidate_sha):
    parent_raw=read(PARENT/'manifest.json');need(identity(parent_raw)['sha256']==PARENT_MANIFEST_SHA,'Frozen original ABI28 manifest')
    raw=read(candidate/'manifest.json');need(identity(raw)['sha256']==candidate_sha,'Explicit prospective candidate manifest')
    parent=json.loads(parent_raw);manifest=json.loads(raw)
    before_inventory=inventory(PARENT/'source');after_inventory=inventory(candidate/'source')
    need(before_inventory==parent['sources'] and after_inventory==manifest['sources'],'Both complete source inventories bound')
    need(set(before_inventory)==set(after_inventory) and len(before_inventory)==1009,'Same1009 source file names')
    changed=[n for n in before_inventory if before_inventory[n]!=after_inventory[n]]
    need(changed==['kernel.csl'],'Only kernel.csl changed')
    before=read(PARENT/'source/kernel.csl');after=read(candidate/'source/kernel.csl')
    branch=BRANCH.encode()
    if b'\r\n' in before:branch=branch.replace(b'\n',b'\r\n')
    need(before.count(branch)==1,'Unique exact dead branch')
    need(before.replace(branch,b'',1)==after,'Entire byte delta is exactly one dead branch deletion')
    a,b=before.decode('utf8'),after.decode('utf8');proof_before,proof_after=reachability(a),reachability(b)
    need(proof_before['assignments_including_initialization']==proof_after['assignments_including_initialization']+1,'Only deleted dead BODY assignment')
    need(len(re.findall(r'\bspmv_mod\.begin_carry\s*\(',masked(a)))==1 and not re.search(r'\bspmv_mod\.begin_carry\s*\(',masked(b)),
         'Only kernel entry into ordered carry removed')
    pilot_names=re.findall(r'\bfn\s+(pilot_\w+)\s*\(',masked(a))
    need(len(pilot_names)==24 and all(function(a,n)==function(b,n) for n in pilot_names),'All24 numerical/controller functions byte-identical')
    for name in ('native_q_ready','native_complete','start_operator','start','before_root_broadcast'):
        need(function(a,name)==function(b,name),'Unchanged reachable or error callback '+name)
    callback=function(b,'native_q_ready')
    need('bridge_status[19] += 1; record_wrapper_error();' in callback and
         'if (active and wrapper_phase == BODY) { finish_body(); }' in callback,'Unexpected Q_READY callback still fails closed')
    need('spmv_mod.start_h(&x_tx_buf, &y_local_buf, epoch_config[0], 0);' in b,'Native physical mode0 unchanged')
    # Direct retained source observations avoid trusting any new manifest claim.
    for token in ('PILOT_MAX_UPDATES: u32 = 200','PILOT_MAX_H: u32 = 400','PILOT_ONLINE_TOL: f32 = 5.0e-7',
                  'PILOT_NEUTRAL_TOL: f32 = 0.000000059604644775390625','pilot_q[j] = 0.0;','pilot_status[23] = 28;',
                  'pilot_status[5] % 16 == 0','pilot_div(total, 3000.0)'):
        need(token in b,'Fixed cold numerical contract '+token)
    need('wrapper_phase = Q_READY;' not in b,'No newly reachable state')
    # Mutation tests check the proof itself, without a solver/compiler.
    bad=b.replace('wrapper_phase = READY;','wrapper_phase = Q_READY;',1)
    try:reachability(bad)
    except ValueError:pass
    else:raise ValueError('ReachableQ_READY mutation accepted')
    bad=b.replace('wrapper_phase = READY;','wrapper_phase += READY;',1)
    try:reachability(bad)
    except ValueError:pass
    else:raise ValueError('Arithmetic phase mutation accepted')
    bad=b+'\nvar escaped: *u32 = &wrapper_phase;\n'
    try:reachability(bad)
    except ValueError:pass
    else:raise ValueError('Phase alias mutation accepted')
    need(read(candidate/'manifest.json')==raw and read(PARENT/'manifest.json')==parent_raw,'Stable manifests across review')
    return dict(status='PASS_INDEPENDENT_ABI28_DEAD_Q_READY_SOURCE_ONLY_REVIEW',candidate_manifest=identity(raw),
                parent_manifest=identity(parent_raw),source_files=1009,unchanged_source_files=1008,changed_files=changed,
                removed_kernel_bytes=len(branch),parent_reachability=proof_before,candidate_reachability=proof_after,
                numerical_controller_functions_unchanged=24,native_module_matrix_transport_layout_exports_unchanged=True,
                physical_mode=0,ABI=28,source_only_compile_GO=True,runtime_admitted=False,
                compiled_fit_proven=False,compiler_elimination_proven=False,numerical_or_performance_gain_claimed=False,
                publication_novelty_claimed=False,negative_tests=['reachable_Q_READY','arithmetic_phase_write','phase_address_escape'],
                script_sha256=identity(read(Path(__file__)))['sha256'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--candidate-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();need(not args.output.exists(),'Fresh review result')
    value=review(args.candidate,args.candidate_sha256)
    with args.output.open('x',encoding='utf8') as out:json.dump(value,out,indent=2,allow_nan=False)
    print(json.dumps(value))
