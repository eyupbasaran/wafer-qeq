"""Single-qualifier uncentered ABI8 code-size review preview; no compile."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'paired_auxiliary_source_v1/candidate-v2'
PARENT_SHA='193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946'
PLAN_SHA='de61b1513fe631bc44e7382e0131abd23e91cdcdd6dd011b05a1a51790ac52cb'
MEMORY=HERE.parent/'paired_auxiliary_source_v1/compile_control_v1/attempt-v1/retrieved/memory.json'
MEMORY_SHA='94f523bbb2ab0d640bf3758d0dd6f5e3e161dafbbc80df62ffa00d615aa0be2e'
BEFORE=b'fn aux_launch_h(role: u32, mask: u32) void {'
AFTER=b'noinline '+BEFORE


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(path,sha):
    if path.is_symlink() or not path.is_file():raise ValueError('Regular source required')
    raw=path.read_bytes()
    if identity(raw)['sha256']!=sha:raise ValueError('Pinned identity '+str(path))
    return raw


def transform(raw):
    if raw.count(BEFORE)!=1 or AFTER in raw:raise ValueError('Unique not-yet-outlined launcher')
    out=raw.replace(BEFORE,AFTER)
    if out.replace(AFTER,BEFORE)!=raw:raise ValueError('Exact qualifier inverse')
    return out


def collect():
    plan=pinned(HERE/'PLAN.md',PLAN_SHA)
    meta=json.loads(pinned(PARENT/'manifest.json',PARENT_SHA))
    sources={p.relative_to(PARENT/'source').as_posix():p.read_bytes()
             for p in (PARENT/'source').rglob('*') if p.is_file()}
    if len(sources)!=39 or {n:identity(v) for n,v in sources.items()}!=meta['sources']:
        raise ValueError('Closed uncentered 39-file source inventory')
    for n,pin in meta['carried_parent_files'].items():
        if identity((PARENT/n).read_bytes())!=pin:raise ValueError('Preserved carried matrix/input '+n)
    if meta['abi_version']!=8 or len(meta['abi'])!=22 or meta['entrypoints']!=['start']:
        raise ValueError('Unchanged full ABI8')
    memory=json.loads(pinned(MEMORY,MEMORY_SHA))
    if memory['stored_compute_images']!=35 or memory['max_low_memory_end']!=44320:
        raise ValueError('Preserved compiled parent context')
    return meta,sources,transform(sources['kernel.csl']),identity(plan)


def prepare(output):
    meta,sources,kernel,plan=collect()
    test_raw=(HERE/'tests-v1/result.json').read_bytes();test=json.loads(test_raw)
    if test.get('passed') is not True or test.get('known_terminated') is not True or test.get('returncode')!=0:
        raise ValueError('Successful bounded source tests')
    report=dict(schema='cho105-outlined-aux-launch-source-preview-v1',status='PASS_LOCAL_SOURCE_REVIEW_PREVIEW_ONLY',
        parent_manifest_sha256=PARENT_SHA,prospective_plan=plan,
        parent_memory_report_sha256=MEMORY_SHA,
        source_files={'kernel.csl':identity(kernel),'layout.csl':identity(sources['layout.csl'])},
        parent_source_files=meta['sources'],carried_parent_files=meta['carried_parent_files'],
        abi=meta['abi'],abi_version=8,entrypoints=['start'],
        source_change='One noinline qualifier on aux_launch_h; uncentered RHS retained',
        extra_declared_bytes_per_PE=0,arithmetic_or_state_change=False,unchanged_other_source_files=38,
        promotion_threshold_max_compute_text_reduction=0.25,
        compiled_memory_fit_proven=False,native_trajectory_qualified=False,native_performance_claimed=False,
        complete_candidate=False,qualification_files={n:identity((HERE/n).read_bytes())
             for n in ('PLAN.md','derive.py','test_source.py','tests-v1/result.json')})
    delta=''.join(difflib.unified_diff(sources['kernel.csl'].decode().splitlines(True),kernel.decode().splitlines(True),
        fromfile='uncentered-candidate-v2/kernel.csl',tofile='outlined-review-v1/kernel.csl'))
    output.mkdir()
    for n,raw in {'kernel.csl':kernel,'layout.csl':sources['layout.csl'],'changes.diff':delta.encode(),
                  'manifest.json':(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()}.items():
        with (output/n).open('xb') as f:f.write(raw)
    collect()
    print(json.dumps(dict(status=report['status'],manifest=identity((output/'manifest.json').read_bytes()))))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    prepare(p.parse_args().output)
