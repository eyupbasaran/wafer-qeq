"""Single attempt to inspect a distinct official GPU plugin; no CPU DLL load."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'openmm_static_control_20261002_v1/site'
OUT = HERE/'local-opencl-inventory-v1'
OUT.mkdir(exist_ok=False)
os.environ['OPENMM_PLUGIN_DIR'] = str(OUT/'no-auto-plugins')
sys.path.insert(0, str(OLD))
plugin = OLD/'OpenMM.libs/lib/plugins/OpenMMOpenCL.dll'
record = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
          'plugin':str(plugin), 'plugin_sha256':hashlib.sha256(plugin.read_bytes()).hexdigest(),
          'scope':'Separate official OpenCL backend inventory only. No CPU/PME DLL load, policy modification, driver installation, Context, or MD.'}
try:
    import openmm as mm
    mm.Platform.loadPluginLibrary(str(plugin))
    record['version'] = mm.__version__
    record['platforms'] = [{'name':mm.Platform.getPlatform(i).getName(),
        'properties':list(mm.Platform.getPlatform(i).getPropertyNames())} for i in range(mm.Platform.getNumPlatforms())]
    record['status'] = 'plugin_loaded_no_context'
except Exception as error:
    record['status'] = 'blocked_or_unavailable_stop_no_retry'
    record['error'] = repr(error)
with (OUT/'result.json').open('x') as f:
    json.dump(record, f, indent=2)
print(json.dumps(record, indent=2))
