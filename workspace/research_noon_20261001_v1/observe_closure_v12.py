"""One post-deadline pinned read-only census; no remote mutation."""
from pathlib import Path
import hashlib, time
assert time.time() >= 1790845200, 'Closure observation is not yet due'
p = Path(__file__).with_name('observe_matched_v3.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == 'f1280a5f2f633f6a81f1a77c54ad53683887179c4cfada268ca32a34a91fe29e'
s = p.read_text()
assert s.count('134') == 2
s = s.replace('134', '135').replace('vm-census-matched-v3', 'vm-census-closure-v12')
exec(compile(s, str(p), 'exec'))
