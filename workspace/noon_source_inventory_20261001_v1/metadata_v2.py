"""Correct read-only command quoting after known remote parse failure; no science retry."""
from pathlib import Path
p=Path(__file__).with_name('metadata.py');source=p.read_text()
before='    suffix="""';after='    suffix=r"""'
assert source.count(before)==1;source=source.replace(before,after)
before="    c=m.low_control();capture,stdout=c.run_once(HERE,'metadata-v1'"
after="    compile(prefix+remote+suffix,'read-only-remote-metadata','exec')\n    c=m.low_control();capture,stdout=c.run_once(HERE,'metadata-v2'"
assert source.count(before)==1;source=source.replace(before,after)
exec(compile(source,str(p)+'-quoting-v2','exec'))
