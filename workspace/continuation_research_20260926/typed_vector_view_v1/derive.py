"""Derive one source-only typed-load ablation without changing data or arithmetic."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'prevalidated_executor_v1/candidate-v1/sparse'
PARENT_SHA = '5644f33dafcd8c440eda0060fc3b00236daff963e2803eb14c5b23c99633bc18'
BEFORE = 'fn vector_value(index: u16) f32 { return @bitcast(f32, compact_bits[index]); }'
AFTER = '''fn vector_value(index: u16) f32 {
    const values: [*]f32 = @ptrcast([*]f32, &compact_bits);
    return values[index];
}'''


def need(value, message):
    if not value:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def transform(raw):
    source = raw.decode('utf8')
    need(source.count(BEFORE) == 1 and AFTER not in source, 'Exactly one old accessor')
    changed = source.replace(BEFORE, AFTER, 1)
    need(changed.replace(AFTER, BEFORE, 1) == source, 'Exact reversible one-function diff')
    need(changed.count('@ptrcast') == source.count('@ptrcast') + 1, 'One pointer view only')
    return changed.encode('utf8')


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def main(output):
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh confined output')
    parent_raw = (PARENT/'manifest.json').read_bytes()
    need(ident(parent_raw)['sha256'] == PARENT_SHA, 'Frozen exact parent')
    parent = json.loads(parent_raw)
    need(parent['arm'] == 'sparse' and len(parent['sources']) == 1004, 'Exact full sparse parent')
    need(parent['execution_policy'] == 'prevalidated-immutable-static-plan-range-validity-v1', 'Unchanged prevalidation policy')
    manifest = json.loads(parent_raw)
    for name, pin in parent['sources'].items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts, 'Confined source path')
        raw = (PARENT/'source'/name).read_bytes()
        need(ident(raw) == pin, 'Every exact parent source ' + name)
        generated = transform(raw) if name == 'kernel.csl' else raw
        write(output/'source'/name, generated)
        manifest['sources'][name] = ident(generated)
        if name == 'kernel.csl':
            diff = ''.join(difflib.unified_diff(raw.decode().splitlines(True), generated.decode().splitlines(True),
                        fromfile='prevalidated/kernel.csl', tofile='typed-view/kernel.csl'))
            write(output/'kernel.diff', diff.encode())
    manifest['parent_manifest'] = ident(parent_raw)
    manifest['vector_load_variant'] = 'same-storage-runtime-f32-pointer-view-v1'
    manifest['vector_load_plan'] = ident((HERE/'PLAN.md').read_bytes())
    manifest['native_qualified'] = False
    write(output/'manifest.json', (json.dumps(manifest, indent=2, sort_keys=True)+'\n').encode())
    result = dict(status='SOURCE_ONLY_TYPED_VECTOR_VIEW_ABLATION',
                  parent_manifest=ident(parent_raw), manifest=ident((output/'manifest.json').read_bytes()),
                  kernel=manifest['sources']['kernel.csl'], source=ident(Path(__file__).read_bytes()),
                  changed_source_files=['kernel.csl'], changed_functions=['vector_value'],
                  compiled=False, native_qualified=False, speed_claimed=False,
                  arithmetic_policy_changed=False, dynamic_acceptance_changed=False)
    write(output/'result.json', (json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args().output)
