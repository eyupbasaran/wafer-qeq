"""Additive source-only naive-Hp profile preview; no operational control."""
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARENT=BASE/'exact_gather_operator_v1/candidate-v1'
PARENT_SHA='efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
KERNEL_SHA='81d164775a1293a672397ace31c13d08c3f1ed3672a2a9fd1d5220e5f6f3e76e'
RESIDENT=BASE/'strict_full_progress_source_v1/candidate-v1/source/kernel.csl'
RESIDENT_SHA='e9cf7f2e6b7104b3036c8a712f63cd06435ab08c698c9cc9f41b4d97756ae63f'
INPUT=BASE.parent/'parallel_checkpoint_screen_v1/numerics/fixture-v1/native-inputs.npz'
INPUT_ID=dict(bytes=31499,sha256='96eb21d4a629737b18de104b339ade6f3b5be8739832bfbde7a7f84c4f63f5df')
Q55_SHA='91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa'

STATE='''
// HP-SUBPHASE-PROFILE-BEGIN: eight local clocks, then seen mask.
var profile_words = @zeros([25]u16);
var profile_tmp = @zeros([3]u16);
fn profile_at(slot: u16) void {
    timestamp.get_timestamp(&profile_tmp);
    for (@range(u16, 3)) |j| { profile_words[3 * slot + j] = profile_tmp[j]; }
    profile_words[24] = profile_words[24] | (@as(u16, 1) << slot);
}
// HP-SUBPHASE-PROFILE-END
'''


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular frozen source')
    return path.read_bytes()


def function(text,name):
    start=text.index('fn '+name+'(')
    return text[start:text.index('\n}\n',start)+3]


def edits(naive):
    return [
        ('var time_words = @zeros([6]u16);\n','var time_words = @zeros([6]u16);\n'+STATE),
        ('fn finish_gather() void {\n','fn finish_gather() void {\n    profile_at(4);\n'),
        ('    if (status[2] == 0) { complete_rows(); }\n    begin_done();',
         '    profile_at(5);\n    if (status[2] == 0) { complete_rows(); }\n    profile_at(6);\n    begin_done();'),
        ('        for (@range(u16, N)) |j| { global_q[j] = 0.0; }',
         '        profile_at(2);\n        for (@range(u16, N)) |j| { global_q[j] = 0.0; }'),
        ('        phase = GATHER; status[3] = phase;\n        begin_exact_gather();',
         '        profile_at(3);\n        phase = GATHER; status[3] = phase;\n        begin_exact_gather();'),
        ('    if (phase == DONE) {\n        status[11] += 1;',
         '    if (phase == DONE) {\n        profile_at(7);\n        status[11] += 1;'),
        ('    if (repeated) { error(); }\n    validate_input_matrix();\n    active = true; phase = PRECHECK; status[3] = phase;\n    timestamp.enable_tsc();',
         '    if (repeated) { error(); }\n    for (@range(u16, 24)) |j| { profile_words[j] = 0xffff; }\n    profile_words[24] = 0;\n    timestamp.enable_tsc();\n    profile_at(0);\n    validate_input_matrix();\n    profile_at(1);\n    active = true; phase = PRECHECK; status[3] = phase;'),
        ('var time_ptr: [*]u16 = &time_words;','var time_ptr: [*]u16 = &time_words;\nvar profile_ptr: [*]u16 = &profile_words;'),
        ('    @export_symbol(time_ptr, "time_words");','    @export_symbol(time_ptr, "time_words");\n    @export_symbol(profile_ptr, "profile_words");'),
    ]


def transform(original,resident):
    need(identity(original)['sha256']==KERNEL_SHA and identity(resident)['sha256']==RESIDENT_SHA,'Exact two kernel sources')
    old=original.decode();r=resident.decode()
    for name in ('fp_add','fp_mul','fp_sub','regular','checked'):
        need(function(old,name)==function(r,name),'Same row arithmetic helper '+name)
    body=function(r,'complete_rows_naive').replace('fn complete_rows_naive(', 'fn complete_rows(',1)
    naive=old.replace(function(old,'complete_rows'),body,1)
    out=naive
    for a,b in edits(naive):
        need(out.count(a)==1,'Unique profile anchor '+a[:60]);out=out.replace(a,b,1)
    restored=out
    for a,b in reversed(edits(naive)):
        need(restored.count(b)==1,'Unique profile inverse');restored=restored.replace(b,a,1)
    need(restored==naive,'Only declared instrumentation added to the naive row derivative')
    return out.encode(),naive.encode()


def packet():
    mraw=read(PARENT/'manifest.json');need(identity(mraw)['sha256']==PARENT_SHA,'Frozen standalone parent')
    m=json.loads(mraw);need(len(m['sources'])==1004,'Closed complete parent source set')
    parent={name:read(PARENT/'source'/name) for name in m['sources']}
    need(all(identity(v)==m['sources'][n] for n,v in parent.items()),'All1004 parent source files unchanged')
    resident=read(RESIDENT);kernel,naive=transform(parent['kernel.csl'],resident)
    layout=parent['layout.csl'].decode();anchor='    @export_name("time_words", [*]u16, true);'
    need(layout.count(anchor)==1,'One preserved time export')
    layout=layout.replace(anchor,anchor+'\n    @export_name("profile_words", [*]u16, true);').encode()
    need(identity(read(INPUT))==INPUT_ID,'Original frozen three-checkpoint input archive')
    return parent,dict(kernel=kernel,layout=layout,naive_uninstrumented=naive),m


def preview():
    out=HERE/'review-v1';need(not out.exists(),'Exclusive local review preview')
    test=json.loads(read(HERE/'tests-v1/result.json'))
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0,'Bounded offline source/model tests pass')
    parent,generated,m=packet();out.mkdir()
    sources={'kernel.csl':generated['kernel'],'layout.csl':generated['layout']}
    diff=''.join(''.join(difflib.unified_diff(parent[n].decode().splitlines(True),v.decode().splitlines(True),fromfile='frozen/'+n,tofile='naive-Hp-profile/'+n)) for n,v in sources.items())
    record=dict(schema='naive-hp-subphase-source-preview-v1',status='PASS_SOURCE_PREVIEW_ONLY',
        parent_manifest_sha256=PARENT_SHA,resident_naive_kernel_sha256=RESIDENT_SHA,
        sources={n:identity(v) for n,v in sources.items()},unchanged_source_count=1002,
        source_inventory={n:(identity(sources[n]) if n in sources else value) for n,value in m['sources'].items()},
        source_generator=identity(read(Path(__file__))),tests=identity(read(HERE/'tests-v1/result.json')),
        naive_uninstrumented_kernel=identity(generated['naive_uninstrumented']),
        q_archive=dict(path=str(INPUT),**INPUT_ID),q55_words_sha256=Q55_SHA,
        profile_abi=dict(symbol='profile_words',dtype='u2',extent=25,clock_count=8,mask_index=24,required_mask=255,
            logical_export_bytes=50000,widened_wire_bytes=100000,declared_extra_per_PE_bytes=56),
        fixed_geometry=dict(width=40,height=25,n=3000,rows_per_PE=3),cold_calls=1,epoch=1,physical_mode=0,
        numerical_gate='Independent separately-rounded forward-naive FP32 output words; old Neumaier hash deliberately not applicable.',
        observed_first_native_Hp_replayed=False,solver_executed=False,compiler_invocations=0,runtime_sessions=0,
        complete_candidate_frozen=False,fit_proven=False,numerical_qualification=False,performance_claimed=False,
        timing_scope='Same-PE adjacent durations and distributions; no absolute cross-PE alignment; instrumentation overhead unmeasured.')
    for name,raw in list(sources.items())+[('changes.diff',diff.encode()),('manifest.json',json.dumps(record,indent=2,allow_nan=False).encode())]:
        with (out/name).open('xb') as f:f.write(raw)
    need(all(identity(read(PARENT/'source'/n))==m['sources'][n] for n in m['sources']),'Every parent source preserved')
    print(json.dumps(dict(status=record['status'],manifest=identity(read(out/'manifest.json')),kernel=record['sources']['kernel.csl']),indent=2))


if __name__=='__main__':preview()
