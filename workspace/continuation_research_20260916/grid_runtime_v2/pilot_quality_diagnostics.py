"""Job-binding-only adapter for preserved local descriptive quality diagnostics.

The authenticated original supplies every formula, gate, source path and CLI.
Only its RUNTIME_JOB is changed, in an isolated imported module. Importing this
adapter runs no diagnostics, matrix products, solver, SDK or remote operation.
"""
import hashlib
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / 'grid_pilot_v1/pilot_quality_diagnostics.py'
ORIGINAL_SHA = '64063facf3dd9e15635ce9b70b7ce86ba88c9afbd966a106d58701fddbe73cc3'
ORIGINAL_JOB = 'resident-grid50x30-runtime-v1-20260916'
RUNTIME_JOB = 'resident-grid50x30-runtime-v2-20260916'
MODULE_NAME = '_grid50x30_runtime_v2_preserved_quality_diagnostics'


def load_original():
    if not ORIGINAL.is_file() or ORIGINAL.is_symlink() or ORIGINAL.stat().st_size > 200000:
        raise ValueError('Bounded regular preserved diagnostic source required')
    raw = ORIGINAL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Preserved diagnostic source SHA256 mismatch')
    spec = importlib.util.spec_from_file_location(MODULE_NAME, ORIGINAL)
    module = importlib.util.module_from_spec(spec)
    sys.modules[MODULE_NAME] = module
    # Execute precisely the authenticated bytes; retain the original __file__
    # and code filenames so all original sibling/source bindings remain intact.
    exec(compile(raw, str(ORIGINAL), 'exec'), module.__dict__)
    if module.RUNTIME_JOB != ORIGINAL_JOB:
        raise ValueError('Preserved diagnostic original job mismatch')
    module.RUNTIME_JOB = RUNTIME_JOB
    return module


def main(argv=None):
    return load_original().main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
