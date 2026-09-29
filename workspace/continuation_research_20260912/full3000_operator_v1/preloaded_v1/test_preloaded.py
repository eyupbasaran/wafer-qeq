"""Bounded offline full-data/source regressions; no compiler or simulator."""
import copy
import hashlib
import json
from pathlib import Path
import re
import unittest
import numpy as np
import generate as g
import elf_initializers as e


class PreloadedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((g.HERE/'initializer-manifest.json').read_text())
        with np.load(g.PARENT/'input-v1/arrays.npz', allow_pickle=False) as z:
            cls.arrays = {n:z['input_'+n].copy() for n in g.MATRIX}

    def test_independent_all_array_hashes_and_padding(self):
        elements = byte_count = 0
        seen = set()
        for owner, tile in enumerate(self.manifest['tiles']):
            y,x = divmod(owner,40)
            aggregate = hashlib.sha256()
            for name,(extent,kind,_,_) in g.MATRIX.items():
                value = self.arrays[name][y,x]
                raw = value.astype('<'+kind,copy=False).tobytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), tile['arrays'][name]['sha256'])
                self.assertEqual(len(raw),tile['arrays'][name]['bytes'])
                aggregate.update(raw)
                elements += value.size; byte_count += len(raw)
            self.assertEqual(aggregate.hexdigest(),tile['payload_sha256'])
            seen.add(aggregate.hexdigest())
        self.assertEqual((elements,byte_count,len(seen)),(4678000,13686000,1000))

    def test_all_generated_file_identities(self):
        for name, identity in self.manifest['sources'].items():
            raw=(g.HERE/'source'/name).read_bytes()
            self.assertEqual(g.identity(raw),identity)

    def test_kernel_reverse_patch_restores_original_exactly(self):
        text=(g.HERE/'source/kernel.csl').read_text()
        text=text.replace(self.manifest['source_patch']['kernel_import'],'',1)
        for entry in self.manifest['source_patch']['kernel_replacements']:
            self.assertEqual(text.count(entry['after']),1)
            text=text.replace(entry['after'],entry['before'],1)
        self.assertEqual(text,(g.PARENT/'source-v1/kernel.csl').read_text())
        for name in self.manifest['original_sources']:
            if name not in ('kernel.csl','layout.csl'):
                self.assertEqual((g.HERE/'source'/name).read_bytes(),(g.PARENT/'source-v1'/name).read_bytes())

    def test_all_explicit_layout_bindings(self):
        text=(g.HERE/'source/layout.csl').read_text()
        blocks=re.findall(r'\{\s*const pcol_id: u16 = (\d+);\s*const prow_id: u16 = (\d+);(.*?)@set_tile_code\(pcol_id, prow_id, "kernel.csl", params\);',text,re.S)
        self.assertEqual(len(blocks),1000)
        for owner,(x,y,body) in enumerate(blocks):
            self.assertEqual((int(x),int(y)),(owner%40,owner//40))
            self.assertIn('.initialization_module = "matrix/pe_%04d.csl"'%owner,body)
            self.assertIn('spmv.get_params(pcol_id, prow_id)',body)
            self.assertIn('owners.get_params(pcol_id, prow_id)',body)
            self.assertIn('reduce.get_params(@as(i16, pcol_id), @as(i16, prow_id))',body)

    def test_textual_payload_decoder_and_corruption_detection(self):
        for owner in (0,333,666,999):
            path=g.HERE/'source/matrix'/('pe_%04d.csl'%owner)
            raw=path.read_bytes();g.verify_emitted_module(raw,self.arrays,owner)
            match=re.search(rb'0x([0-9a-f]{8})',raw)
            changed=raw[:match.start(1)]+b'7fc00000'+raw[match.end(1):]
            with self.assertRaises(ValueError):
                g.verify_emitted_module(changed,self.arrays,owner)

    def test_manifest_binds_unique_geometry_and_array_abi(self):
        self.assertEqual(len(e.verify_manifest(self.manifest)),1000)
        for change in ('duplicate','wrong-byte-count','wrong-coordinate'):
            altered=copy.deepcopy(self.manifest)
            if change=='duplicate':altered['tiles'][1]['payload_sha256']=altered['tiles'][0]['payload_sha256']
            elif change=='wrong-byte-count':altered['tiles'][0]['arrays']['mat_vals_buf']['bytes']-=4
            else:altered['tiles'][5]['x']=4
            with self.assertRaises(ValueError):e.verify_manifest(altered)

    def test_original_zero_initialized_build_fails_static_data_gate(self):
        path=next((g.PARENT/'compile-v3/retrieved/build/bin').glob('*.elf'))
        with self.assertRaisesRegex(ValueError,'PROGBITS'):
            e.initialized_objects(path.read_bytes())


if __name__=='__main__':
    unittest.main(verbosity=2)
