"""Keep external installed-library identities absolute, repo files relative."""
from pathlib import Path
p=Path(__file__).with_name('freeze.py');source=p.read_text()
before="files[p.relative_to(ROOT).as_posix()]=pin"
after="files[p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()]=pin"
assert source.count(before)==1
exec(compile(source.replace(before,after),str(p)+'-external-library-path-v2','exec'))
