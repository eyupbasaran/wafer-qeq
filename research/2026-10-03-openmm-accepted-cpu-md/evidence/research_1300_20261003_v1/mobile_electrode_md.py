"""Prospective upstream mobile-mass extension of the already qualified MD harness."""
import hashlib
import json
from pathlib import Path

protocol = json.loads(Path('mobile_electrode_md_protocol_v1.json').read_text())
source = Path('full_supercell_md.py').read_text()
assert hashlib.sha256(source.encode()).hexdigest() == protocol['parent_script_sha256']
replacements = {
    "Path('full_supercell_md_protocol_v1.json')": "Path('mobile_electrode_md_protocol_v1.json')",
    "frame = Path('independent-frame-1000.npz')": "frame = ROOT/'independent-cell-frames-v1/independent-frame-1000.npz'",
    'integrator = mm.LangevinMiddleIntegrator(300,1,.001)': '''for cell in range(64):
    for index in list(range(100))+list(range(200,300)):
        system.setParticleMass(966*cell+index,195.08)
integrator = mm.LangevinMiddleIntegrator(300,1,.001)''',
    'context.setVelocities(velocities)': "context.setVelocitiesToTemperature(300,spec['integrator']['seed'])",
    'for step in range(25):': 'for step in range(49):',
    "if step in [0,12,24]:": 'if step in [0,48]:',
    'kinetic/(85248*.00831446261815324)': 'kinetic/(123648*.00831446261815324)',
    "'completed_24_md_steps_and_native_accepted':len(rows)==25": "'completed_48_md_steps_and_native_accepted':len(rows)==49",
    "'sum_24_step_brackets_seconds'": "'sum_48_step_brackets_seconds'",
    "'native_trace_count_so_far':len(gradient_files)": "'native_trace_count_so_far':len(gradient_files),'max_electrode_displacement_nm':float(np.max(np.linalg.norm((p-positions)[w.elec],axis=1)))",
}
for old,new in replacements.items():
    assert source.count(old) == 1,(old,source.count(old))
    source = source.replace(old,new)
exec(compile(source,'registered-mobile-electrode-md','exec'))
