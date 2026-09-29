"""Freeze reviewed staged sources after exclusive local test captures."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    assert 'Staged prelaunch source-review gate: passed' in (HERE / 'INDEPENDENT_PRELAUNCH_REVIEW.md').read_text()
    output = HERE / 'offline-qualification-v1'
    output.mkdir(exist_ok=False)
    tests = []
    for script in ('test_reference_solve.py', 'test_driver.py'):
        log = output / (Path(script).stem + '.log')
        with log.open('xb') as stream:
            result = subprocess.run([sys.executable, '-B', str(HERE / script)],
                stdout=stream, stderr=subprocess.STDOUT, timeout=120)
        tests.append({'script': script, 'exit_code': result.returncode,
                      'log_sha256': hashlib.sha256(log.read_bytes()).hexdigest()})
        assert result.returncode == 0, script
    names = ['reference_solve.py', 'test_reference_solve.py', 'run_solve.py', 'test_driver.py',
             'run_campaign.py', 'manage.py', 'analyze.py', 'PLAN.md', 'INDEPENDENT_PRELAUNCH_REVIEW.md']
    for name in names:
        if name.endswith('.py'):
            ast.parse((HERE / name).read_text())
    record = {'status': 'passed', 'stage': 'one-update-then-full', 'tests': tests,
        'source_sha256': {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in names},
        'source_kernel_changed': False, 'physical_runtime_executed': False,
        'full_settings': {'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128, 'replace_interval': 8, 'total_charge': 0.0},
        'caveat': 'Host reference and mock driver qualification only; all actual device stages still require their declared gates.'}
    with (HERE / 'OFFLINE_QUALIFICATION.json').open('x') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
