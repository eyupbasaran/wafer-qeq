"""Pinned inherited gate tests plus actual corrected-ELF format replay."""
import hashlib,json,unittest
from pathlib import Path
import derive as d
import elf_metadata as e
PARENT=d.PARENT/'test_control.py'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!='0184d1c39f4f0d2bd03d36ccb59ed0a81969370881e705d4043199f0030e707a':raise ValueError('Pinned original compiler tests')
scope=dict(globals());scope['__name__']='halo_v3_inherited_tests'
exec(compile(raw,str(PARENT),'exec'),scope)
Tests=scope['Tests']
class CorrectedMetadata(unittest.TestCase):
    def test_actual_previous_ELFs_and_explicit_corrected_checker(self):
        self.assertEqual(hashlib.sha256((d.HERE/'elf_metadata.py').read_bytes()).hexdigest(),d.CHECKER_SHA)
        previous=d.BASE/'concurrent_halo_compile_v2/attempt-v1/retrieved'
        manifest=d.read(d.CANDIDATE/'initializer-manifest.json')
        value=e.inspect_build(previous/'build',manifest)
        self.assertEqual((value['compute_images'],value['initialized_objects_checked'],value['initialized_bytes_checked']),(12,72,624))
        self.assertFalse(value['native_transport_qualified'])
        self.assertEqual(d.read(previous/'operation.json')['status'],'FAIL_INITIALIZERS')
        explicit=[v for image in value['images'] for v in image['objects'].values() if v['initialization_origin']=='NOBITS_explicit_PT_LOAD_file_bytes']
        self.assertEqual((len(explicit),sum(v['bytes'] for v in explicit)),(16,144))
if __name__=='__main__':unittest.main()
