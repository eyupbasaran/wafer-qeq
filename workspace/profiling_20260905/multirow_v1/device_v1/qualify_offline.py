"""Preserve exclusive offline test logs and freeze only the reviewed probe stage."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    review = (HERE / 'PORT_REVIEW_CHECKLIST.md').read_text()
    assert 'Probe source-review gate: passed' in review, 'Source-specific review is pending'
    output = HERE / 'offline-qualification-v1'
    output.mkdir(exist_ok=False)
    tests = []
    for script in (HERE.parent / 'test_packing.py', HERE / 'test_reference.py', HERE / 'test_driver.py'):
        with (output / (script.stem + '.log')).open('xb') as f:
            process = subprocess.run([sys.executable, '-B', str(script)],
                stdout=f, stderr=subprocess.STDOUT, timeout=60)
        tests.append({'script': str(script), 'exit_code': process.returncode,
            'log_sha256': hashlib.sha256((output / (script.stem + '.log')).read_bytes()).hexdigest()})
        assert process.returncode == 0, script
    names = ['reference.py', 'run_probe.py', 'run_campaign.py', 'manage.py', 'test_reference.py',
             'test_driver.py', 'pe_multirow_control.csl', 'layout_multirow_control.csl',
             'PORT_REVIEW_CHECKLIST.md', 'SOURCE_PORT_LEDGER.md']
    for name in names:
        if name.endswith('.py'):
            ast.parse((HERE / name).read_text())
    record = {'status': 'passed', 'stage': 'probe-only', 'tests': tests,
        'source_sha256': {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in names},
        'root_review': 'Root read the complete kernel/layout, probe driver and controller; probe ABI and 105 canonical versus physical PE shapes reconciled.',
        'full_solve_gate': 'paused: R3 host prediction fails unchanged 5e-6 scaled KKT gate',
        'runtime_executed_by_offline_tests': False,
        'limits': 'Offline source and mock-driver qualification only. Compiler, memory inventory and device probe remain unverified.'}
    with (HERE / 'OFFLINE_QUALIFICATION.json').open('x') as f:
        json.dump(record, f, indent=2, sort_keys=True)
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
