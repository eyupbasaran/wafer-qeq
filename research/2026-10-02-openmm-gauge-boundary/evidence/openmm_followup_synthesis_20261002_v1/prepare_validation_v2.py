"""Preserve the first validation and fix only its Windows text decoding."""
import datetime as dt
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parent
old=R/'validate_release_inputs.py';new=R/'validate_release_inputs_v2.py'
assert not (R/'RELEASE_INPUT_VALIDATION.json').exists() and not new.exists()
source=old.read_text(encoding='utf-8')
assert source.count('.read_text()')==7
updated=source.replace('.read_text()',".read_text(encoding='utf-8')")
with new.open('x',encoding='utf-8') as f:f.write(updated)
record={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'failure':'UnicodeDecodeError from the host cp1254 default while reading UTF-8 prose; validation stopped before writing its result.',
    'original_script_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'new_script_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),
    'change':'Seven text reads now explicitly use UTF-8. No source evidence, thresholds, counts or scientific data changed.',
    'original_script_preserved':True}
with (R/'VALIDATION_ENCODING_RECOVERY.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
