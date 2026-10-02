"""Mechanical recovery of the v3 preflight, with both prior scripts retained."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
assert not (ROOT/'ADMISSION_V3.json').exists()
assert not list(ROOT.glob('qualification-*.stdout'))
source=ROOT/'run_v3.py';old=source.read_text()
before='    for path in include_paths:assert path.is_dir() and path.resolve().is_relative_to(SOURCE.resolve())\n'
after=('    for path in include_paths:assert path.resolve().is_relative_to(SOURCE.resolve())\n'
       '    omitted_include_paths=[str(path) for path in include_paths if not path.is_dir()]\n'
       '    include_paths=[path for path in include_paths if path.is_dir()]\n')
assert old.count(before)==1
new=old.replace(before,after).replace('ADMISSION_V3','ADMISSION_V4').replace('native-readback-v3','native-readback-v4').replace('compile-readback-v3','compile-readback-v4').replace('runner_v3_sha256','runner_v4_sha256')
new=new.replace("'include_paths':list(map(str,include_paths))","'include_paths':list(map(str,include_paths)),'absent_paths_from_original_build':omitted_include_paths")
with (ROOT/'run_v4.py').open('x',encoding='utf-8',newline='\n') as f:f.write(new)
with (ROOT/'V3_PREFLIGHT_RECOVERY.json').open('x',encoding='utf-8') as f:json.dump({
    'v3_terminal':'Preflight asserted that every historical Ninja include directory existed; the historical source/src entry is absent. No admission, compilation or readback occurred.',
    'change':'Keep the inside-pristine-source path assertion; omit nonexistent include directories and record them. Preserve all v1-v3 scripts and terminal compile receipts.',
    'v3_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'v4_sha256':hashlib.sha256((ROOT/'run_v4.py').read_bytes()).hexdigest()},f,indent=2)
