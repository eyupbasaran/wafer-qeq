"""Offline source, ELF-byte gate and fake-runtime smoke regressions."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
import numpy as np
import generate
import elf_initializers as elf
import smoke_driver as driver


FIXTURE = dict(schema='public-csl-static-initialization-smoke-v1', width=2, height=1, tiles=generate.TILES)


def fake_elf(tile, writable=True, initialized=True, corrupt=False):
    data = bytearray(1024)
    data[:16] = b'\x7fELF\x02\x01\x01' + bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH', data, 16, 1, 0, 1, 0, 64, 640, 0, 64, 56, 1, 64, 5, 4)
    payload = struct.pack('<4I6H', *tile['f32_bits'], *tile['u16'])
    if corrupt:
        payload = bytes([payload[0] ^ 1]) + payload[1:]
    data[256:284] = payload
    struct.pack_into('<IIQQQQQQ', data, 64, 1, 6, 256, 4096, 0, 28, 28, 4)
    strings = b'\0initialized_f32\0initialized_u16\0'
    section_names = b'\0.data\0.symtab\0.strtab\0.shstrtab\0'
    data[400:400+len(strings)] = strings
    data[500:500+len(section_names)] = section_names
    struct.pack_into('<IBBHQQ', data, 320+24, 1, 0x11, 0, 1, 4096, 16)
    struct.pack_into('<IBBHQQ', data, 320+48, 17, 0x11, 0, 1, 4112, 12)
    sections = [
        (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        (1, 1 if initialized else 8, 3 if writable else 2, 4096, 256, 28, 0, 0, 4, 0),
        (7, 2, 0, 0, 320, 72, 3, 0, 8, 24),
        (15, 3, 0, 0, 400, len(strings), 0, 0, 1, 0),
        (23, 3, 0, 0, 500, len(section_names), 0, 0, 1, 0),
    ]
    for index, values in enumerate(sections):
        struct.pack_into('<IIQQQQIIQQ', data, 640+64*index, *values)
    return bytes(data)


class Kind:
    MEMCPY_16BIT = '16'
    MEMCPY_32BIT = '32'


class Order:
    COL_MAJOR = 'F'


class FakeRuntime:
    last = None
    fault = None

    def __init__(self, build, suppress_simfab_trace):
        assert suppress_simfab_trace is True
        self.memory = {n: v.copy() for n,v in driver.arrays(FIXTURE).items()}
        self.events = []
        self.stopped = False
        if self.fault == 'initial-zero-sign':
            self.memory['initialized_f32'].view('u4')[0,0,2] = 0
        FakeRuntime.last = self

    def load(self): pass
    def run(self): pass
    def stop(self): self.stopped = True
    def get_id(self, name): return name

    def memcpy_d2h(self, target, name, x, y, w, h, n, **kwargs):
        assert (x,y,w,h) == (0,0,2,1)
        self.events.append(('d2h', name))
        source = self.memory[name]
        target[:] = (source.astype('u4') if source.dtype == np.dtype('u2') else source).ravel(order='F')

    def memcpy_h2d(self, name, source, x, y, w, h, n, **kwargs):
        assert (x,y,w,h) == (0,0,2,1)
        self.events.append(('h2d', name))
        value = source.reshape(1,2,n,order='F')
        self.memory[name] = value.astype('u2') if name == 'initialized_u16' else value.copy()


class SmokeTests(unittest.TestCase):
    def setUp(self):
        FakeRuntime.fault = None

    def test_generated_source_exact_module_and_mutable_initializers(self):
        files = generate.render_sources()
        self.assertEqual(len(files), 4)
        self.assertIn(b'const init = @import_module(init_module);', files['kernel.csl'])
        self.assertIn(b'var initialized_f32: [4]f32 = init.f32_data;', files['kernel.csl'])
        for i, tile in enumerate(generate.TILES):
            text = files[f'tiles/pe_{i:04d}.csl'].decode()
            for value in tile['f32_bits']:
                self.assertIn('0x%08x' % value, text)

    def test_fixture_generated_files_remain_exact(self):
        fixture = json.loads((generate.HERE / 'fixture.json').read_text())
        self.assertEqual(fixture['tiles'], generate.TILES)
        for name, raw in generate.render_sources().items():
            self.assertEqual((generate.HERE / 'source' / name).read_bytes(), raw)

    def test_two_distinct_writable_initialized_elf_payloads(self):
        with tempfile.TemporaryDirectory() as td:
            build = Path(td); (build / 'bin').mkdir()
            for i, tile in enumerate(generate.TILES):
                (build / 'bin' / f'{i}.elf').write_bytes(fake_elf(tile))
            result = elf.inspect_build(build, FIXTURE)
            self.assertEqual(result['status'], 'PASS_STATIC_INITIALIZERS_IN_WRITABLE_ELF_DATA')
            self.assertEqual(len(result['images']), 2)

    def test_bss_and_readonly_initializers_rejected(self):
        for options in (dict(initialized=False), dict(writable=False)):
            with self.assertRaises(ValueError):
                elf.initialized_objects(fake_elf(generate.TILES[0], **options))

    def test_corrupt_or_duplicate_tile_payload_rejected(self):
        for duplicate in (True, False):
            with tempfile.TemporaryDirectory() as td:
                build = Path(td); (build / 'bin').mkdir()
                (build / 'bin/0.elf').write_bytes(fake_elf(generate.TILES[0]))
                (build / 'bin/1.elf').write_bytes(fake_elf(generate.TILES[0] if duplicate else generate.TILES[1],
                                                        corrupt=not duplicate))
                with self.assertRaises(ValueError):
                    elf.inspect_build(build, FIXTURE)

    def test_initial_reads_precede_host_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            result = driver.run_session(Path('fake'), FIXTURE, Path(td), lambda:(FakeRuntime, Kind, Order))
            self.assertEqual(result['initial_h2d_commands'], 0)
            self.assertEqual([op for op,_ in FakeRuntime.last.events], ['d2h','d2h','h2d','h2d','d2h','d2h'])
            self.assertTrue(FakeRuntime.last.stopped)

    def test_initial_negative_zero_mismatch_fails_before_any_upload(self):
        FakeRuntime.fault = 'initial-zero-sign'
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                driver.run_session(Path('fake'), FIXTURE, Path(td), lambda:(FakeRuntime, Kind, Order))
            self.assertEqual(FakeRuntime.last.events, [('d2h','initialized_f32')])
            self.assertTrue(FakeRuntime.last.stopped)


if __name__ == '__main__':
    unittest.main(verbosity=2)
