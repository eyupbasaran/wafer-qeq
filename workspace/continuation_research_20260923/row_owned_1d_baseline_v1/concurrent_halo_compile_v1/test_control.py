"""Offline exact package/custody/ELF tests. Never invokes a process or network."""
import ast, copy, importlib.util, json, struct, sys, tempfile, types, unittest
from pathlib import Path
import numpy as np
import derive as d
import elf_metadata as e

def module(raw, path):
    m = types.ModuleType('offline_generated_'+Path(path).stem); m.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), m.__dict__); return m

def fake_elf(owner, arrays, bss=True):
    """ELF64 with six named objects split between file-backed and zero-filled data."""
    data = bytearray(); zeros = bytearray(); names = b'\0'; objects = []
    for name in e.OBJECTS:
        raw = arrays[name]
        use_bss = bss and not any(raw)
        index = len(names); names += ('$$csl_base_address$$1$$'+name).encode()+b'\0'
        at = len(zeros) if use_bss else len(data)
        (zeros if use_bss else data).extend(raw)
        objects.append((index, use_bss, at, len(raw)))
    doff = 120; data_addr = 128; bss_addr = data_addr+len(data)
    shnames = b'\0.data\0.bss\0.strtab\0.symtab\0.shstrtab\0'
    strings_off = doff+len(data); symbols_off = strings_off+len(names)
    symbols = bytes(24)
    for nameidx, z, at, size in objects:
        symbols += struct.pack('<IBBHQQ', nameidx, 0x11, 0, 2 if z else 1, (bss_addr if z else data_addr)+at, size)
    shstr_off = symbols_off+len(symbols); soff = (shstr_off+len(shnames)+7)//8*8
    buf = bytearray(soff+6*64)
    buf[:16] = b'\x7fELF\x02\x01\x01'+bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH', buf, 16, 2, 0, 1, 0, 64, soff, 0, 64, 56, 1, 64, 6, 5)
    token = ((owner//4+1)*11+owner%4+4) << 40
    struct.pack_into('<IIQQQQQQ', buf, 64, 1, 6, doff, data_addr, token, len(data), len(data)+len(zeros), 4)
    buf[doff:doff+len(data)] = data; buf[strings_off:strings_off+len(names)] = names
    buf[symbols_off:symbols_off+len(symbols)] = symbols; buf[shstr_off:shstr_off+len(shnames)] = shnames
    sections = [(0,0,0,0,0,0,0,0,0,0),
        (1,1,3,data_addr,doff,len(data),0,0,4,0),
        (7,8,3,bss_addr,doff+len(data),len(zeros),0,0,4,0),
        (12,3,0,0,strings_off,len(names),0,0,1,0),
        (20,2,0,0,symbols_off,len(symbols),3,0,8,24),
        (28,3,0,0,shstr_off,len(shnames),0,0,1,0)]
    for i, sec in enumerate(sections): struct.pack_into('<IIQQQQIIQQ', buf, soff+i*64, *sec)
    return bytes(buf)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = d.outputs()
        cls.manifest = d.read(d.CANDIDATE/'initializer-manifest.json')
        cls.arrays = np.load(d.CANDIDATE/'metadata.npz', allow_pickle=False)

    def owner_arrays(self, owner):
        return {name: np.ascontiguousarray(self.arrays['local_rank_prefix' if name == 'rank_prefix' else name][owner]).tobytes() for name in e.OBJECTS}

    def test_generated_bounds_namespace_and_unix_identity(self):
        r = module(self.made['remote.py'], d.HERE/'remote.py')
        self.assertEqual(r.PARAMS, dict(pcols=4, prows=3))
        self.assertEqual((r.BOUNDS['compile_seconds'], r.BOUNDS['runner_seconds'], r.BOUNDS['outer_seconds']), (600, 780, 840))
        self.assertEqual(r.DETACHED_CONTRACT, d.bootstrap_source()[1])
        self.assertEqual(r.JOB, d.JOB); self.assertEqual(r.NAMESPACE, d.NAMESPACE)
        text = self.made['remote.py'].decode()
        self.assertIn('os.getuid()==1000', text)
        self.assertIn("'--fabric-dims=11,5'", text)
        self.assertIn("'--max-parallelism=2'", text)
        self.assertIn("memory['max_low_memory_end']<=48128", text)
        self.assertIn("data.inspect_build(ROOT/'build',initializer)", text)
        self.assertNotIn('csr', text.lower())

    def test_source_contract_closed_oracle_free(self):
        r = module(self.made['remote.py'], d.HERE/'remote.py')
        c = d.read(d.CANDIDATE/'manifest.json')
        r.verify_sources_contract(c, self.manifest)
        for key, value in (('sequence', [dict(epoch=1, rhs=2)]), ('parameters', dict(pcols=40, prows=25)), ('matrix_present', True)):
            bad = copy.deepcopy(c); bad[key] = value
            with self.assertRaises(ValueError): r.verify_sources_contract(bad, self.manifest)
        self.assertNotIn('local-only-oracle', self.made['control.py'].decode())

    def test_guard_bootstrap_deadline_no_new_authority(self):
        raw, c = d.bootstrap_source()
        self.assertEqual(c['deadline_utc'], '2026-09-23T19:00:00+00:00')
        self.assertFalse(c['automatic_retry']); self.assertFalse(c['arm_shutdown'])
        self.assertFalse(c['acknowledge_guard'])
        self.assertIn(d.STATUS, raw)
        self.assertIn('child.wait(timeout=840)', raw)
        compile(raw, 'bootstrap', 'exec')

    def test_custody_and_ack_stage_constants(self):
        tree = ast.parse(self.made['control.py'].decode())
        literal = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(v, ast.Name) and v.id == 'CUSTODY_SOURCE' for v in n.targets))
        scope = {'need': d.need}; exec(literal, scope)
        status = dict(known_terminated=True, returncode=0, status='PASS_COMMAND', termination=None,
            **{k: False for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')})
        good = dict(compile_invocations=1, runtime_sessions_requested=0, status=d.STATUS)
        scope['validate_custody'](good, lambda _: status)
        for mutation in ({'compile_invocations':2}, {'runtime_sessions_requested':1}, {'status':'PASS_SOLVER'}):
            with self.assertRaises(ValueError): scope['validate_custody'](good|mutation, lambda _: status)
        with self.assertRaises(ValueError): scope['validate_custody'](good, lambda _: status|{'known_terminated':False})

    def test_all_twelve_elf_metadata_images_including_bss(self):
        stage = Path(tempfile.mkdtemp(prefix='halo-elf-test-', dir=d.HERE)); build = stage/'build'; (build/'bin').mkdir(parents=True)
        found_bss = False
        for o in range(12):
            raw = fake_elf(o, self.owner_arrays(o))
            got = e.initialized_objects(raw)
            self.assertEqual(got['owner'], o)
            found_bss |= any(v['section_type'] == 8 for v in got['objects'].values())
            (build/'bin'/f'{o}.elf').write_bytes(raw)
        self.assertTrue(found_bss)
        proof = e.inspect_build(build, self.manifest)
        self.assertEqual((proof['compute_images'], proof['initialized_objects_checked'], proof['initialized_bytes_checked']), (12,72,624))
        self.assertFalse(proof['runtime_placement_verified'])
        self.assertFalse(proof['native_transport_qualified'])

    def test_bss_must_have_authenticated_zero_tail(self):
        raw = bytearray(fake_elf(3, self.owner_arrays(3)))
        # Cut memsz down to filesz, removing the zero-fill coverage.
        filesz = struct.unpack_from('<Q', raw, 64+32)[0]
        struct.pack_into('<Q', raw, 64+40, filesz)
        with self.assertRaisesRegex(ValueError, 'zero-fill'): e.initialized_objects(bytes(raw))

    def test_metadata_digest_wrong_owner_missing_or_duplicate(self):
        bad = copy.deepcopy(self.manifest); bad['entries'][0]['shape'] = [2]
        with self.assertRaises(ValueError): e.verify_manifest(bad)
        bad = copy.deepcopy(self.manifest); bad['entries'][5]['sha256'] = '0'*64
        with self.assertRaises(ValueError): e.verify_manifest(bad)
        stage = Path(tempfile.mkdtemp(prefix='halo-elf-bad-', dir=d.HERE)); build = stage/'build'; (build/'bin').mkdir(parents=True)
        for o in range(12): (build/'bin'/f'{o}.elf').write_bytes(fake_elf(o, self.owner_arrays(o)))
        (build/'bin'/'11.elf').write_bytes(fake_elf(0, self.owner_arrays(0)))
        with self.assertRaisesRegex(ValueError, 'owner tag'): e.inspect_build(build, self.manifest)

    def test_actual_predecessor_is_closed_compile_not_science(self):
        proof = d.predecessor(d.PRIOR_RECEIPT)
        self.assertTrue(proof['known_terminated'] and proof['exact_ACK_verified'])
        self.assertFalse(proof['scientific_success_required'])
        self.assertEqual(proof['operation_status'], d.PRIOR_STATUS)
        with self.assertRaises(ValueError): d.predecessor(None)

if __name__ == '__main__': unittest.main()
