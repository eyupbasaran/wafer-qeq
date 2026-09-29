"""Read-only reconstruction of pre-load and post-load build hashes."""
import argparse
import hashlib
import json
from pathlib import Path

ARMS = ('baseline', 'vector210', 'allbuffers')
EXPECTED = {
    'generated/MEMCPY_XY_ROUTES.elf': (824, '8024512e9f6709a390df9cbf18c02f42128da3adad44dcbd67e8f45219d8d807'),
    'generated/coord.elf': (2328, '10b2713fd85969a73da3eabd69e5e282fefc95db4f595fb79d04545370a36731'),
    'generated/default.elf': (52720, 'dd18cded9615fd59cf2ae0907b7b1a24f95fb68b2acd626fe52ca46eca77e079'),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def tree_hash(files, root):
    lines = ''.join(f'{sha(path)}  ./{path.relative_to(root).as_posix()}\n' for path in files)
    return hashlib.sha256(lines.encode()).hexdigest()


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=here.parent / 'evidence-v1')
    parser.add_argument('--output', type=Path, default=here / 'materialization_reconciliation.json')
    args = parser.parse_args()
    root = args.evidence.resolve(strict=True)
    require(not args.output.exists(), 'Output exists; use a fresh no-clobber path')
    build_file = root / 'experiment_builds.json'
    build_hash = sha(build_file)
    builds = json.loads(build_file.read_text())
    package_hash = sha(root / 'package_manifest.json')
    require(builds['schema'] == 'qeq-zero-fill-builds-v1' and builds['package_manifest_sha256'] == package_hash,
            'Build manifest does not bind the preserved package')
    results = {}
    for index, arm in enumerate(ARMS):
        definition = builds['arms'][arm]
        require(definition['build_relpath'] == 'builds/' + arm, 'Wrong build path')
        tree = root / definition['build_relpath']
        require(not any(path.is_symlink() for path in tree.rglob('*')), 'Symlink in build snapshot')
        files = sorted((path for path in tree.rglob('*') if path.is_file()), key=lambda path: path.relative_to(tree).as_posix())
        extra = [path for path in files if path.relative_to(tree).parts[0] == 'generated']
        require({path.relative_to(tree).as_posix() for path in extra} == set(EXPECTED), 'Unexpected generated file set')
        added = []
        for path in extra:
            rel = path.relative_to(tree).as_posix()
            size, required_hash = EXPECTED[rel]
            require(path.stat().st_size == size and sha(path) == required_hash, 'Generated identity mismatch: ' + rel)
            added.append({'path': rel, 'bytes': size, 'sha256': required_hash})
        original = [path for path in files if path not in extra]
        before, after = tree_hash(original, tree), tree_hash(files, tree)
        require(before == definition['compiled_tree_sha256'], arm + ': original file tree changed')
        folder = root / 'captures' / f'{index}-{arm}'
        capture = json.loads((folder / 'result.json').read_text())
        require(capture['status'] == 'validated' and capture['package_manifest_sha256'] == package_hash,
                arm + ': first capture status/package mismatch')
        require(sha(folder / 'raw.npz') == capture['raw_sha256'], arm + ': first raw hash mismatch')
        require(after == capture['compiled_tree_sha256'], arm + ': full tree differs from first capture')
        results[arm] = {'preload_hash_matches_original_manifest': True, 'postload_hash_matches_first_capture': True,
            'preload_tree_sha256': before, 'postload_tree_sha256': after,
            'preload_file_count': len(original), 'postload_file_count': len(files), 'added_files': added,
            'first_capture_result_sha256': sha(folder / 'result.json'), 'first_capture_raw_sha256': capture['raw_sha256']}
    require(sha(build_file) == build_hash, 'Preserved build manifest changed during audit')
    record = {'schema': 'qeq-zero-fill-materialization-reconciliation-v1', 'status': 'passed',
        'package_manifest_sha256': package_hash, 'experiment_builds_sha256': build_hash,
        'review_script_sha256': sha(Path(__file__)), 'evidence_root': str(root), 'arms': results,
        'scope': 'Read-only local hash reconstruction. The three exact generated ELFs account for the complete recorded tree-hash change. No file was deleted or altered.',
        'repeat_requirement': 'Every later capture must match its arm full post-load hash; each retrieved build must still reconstruct its original pre-load hash with exactly these three additions.'}
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'status': 'passed', 'arms': len(results), 'output': str(args.output.resolve())}))


if __name__ == '__main__':
    main()
