"""Reviewed eight-read UTF-8 correction; preserve both prior preparations."""
import datetime as dt
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parent
old=R/'validate_release_inputs.py';new=R/'validate_release_inputs_v2.py'
assert not (R/'RELEASE_INPUT_VALIDATION.json').exists() and not new.exists()
source=old.read_text(encoding='utf-8');assert source.count('.read_text()')==8
updated=source.replace('.read_text()',".read_text(encoding='utf-8')")
with new.open('x',encoding='utf-8') as f:f.write(updated)
record={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
    'initial_failure':'UnicodeDecodeError from cp1254 while reading UTF-8 prose; no validation result written.',
    'preparation_v2_failure':'The preparer expected seven text reads but the inspected source has eight; its assertion stopped before any replacement was created.',
    'original_script_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'new_script_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),
    'change':'All eight reads explicitly use UTF-8. No source evidence, numerical thresholds, counts or scientific data changed.',
    'prior_scripts_preserved':True}
with (R/'VALIDATION_ENCODING_RECOVERY.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
