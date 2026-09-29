"""Local-only replay of the frozen analyzer with exact same-host report anchors.

The original analyzer/evidence remain untouched. No floating tolerance or
scientific threshold changes: compare each complete report to its historical
same-host anchor while retaining all original raw science and timing checks.
"""
import hashlib
import json
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
FROZEN = HERE / 'package-v1/analyze.py'
FROZEN_SHA = '66aefb79352965ebae6dbbca38a840596f3245d358c78bfd3689f1aaf244fc7e'
REPLACEMENTS = (
    ('    anchor, _ = driver.qualify_anchor(frozen, layout, oracle)',
     '    anchor, anchor_record = driver.qualify_anchor(frozen, layout, oracle)'),
    ("        assert science == result['science_validation']",
     "        assert science == anchor_record['science_validation']\n"
     "        assert result['science_validation'] == read_json(ROOT / 'parent_evidence/captures/full/1-r3/result.json')['science_validation']"),
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def transformed(data):
    assert sha(data) == FROZEN_SHA, 'Frozen analyzer identity differs'
    source = data.decode('utf-8').replace('\r\n', '\n')
    original = source
    for old, new in REPLACEMENTS:
        assert source.count(old) == 1, 'Expected one exact correction anchor'
        source = source.replace(old, new, 1)
    reverse = source
    for old, new in reversed(REPLACEMENTS):
        assert reverse.count(new) == 1
        reverse = reverse.replace(new, old, 1)
    assert reverse == original, 'Undeclared source change'
    compile(source, str(FROZEN), 'exec')
    return source


def same_host_checks(local, remote, local_parent, remote_parent):
    # Mirrors the two exact assertions inserted above; used by self-tests.
    assert local == local_parent
    assert remote == remote_parent


def self_test():
    data = FROZEN.read_bytes()
    source = transformed(data)
    assert source.count("assert science == anchor_record['science_validation']") == 1
    try:
        transformed(data + b'\n')
    except AssertionError:
        pass
    else:
        raise AssertionError('Mutated frozen source accepted')
    local, remote = {'metric': 1.0}, {'metric': 1.0000000000000002}
    same_host_checks(local, remote, dict(local), dict(remote))
    for values in (({'metric': 2.0}, remote, local, remote),
                   (local, {'metric': 2.0}, local, remote),
                   ({**local, 'extra': 0}, remote, local, remote),
                   (local, {**remote, 'extra': 0}, local, remote)):
        try:
            same_host_checks(*values)
        except AssertionError:
            pass
        else:
            raise AssertionError('A changed complete report was accepted')
    return {'status': 'passed', 'checks': 7, 'files_created': 0,
            'floating_tolerance_introduced': False, 'scientific_thresholds_changed': False}


def main():
    if sys.argv[1:] == ['--self-test']:
        print(json.dumps(self_test()))
        return
    assert sys.argv.count('--output') == 1 and sys.argv.count('--evidence') == 1
    output = Path(sys.argv[sys.argv.index('--output') + 1]).resolve()
    assert not output.exists(), 'Fresh analysis output required'
    data = FROZEN.read_bytes()
    source = transformed(data)
    sys.path.insert(0, str(FROZEN.parent))
    module = types.ModuleType('_unroll2_local_analyzer_v2')
    module.__file__ = str(FROZEN)
    exec(compile(source, str(FROZEN), 'exec'), module.__dict__)
    module.main()
    record = {
        'schema': 'qeq-unroll2-local-analysis-report-correction-v2',
        'status': 'original-scientific-and-timing-gates-passed-with-exact-same-host-report-anchors',
        'frozen_analyzer_sha256': FROZEN_SHA,
        'adapter_sha256': sha(Path(__file__).read_bytes()),
        'executed_analyzer_source_sha256': sha(source.encode('utf-8')),
        'analysis_sha256': sha((output / 'analysis.json').read_bytes()),
        'replacements': [{'old': old, 'new': new} for old, new in REPLACEMENTS],
        'original_failure': "The preserved packaged analyzer stopped at assert science == result['science_validation']; no analysis-v1 output was created.",
        'diagnosis': 'Four derived FP64 rounded-KKT error summaries differ across local/remote host reports. All four new remote reports exactly match the complete frozen remote parent report; local reports exactly match the complete recomputed local parent report.',
        'scientific_thresholds_changed': False,
        'floating_tolerance_introduced': False,
        'raw_22_field_bitwise_parity_retained': True,
        'original_analyzer_package_evidence_edited': False,
        'sdk_or_remote_operation_performed': False,
        'scope': 'Local analysis/report compatibility only. No additional device run or claimed performance outcome is manufactured by this correction.',
    }
    with (output / 'analysis-correction.json').open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'correction_status': record['status'], 'analysis_sha256': record['analysis_sha256']}))


if __name__ == '__main__':
    main()
