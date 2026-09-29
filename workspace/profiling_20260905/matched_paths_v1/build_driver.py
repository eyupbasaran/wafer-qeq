"""Mechanically derive a matched-path capture driver from a pinned runner."""
import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'zero_fill_v1/package-v1/run_profile.py'
SOURCE_SHA256 = '93caa40f8650639083f0d2562c222e2bb9c2abd05ac78ee01852ef181d42fe4c'
OPERATIONS = (
    ('description', '"""Diagnostic M3 control profiling. Never connects to physical hardware."""',
     '"""Matched control/exact captures on the qualified optimized image; simulator only."""'),
    ('path_argument_and_guards', 'def run(compiled, output, profile):\n',
     "def run(compiled, output, profile, solve_path):\n"
     "    if profile != 'original':\n"
     "        raise ValueError('Matched paths require the uninstrumented original capture ABI')\n"
     "    if solve_path not in ('control', 'exact'):\n"
     "        raise ValueError('Unknown matched solve path')\n"),
    ('launch_selection', "runner.launch('solve_control', np.int16(128), base.PUBLICATION_RTOL,",
     "runner.launch(f'solve_{solve_path}', np.int16(128), base.PUBLICATION_RTOL,"),
    ('validator_selection', "checks = base.validate_single_capture('control', capture, prepared)",
     'checks = base.validate_single_capture(solve_path, capture, prepared)'),
    ('capture_schema', "'schema': 'qeq-diagnostic-profile-capture-v1', 'status': 'validated',",
     "'schema': 'qeq-matched-path-capture-v1', 'status': 'validated',"),
    ('capture_path_metadata', "'mode': profile, 'source': 'M3 SDK-AllReduce control with unchanged arithmetic',",
     "'mode': profile, 'solve_path': solve_path,\n"
     "            'source': f'M3 optimized allbuffers image; {solve_path} path with unchanged PCG settings',"),
    ('stdout_path_metadata', "{'status': 'validated', 'mode': profile, 'cycles': capture.cycles, 'output': str(output)}",
     "{'status': 'validated', 'mode': profile, 'solve_path': solve_path, 'cycles': capture.cycles, 'output': str(output)}"),
    ('cli_paths_and_profile', "    parser.add_argument('--profile', choices=['original','off','on'], required=True)\n",
     "    parser.add_argument('--profile', choices=['original'], required=True)\n"
     "    parser.add_argument('--solve-path', choices=['control','exact'], required=True)\n"),
    ('main_path_argument', '    run(args.compiled, args.output, args.profile)\n',
     '    run(args.compiled, args.output, args.profile, args.solve_path)\n'),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def derive(raw):
    if digest(raw) != SOURCE_SHA256:
        raise ValueError('Pinned source runner hash mismatch')
    original = raw.decode('utf-8')
    changed = original
    ledger = []
    for name, old, new in OPERATIONS:
        if changed.count(old) != 1:
            raise ValueError('Replacement anchor is not unique: ' + name)
        before = digest(changed.encode())
        changed = changed.replace(old, new, 1)
        ledger.append({'operation': name, 'old': old, 'new': new, 'occurrences': 1,
                       'before_sha256': before, 'after_sha256': digest(changed.encode())})
    ast.parse(changed)
    reversed_text = changed
    for entry in reversed(ledger):
        if reversed_text.count(entry['new']) != 1:
            raise ValueError('Reverse anchor is not unique: ' + entry['operation'])
        reversed_text = reversed_text.replace(entry['new'], entry['old'], 1)
    if reversed_text.encode() != raw:
        raise ValueError('Reversal did not recover exact source bytes')
    diff = ''.join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True),
                 fromfile='pinned/run_profile.py', tofile='generated/run_matched_paths.py'))
    record = {'schema': 'qeq-matched-driver-derivation-v1', 'source_sha256': SOURCE_SHA256,
              'generated_sha256': digest(changed.encode()), 'operations': ledger,
              'exact_byte_reversal_verified': True,
              'preserved': ['solver settings', 'all input copies', 'all capture fields and shapes',
                            'timing helpers', 'simulator-only cmaddr=None', 'raw preservation before validation']}
    return changed.encode(), diff.encode(), record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, default=HERE / 'generated-v1')
    args = parser.parse_args()
    driver, diff, ledger = derive(SOURCE.read_bytes())
    args.output_root.mkdir(parents=False, exist_ok=False)
    for name, content in (('run_matched_paths.py', driver), ('driver.diff', diff),
                          ('driver_operations.json', (json.dumps(ledger, indent=2, sort_keys=True) + '\n').encode())):
        with (args.output_root / name).open('xb') as stream:
            stream.write(content)
    print(json.dumps({'status': 'generated', 'output': str(args.output_root.resolve()),
                      'sha256': ledger['generated_sha256'], 'operations': len(ledger['operations'])}))


if __name__ == '__main__':
    main()
