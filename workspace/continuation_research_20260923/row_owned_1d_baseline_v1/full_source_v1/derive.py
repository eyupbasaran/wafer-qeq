"""Separate full P2 solver source derivative; source review only, no compiler or runtime."""
import argparse
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'resident_source_v1'
PARENT_DERIVE_SHA='edb6ac606cc0fa4b312c0ad3f123fcae8717d0046e002d32faa4a8a3157fbaee'
PARENT_PREVIEW_SHA='5ca2b9228e21b4c1c48ceb72a02f5d91bde1e16bad18559218a613ddbfd0eb94'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=8*1024**2,'Regular bounded source')
    return path.read_bytes()

def parent():
    raw=read(PARENT/'derive.py');need(ident(raw)['sha256']==PARENT_DERIVE_SHA,'Preserved source-only three-H adapter')
    spec=importlib.util.spec_from_file_location('full_p2_1d_parent_source',PARENT/'derive.py')
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    preview=read(PARENT/'review-v1/manifest.json');need(ident(preview)['sha256']==PARENT_PREVIEW_SHA,'Preserved three-H review artifact')
    manifest=json.loads(preview)
    for name,pin in manifest['files'].items():need(ident(read(PARENT/'review-v1'/name))==pin,'Exact parent preview '+name)
    return p

def transform(p,sources,fragment):
    old=p.text(fragment);new=old;edits=[]
    def edit(before,after,count=1):
        nonlocal new
        new=p.replace(new,before,after,count);edits.append(dict(old=before,new=after,count=count))
    edit('// L3 full-row 1D three-H checkpoint/restart diagnostic, ABI version 4. Not a full solve.',
        '// L3 full-row 1D resident P2 solver, ABI version 5. One cold solve, at most 200 updates.')
    edit('// One external start; forced checkpoint after update1; at most three mode0 H calls.',
        '// One external start; period16/recursive/cap checkpoints; at most 400 mode0 H calls.')
    edit('const PILOT_MAX_H: u32 = 3;','const PILOT_MAX_H: u32 = 400;')
    edit('// reason: 1 probe not exercised (checkpoint accepted); 2 cap; 3 error; 4 zero-RHS failure; 5 probe complete.',
        '// reason: 1 online candidate (independent audit required); 2 cap; 3 error; 4 zero-RHS failure.')
    edit('var pilot_vectors = @zeros([12]u32); // checkpoint q[3], fresh r[3], restarted p[3], next Hp[3]',
        'var pilot_vectors = @zeros([12]u32); // terminal q[3], fresh r[3], last p[3], projected gradient[3]')
    edit('// Terminal probe: den,d,rho,Hq_mean1,checkpoint_eta,qsum,qL1,xi,Hq_mean2,prec_c,p_mean1,p_mean2',
        '// Scalars retain their last writes: den,d,rho,Hq_mean1,eta,qsum,qL1,xi,Hq_mean2,last_s9,last_s10,last_s11.')
    edit('var pilot_snapshots = @zeros([9]u32); // first Hp[3], pre-checkpoint-P2 q[3], raw checkpoint Hq[3]',
        'var pilot_snapshots = @zeros([9]u32); // first Hp[3], last q before checkpoint P2[3], last raw checkpoint Hq[3]')
    edit('        if (epoch == 3) { pilot_finish(5); return; }\n','')
    edit('total < 1.0 or total > 5.0','total < 1.0 or total > 4.0')
    edit('        if (pilot_status[5] == 1) { trigger |= 16; }',
        '        if (pilot_status[5] % 16 == 0) { trigger |= 1; }')
    edit('pilot_status[23] = 4;','pilot_status[23] = 5;')
    # Every FP operation and vector/scalar update is retained. Only stop policy, version and comments differ.
    kernel=p.text(sources['kernel.csl']);kernel=p.replace(kernel,old,new)
    kernel=p.replace(kernel,'// Resident ABI4 pilot: at most three full-row Neumaier mode0 products in one session.',
        '// Resident ABI5 full P2 solver: one cold session, at most 200 updates and 400 Neumaier H products.')
    kernel=p.replace(kernel,'// monotone epochs1..3, physicalmode0 only','// monotone epochs1..400, physicalmode0 only')
    kernel=p.replace(kernel,'run_config[0] > 3','run_config[0] > 400',2)
    kernel=p.replace(kernel,'operator_lifecycle[0] >= 3','operator_lifecycle[0] >= 400')
    output=dict(sources);output['kernel.csl']=kernel.encode()
    need({name for name in output if output[name]!=sources[name]}=={'kernel.csl'},'Only three-H kernel changes for full P2 source')
    need('pilot_finish(5)' not in kernel and 'trigger |= 16' not in kernel,'No diagnostic success or forced first checkpoint')
    need(kernel.count('sys_mod.unblock_cmd_stream();')==1 and kernel.count('timestamp.enable_tsc();')==1,'One cold start clock and terminal release')
    return output,new.encode(),edits

def derivation():
    p=parent();op,original,pilot,source,fragment,unchanged,_=p.derivation()
    need(source['kernel.csl']==read(PARENT/'review-v1/kernel.csl') and source['layout.csl']==read(PARENT/'review-v1/layout.csl'),
        'Parent preview exactly regenerates from preserved standalone sources')
    output,new_fragment,edits=transform(p,source,fragment)
    diff=''.join(difflib.unified_diff(p.text(source['kernel.csl']).splitlines(True),p.text(output['kernel.csl']).splitlines(True),
        fromfile='three-H-ABI4/kernel.csl',tofile='full-P2-ABI5/kernel.csl')).encode()
    return p,op,original,pilot,source,output,fragment,new_fragment,edits,diff

def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(raw)

def preview(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive full-solver source preview')
    p,op,original,pilot,parent_source,source,old_fragment,fragment,edits,diff=derivation()
    test=json.loads(read(HERE/'tests-v1/result.json'))
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Passed bounded full-source tests')
    files={'kernel.csl':source['kernel.csl'],'layout.csl':source['layout.csl'],'solver_math.csl':fragment,'changes-from-ABI4.diff':diff}
    full_diff=''.join(''.join(difflib.unified_diff(p.text(original[n]).splitlines(True),p.text(source[n]).splitlines(True),
        fromfile='standalone1d/source/'+n,tofile='full-P2-ABI5/source/'+n)) for n in ('kernel.csl','layout.csl')).encode()
    files['changes-from-standalone.diff']=full_diff
    output.mkdir()
    for name,raw in files.items():write(output/name,raw)
    report=dict(status='PASS_LOCAL_FULL_P2_SOURCE_PREVIEW_ONLY',abi_version=5,
        operator_parent_manifest_sha256=p.OP_SHA,pilot_abi4_parent_manifest_sha256=p.PILOT_SHA,
        three_H_preview_sha256=PARENT_PREVIEW_SHA,files={name:ident(raw) for name,raw in files.items()},
        generator=ident(read(Path(__file__))),tests=ident(read(HERE/'tests-v1/result.json')),
        changes_from_diagnostic=edits,external_starts_max=1,maximum_completed_updates=200,maximum_H_calls=400,
        period=16,initial_projection_passes=2,search_projection_passes=2,residual_projection_passes=2,
        checkpoint_projection_passes=2,physical_mode=0,zero_rhs_checkpoint_H_calls=1,
        online_relative_residual=5e-7,neutrality=2**-24,offline_residual=1e-6,offline_charge_max=1e-6,
        mathematical_algorithm_changed=False,inner_policy_matches_existing_P1_host_controls=False,
        fixed_matrix_and_routes_preserved=True,source_candidate_generated=False,fit_proven=False,
        native_execution=False,native_fullsolve_accepted=False,performance_claimed=False,
        review_required_before_candidate_generation=True)
    write(output/'manifest.json',(json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(dict(status=report['status'],manifest=ident(read(output/'manifest.json')),actual_candidate_generated=False),indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    preview(parser.parse_args().output)
