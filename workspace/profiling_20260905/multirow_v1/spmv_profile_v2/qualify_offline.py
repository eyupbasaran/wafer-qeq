"""Exclusive local source qualification for matched R1/R3 raw-SpMV profiling."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if sys.flags.optimize:
        raise RuntimeError('Qualification requires Python assertions enabled')
    assert 'Source review: passed' in (HERE / 'PRELAUNCH_REVIEW.md').read_text()
    folder = HERE / 'offline-qualification-v1'
    folder.mkdir(exist_ok=False)
    tests = []
    for name in ('test_build_spmv_profile.py', 'test_spmv_analysis.py', 'test_driver.py', 'test_campaign.py', 'test_launch_guard.py'):
        log = folder / (Path(name).stem + '.log')
        with log.open('xb') as stream:
            result = subprocess.run([sys.executable, '-B', str(HERE / name)],
                stdout=stream, stderr=subprocess.STDOUT, timeout=120)
        tests.append({'name': name, 'exit_code': result.returncode, 'log_sha256': sha(log)})
        assert result.returncode == 0, name
    spec = importlib.util.spec_from_file_location('spmv_pilot_transport', HERE / 'manage.py')
    manager = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(manager)
    for name in ('LAUNCH', 'STATUS', 'RETRIEVE'):
        compile(getattr(manager, name), name, 'exec')
    for path in ('../escape', '/absolute', 'C:/drive', 'a\\b'):
        try:
            manager.relative(path)
        except AssertionError:
            pass
        else:
            raise AssertionError('Unsafe relative path accepted')
    assert str(manager.relative('safe/path.txt')) == 'safe/path.txt'
    names = ['build_spmv_profile.py', 'test_build_spmv_profile.py', 'run_spmv_profile.py',
             'test_driver.py', 'spmv_analysis.py', 'test_spmv_analysis.py', 'run_campaign.py',
             'manage.py', 'analyze.py', 'qualify_offline.py', 'PLAN.md', 'PRELAUNCH_REVIEW.md', 'test_campaign.py', 'test_launch_guard.py']
    names += [path.relative_to(HERE).as_posix() for path in sorted((HERE / 'generated-v1').glob('*')) if path.is_file()]
    assert len(names) == 18, 'Expected four generated artifacts'
    for name in names:
        if name.endswith('.py'):
            ast.parse((HERE / name).read_text())
    record = {'status': 'passed', 'stage': 'multirow-raw-spmv-profile', 'tests': tests,
        'embedded_transport_syntax': 'three-programs-passed', 'transport_path_checks': 'passed',
        'source_sha256': {name: sha(HERE / name) for name in names},
        'compiler_or_scientific_runtime_executed': False,
        'caveat': 'Offline qualification; actual image fit and runtime evidence remain separate gates.'}
    with (HERE / 'OFFLINE_QUALIFICATION.json').open('x') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
