"""Known-byte stdout stream with private expected digest; no scientific computation."""
import hashlib
import json
from pathlib import Path
import sys
import time

h=hashlib.sha256();total=0
for line in range(20):
    b=json.dumps({'index':line,'values':[line]*240000},separators=(',',':')).encode()+b'\n'
    h.update(b);total+=len(b)
    for offset in range(0,len(b),256):
        sys.stdout.buffer.write(b[offset:offset+256]);sys.stdout.buffer.flush()
    time.sleep(.25)
with Path(sys.argv[1]).open('x',encoding='utf-8') as f:json.dump({'bytes':total,'sha256':h.hexdigest(),'lines':20,'values_per_line':240000},f)
