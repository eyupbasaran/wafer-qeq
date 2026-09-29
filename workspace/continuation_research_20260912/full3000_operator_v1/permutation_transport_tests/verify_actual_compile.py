"""Read-only actual successful compiler custody check; no SSH or execution."""
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import permutation_ordinary_runtime_once as launcher

prior = launcher.verify_compile(BASE / 'permutation-compile-v1')
assert prior['receipt'] == 'f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'
root = BASE / 'permutation-compile-v1/retrieved'
memory = json.loads((root / 'memory.json').read_text())
initializers = json.loads((root / 'initialized-memory.json').read_text())
assert memory['stored_compute_images'] == initializers['compute_images'] == 1000
assert memory['max_low_memory_end'] == 43616
print(json.dumps(dict(status='PASS_ACTUAL_CANDIDATE_COMPILE_CUSTODY',
      prior=prior, max_low_memory_end=memory['max_low_memory_end'],
      logical_elements_checked=initializers['logical_elements_checked'],
      matrix_bytes_checked=initializers['matrix_bytes_checked'],
      ssh_processes=0, compiler_invocations=0, runtime_sessions=0), indent=2))
