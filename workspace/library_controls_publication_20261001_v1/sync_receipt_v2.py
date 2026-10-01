"""Sync verified receipts without recopying a script already archived in Git.

Prepared before any sync attempt: the original sync script is part of the
immutable experiment archive. Preserve it and add this metadata-only wrapper.
"""
import hashlib,json
from pathlib import Path
p=Path(__file__).with_name('sync_receipt.py');source=p.read_bytes()
manifest=json.loads(p.with_name('MANIFEST.json').read_bytes())
key='workspace/library_controls_publication_20261001_v1/sync_receipt.py'
assert hashlib.sha256(source).hexdigest()==manifest['files'][key]['sha256']
source=source.decode();before="HERE/'sync_receipt.py']";after="HERE/'sync_receipt_v2.py']"
assert source.count(before)==1;source=source.replace(before,after)
exec(compile(source,str(p)+'-receipt-only-v2','exec'))
