"""Exclusive local tests and source freeze; no compiler/SDK/network calls."""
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
    assert 'Source review: passed' in (HERE / 'PRELAUNCH_REVIEW.md').read_text()
    output = HERE / 'offline-qualification-v1'
    output.mkdir(exist_ok=False)
    tests = []
    for name in ('test_build_profile.py', 'test_profile_analysis.py', 'test_driver.py'):
        log = output / (Path(name).stem + '.log')
        with log.open('xb') as stream:
            process = subprocess.run([sys.executable, '-B', str(HERE / name)],
                stdout=stream, stderr=subprocess.STDOUT, timeout=120)
        tests.append({'name': name, 'exit_code': process.returncode, 'log_sha256': sha(log)})
        assert process.returncode == 0, name
    spec = importlib.util.spec_from_file_location('profile_transport_offline', HERE / 'manage.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in ('LAUNCH', 'STATUS', 'RETRIEVE'):
        compile(getattr(module, name), name, 'exec')
    for path in ('../escape', '/absolute', 'C:/drive', 'a\\b'):
        try:
            module.relative(path)
        except AssertionError:
            pass
        else:
            raise AssertionError('Unsafe path accepted: ' + path)
    assert str(module.relative('safe/path.txt')) == 'safe/path.txt'
    names = ['build_profile.py', 'test_build_profile.py', 'run_profile.py', 'test_driver.py',
             'profile_analysis.py', 'test_profile_analysis.py', 'run_campaign.py', 'manage.py',
             'analyze.py', 'qualify_offline.py', 'PLAN.md', 'PRELAUNCH_REVIEW.md']
    names += [p.relative_to(HERE).as_posix() for p in sorted((HERE / 'generated-v1').glob('*')) if p.is_file()]
    assert len(names) == 16, 'Expected four generated artifacts'
    for name in names:
        if name.endswith('.py'):
            ast.parse((HERE / name).read_text())
    record = {'status': 'passed', 'stage': 'multirow-cumulative-profile', 'tests': tests,
        'embedded_transport_syntax': 'three-programs-passed', 'transport_path_checks': 'passed',
        'source_sha256': {name: sha(HERE / name) for name in names},
        'compiler_or_scientific_runtime_executed': False,
        'caveat': 'Offline software checks only. New images and actual captures require all declared gates.'}
    with (HERE / 'OFFLINE_QUALIFICATION.json').open('x') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
