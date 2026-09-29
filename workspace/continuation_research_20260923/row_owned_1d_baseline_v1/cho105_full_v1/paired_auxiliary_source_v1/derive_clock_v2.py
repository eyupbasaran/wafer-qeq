"""Additive full-solver clock correction; frozen paired component is unchanged."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import derive as parent

HERE = Path(__file__).resolve().parent
PINS = {
    'derive.py': 'cc79e945e06a2b1729c345c3c620d0573c18e0232cbdb4acbf6091ebb90c77c6',
    'auxiliary.csl': '3e306966ff145628ccd9f10de7f9422c61edb9af166814b447c919bcb1d327db',
}
BEFORE = ('fn start_operator() void {\n'
          '    if (active or sum_active or exchange_busy) { error(); return; }\n'
          '    timestamp.enable_tsc();\n')
AFTER = BEFORE.replace('    timestamp.enable_tsc();\n', '')


def derive():
    for name, digest in PINS.items():
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Preserved full source identity: ' + name)
    old, previous = parent.derive()
    kernel = parent.one(previous['kernel.csl'].decode(), BEFORE, AFTER)
    if kernel.count('timestamp.enable_tsc();') != 1:
        raise ValueError('Exactly one cold-solver clock enable')
    if 'timestamp.enable_tsc(); aux_clock_at(0);' not in kernel:
        raise ValueError('Cold timing boundary')
    return old, dict(previous, **{'kernel.csl': kernel.encode()})


def preview(output):
    old, new = derive()
    prior_meta = json.loads((HERE / 'review-v1/manifest.json').read_bytes())
    if parent.identity((HERE / 'review-v1/manifest.json').read_bytes())['sha256'] != '9793117dc22b8307b3c61e8db455c91cb15b2397f51c0dc3b46fe634c21b5217':
        raise ValueError('Preserved preview identity')
    meta = dict(prior_meta)
    meta['schema'] = 'cho105-cold-paired-auxiliary-source-preview-v2'
    meta['sources'] = {n: parent.identity(b) for n, b in new.items()}
    meta['prior_preview_manifest_sha256'] = '9793117dc22b8307b3c61e8db455c91cb15b2397f51c0dc3b46fe634c21b5217'
    meta['timing_policy'] = 'One cold-start TSC enable; no per-H re-enable; local initialization excluded, startup through terminal consensus included.'
    meta['generator_inputs'] = {n: parent.identity((HERE / n).read_bytes()) for n in
        ('derive.py', 'derive_clock_v2.py', 'auxiliary.csl', 'STATE_GRAPH.md', 'CLOCK_CORRECTION.md')}
    changes = []
    for name in meta['changed_sources']:
        changes.extend(difflib.unified_diff(old[name].decode().splitlines(True), new[name].decode().splitlines(True),
            fromfile='paired-component/' + name, tofile='auxiliary-preview-v2/' + name))
    output.mkdir()
    for name in meta['changed_sources']:
        (output / name).write_bytes(new[name])
    (output / 'changes.diff').write_text(''.join(changes), encoding='utf-8', newline='\n')
    (output / 'clock-only.diff').write_text(''.join(difflib.unified_diff(
        (HERE / 'review-v1/kernel.csl').read_text().splitlines(True), new['kernel.csl'].decode().splitlines(True),
        fromfile='review-v1/kernel.csl', tofile='review-v2/kernel.csl')), encoding='utf-8', newline='\n')
    (output / 'manifest.json').write_text(json.dumps(meta, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': meta['status'], 'manifest': parent.identity((output / 'manifest.json').read_bytes())}))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    preview(p.parse_args().output)
