"""Local source preview: naive Hp, pairwise Hq and explicit online1e-6 policy."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'selective_exact_full_source_v1/candidate-v1'
PARENT_SHA='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
KERNEL_SHA='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626'
OLD_POLICY='const PILOT_ONLINE_TOL: f32 = 5.0e-7;'
NEW_POLICY='const PILOT_ONLINE_TOL: f32 = 1.0e-6;'
OLD_COMMENT='// Physical transport remains mode0; logical Hp uses naive rows and Hq uses Neumaier rows.'
NEW_COMMENT='// Physical transport remains mode0; logical Hp uses naive rows and Hq uses a padded adjacent pair tree.'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path,limit=2*1024**2):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Regular bounded source')
    return path.read_bytes()


def replace(text,old,new):
    need(text.count(old)==1,'One exact pairwise anchor '+old[:90]);return text.replace(old,new,1)


def function(text,name):
    a=text.index('fn '+name+'(');brace=text.index('{',a);level=1;i=brace+1
    while level:
        if text[i]=='{':level+=1
        elif text[i]=='}':level-=1
        i+=1
    return text[a:i]


PAIRWISE='''fn complete_rows_pairwise() void {
    // A single scratch array is reused sequentially for all three owned rows.
    // Each row receives canonical products, then positive-zero padding to a power of two.
    for (@range(u16, 3)) |r| {
        const begin: u16 = @as(u16, csr_rowptr[r]);
        const end: u16 = @as(u16, csr_rowptr[r + 1]);
        if (begin > end or end > CAP) { error(); return; }
        const terms: u16 = end - begin;
        if (terms > 512) { error(); return; }
        var leaves: u16 = 1;
        while (leaves < terms) { leaves *= 2; }
        var j: u16 = 0;
        while (j < leaves) : (j += 1) { pairwise_scratch[j] = 0.0; }
        j = 0;
        while (j < terms) : (j += 1) {
            const k: u16 = begin + j;
            pairwise_scratch[j] = fp_mul(csr_values[k], global_q[csr_columns[k]]);
            status[10] += 1;
        }
        var width: u16 = leaves;
        while (width > 1) {
            const half: u16 = width / 2;
            j = 0;
            while (j < half) : (j += 1) {
                // Increasing destinations never overwrite an unread source pair.
                pairwise_scratch[j] = fp_add(pairwise_scratch[2 * j], pairwise_scratch[2 * j + 1]);
            }
            width = half;
        }
        output_bits[r] = @bitcast(u32, pairwise_scratch[0]);
        status[9] += 1;
    }
}'''


def derive():
    raw=read(PARENT/'manifest.json');need(identity(raw)['sha256']==PARENT_SHA,'Exact frozen selective source parent')
    parent=json.loads(raw)
    need(parent['sources']['kernel.csl']['sha256']==KERNEL_SHA,'Exact selected kernel pin')
    old_raw=read(PARENT/'source/kernel.csl');need(identity(old_raw)==parent['sources']['kernel.csl'],'Frozen selected kernel bytes')
    layout=read(PARENT/'source/layout.csl');need(identity(layout)==parent['sources']['layout.csl'],'Frozen layout bytes')
    old=old_raw.decode();new=replace(old,function(old,'complete_rows_neumaier'),PAIRWISE)
    new=replace(new,'var operator_logical_mode: u32 = 2;',
        'var operator_logical_mode: u32 = 2;\n// Exactly 2048 new payload bytes; not exported or used by gather.\nvar pairwise_scratch = @zeros([512]f32);')
    new=replace(new,'else { complete_rows_neumaier(); }','else { complete_rows_pairwise(); }')
    new=replace(new,OLD_POLICY,NEW_POLICY);new=replace(new,OLD_COMMENT,NEW_COMMENT)
    new=replace(new,'// Selective ABI5 full P2 source preview: naive Hp and Neumaier Hq, at most 200 updates and 400 H products.',
        '// ABI5 source preview: naive Hp, pairwise Hq, online1e-6; at most 200 updates and 400 H products.')
    marker='// RESIDENT-PCG-MATH-FRAGMENT-BEGIN'
    need(new.split(marker,1)[1]==old.split(marker,1)[1].replace(OLD_POLICY,NEW_POLICY).replace(OLD_COMMENT,NEW_COMMENT),
        'Resident math changed only explicit online threshold and truthful arithmetic comment')
    for name in ('complete_rows_naive','start_operator','finish_gather','validate_input_matrix','fp_add','fp_mul','fp_sub','checked'):
        need(function(new,name)==function(old,name),'Unchanged non-checkpoint function '+name)
    need(function(new,'complete_rows').replace('complete_rows_pairwise();','complete_rows_neumaier();')==function(old,'complete_rows'),
        'Exact per-call dispatch guards preserved')
    start='// EXACT-COPY-GATHER-PROTOTYPE-BEGIN';end='// EXACT-COPY-GATHER-PROTOTYPE-END'
    need(new.split(start,1)[1].split(end,1)[0]==old.split(start,1)[1].split(end,1)[0],'Entire exact gather engine preserved')
    diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='selective72ead/kernel.csl',tofile='pairwise-policy-preview/kernel.csl')).encode()
    return parent,old_raw,new.encode(),layout,diff


def preview(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive source review preview only')
    parent,old,new,layout,diff=derive()
    tests=read(HERE/'tests-v1/result.json');t=json.loads(tests)
    need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Bounded tiny/source tests passed')
    files={'kernel.csl':new,'layout.csl':layout,'changes.diff':diff};output.mkdir()
    for n,raw in files.items():
        with (output/n).open('xb') as f:f.write(raw)
    result=dict(status='PASS_LOCAL_PAIRWISE_POLICY_SOURCE_REVIEW_ONLY',parent_candidate_manifest_sha256=PARENT_SHA,
        files={n:identity(raw) for n,raw in files.items()},changed_source_files=['kernel.csl'],layout_byte_identical=True,
        unchanged_source_inventory={n:v for n,v in parent['sources'].items() if n!='kernel.csl'},
        logical_Hp_mode=0,logical_Hq_mode=1,physical_transport_mode=0,
        Hp_arithmetic='Unchanged forward separately rounded naive FP32',Hq_arithmetic='Separately rounded products; positive-zero-padded adjacent FP32 pair tree',
        online_relative_residual=1e-6,parent_online_relative_residual=5e-7,offline_relative_residual=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        declared_added_payload_bytes_per_PE=2048,reused_scratch_f32_elements=512,max_supported_row_terms=512,
        source_tests=identity(tests),generator=identity(read(Path(__file__))),
        complete_candidate_frozen=False,compiled_fit_proven=False,code_growth_bytes=None,native_execution=False,
        native_accuracy_qualified=False,performance_claimed=False,full_solver_qualified=False,original_online_policy_qualified=False)
    with (output/'manifest.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(dict(status=result['status'],manifest=identity(read(output/'manifest.json')),source_cases_run=0),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);preview(p.parse_args().output)
