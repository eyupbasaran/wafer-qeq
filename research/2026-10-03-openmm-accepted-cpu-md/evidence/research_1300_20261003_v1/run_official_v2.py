import json
from pathlib import Path
import subprocess
import sys

text=Path('official_water.py').read_text()
text='import faulthandler\nfaulthandler.enable()\n'+text
old='official-observer-build-v1/official-observer.so';assert text.count(old)==1
text=text.replace(old,'official-observer-build-v2/official-observer.so')
needle='    q=w.charges(force,context);solve_seconds=time.monotonic()-start'
assert text.count(needle)==1
text=text.replace(needle,needle+'''
    np.save(f'preobserve-point-{point}.npy',q)
    print(json.dumps({'stage':'before-native-observer','point':point,'solve_seconds':solve_seconds}),flush=True)''')
with Path('official-water-v2-worker.py').open('x') as f:f.write(text)
result=subprocess.run([sys.executable,'-B','official-water-v2-worker.py',*sys.argv[1:]],timeout=220)
raise SystemExit(result.returncode)
