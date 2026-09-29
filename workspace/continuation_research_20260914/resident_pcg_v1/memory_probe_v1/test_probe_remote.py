"""Pure local tests. No compiler, container, SDK runtime, or network invocation."""
import importlib.util
from pathlib import Path
import struct
import tempfile
import time
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe_remote', HERE/'probe_remote.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def object_bytes(value=b'abcd', symbol_specs=None):
    names = b'\0.shstrtab\0.data\0.strtab\0.symtab\0'
    strings = bytearray(b'\0')
    symbols = bytearray(24)
    for name,offset,size in (symbol_specs if symbol_specs is not None else [('test',0,len(value))]):
        ni=len(strings);strings.extend(name.encode()+b'\0')
        symbols.extend(struct.pack('<IBBHQQ',ni,1,0,2,offset,size))
    body = bytearray(64)
    offsets = []
    for payload in (names,value,strings,symbols):
        offsets.append(len(body))
        body.extend(payload)
    while len(body) % 8: body.append(0)
    shoff = len(body)
    rows = [(0,0,0,0,0,0,0,0,0,0),
            (1,3,0,0,offsets[0],len(names),0,0,1,0),
            (11,1,3,0,offsets[1],len(value),0,0,4,0),
            (17,3,0,0,offsets[2],len(strings),0,0,1,0),
            (25,2,0,0,offsets[3],len(symbols),3,1,8,24)]
    for row in rows: body.extend(struct.pack('<IIQQQQIIQQ',*row))
    body[:16] = b'\x7fELF\x02\x01\x01'+bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH',body,16,1,0xf1,1,0,0,shoff,0,64,0,0,64,len(rows),1)
    return bytes(body)


class ElfTests(unittest.TestCase):
    def test_complete_rel(self):
        parsed = probe.parse_elf(object_bytes(),1)
        self.assertEqual(parsed['allocated_section_bytes'],4)
        self.assertEqual(parsed['symbols'][1]['name'],'test')

    def test_wrong_class_endianness_type(self):
        for offset,value in ((4,1),(5,2),(16,2)):
            raw=bytearray(object_bytes());raw[offset]=value
            with self.assertRaises(ValueError):probe.parse_elf(bytes(raw),1)

    def test_truncated_header_and_section_table(self):
        raw=object_bytes()
        for shortened in (raw[:63],raw[:-1]):
            with self.assertRaises(ValueError):probe.parse_elf(shortened,1)

    def test_out_of_file_section(self):
        raw=bytearray(object_bytes());off=struct.unpack_from('<Q',raw,40)[0]
        struct.pack_into('<Q',raw,off+2*64+24,10**8)
        with self.assertRaises(ValueError):probe.parse_elf(bytes(raw),1)

    def test_nobits_not_file_backed(self):
        raw=bytearray(object_bytes());off=struct.unpack_from('<Q',raw,40)[0]
        struct.pack_into('<I',raw,off+2*64+4,8)
        struct.pack_into('<Q',raw,off+2*64+24,10**8)
        probe.parse_elf(bytes(raw),1)

    def test_invalid_symbol_link(self):
        raw=bytearray(object_bytes());off=struct.unpack_from('<Q',raw,40)[0]
        struct.pack_into('<I',raw,off+4*64+40,999)
        with self.assertRaises(ValueError):probe.parse_elf(bytes(raw),1)

    def test_unterminated_symbol_name(self):
        raw=bytearray(object_bytes());raw[raw.index(b'\0test\0')+5]=65
        with self.assertRaises(ValueError):probe.parse_elf(bytes(raw),1)


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.watch=self.root/'tmp';self.watch.mkdir()
        self.output=self.root/'objects'

    def tearDown(self):self.tmp.cleanup()

    def make(self,limits=None):return probe.ObjectCollector(self.watch,self.output,limits)

    def test_exact_read_only_copy_and_dedup(self):
        p=self.watch/'test.o';p.write_bytes(object_bytes())
        before=(p.read_bytes(),p.stat().st_mtime_ns)
        c=self.make();c.snapshot(p);c.snapshot(p)
        self.assertEqual(len(c.records),1)
        self.assertEqual((p.read_bytes(),p.stat().st_mtime_ns),before)
        self.assertEqual((self.output/c.records[0]['captured_file']).read_bytes(),before[0])
        self.assertTrue(c.stop()['thread_joined'])

    def test_preserves_distinct_complete_versions(self):
        p=self.watch/'test.o';p.write_bytes(object_bytes())
        c=self.make();c.snapshot(p)
        p.write_bytes(object_bytes(b'efgh'));c.snapshot(p)
        self.assertEqual(len(c.records),2)

    def test_partial_and_non_rel_rejected(self):
        c=self.make()
        for i,raw in enumerate((object_bytes()[:-20],b'x'*70)):
            p=self.watch/(str(i)+'.o');p.write_bytes(raw);c.snapshot(p)
        self.assertEqual(c.records,[])
        self.assertEqual(sum(c.rejected.values()),2)

    def test_byte_limit(self):
        p=self.watch/'test.o';p.write_bytes(object_bytes())
        limits=dict(probe.COLLECTOR,max_file_bytes=64)
        c=self.make(limits);c.snapshot(p)
        self.assertEqual(c.records,[])

    def test_file_and_total_limits(self):
        c=self.make(dict(probe.COLLECTOR,max_files=1))
        for i in range(2):
            p=self.watch/(str(i)+'.o');p.write_bytes(object_bytes(bytes([i])*4));c.snapshot(p)
        self.assertEqual(len(c.records),1)
        self.assertTrue(c.capacity_exhausted)

    def test_total_limit_without_first_copy(self):
        p=self.watch/'test.o';p.write_bytes(object_bytes())
        c=self.make(dict(probe.COLLECTOR,max_total_bytes=64));c.snapshot(p)
        self.assertEqual(c.records,[])
        self.assertTrue(c.capacity_exhausted)

    def test_disappearing_file(self):
        c=self.make();c.snapshot(self.watch/'missing.o')
        self.assertEqual(c.records,[])

    def test_symlink_rejected(self):
        target=self.root/'outside.o';target.write_bytes(object_bytes())
        link=self.watch/'link.o'
        try:link.symlink_to(target)
        except OSError:self.skipTest('Symlink privilege unavailable')
        c=self.make();c.snapshot(link)
        self.assertEqual(c.records,[])

    def test_metadata_mutation_rejected(self):
        p=self.watch/'test.o';p.write_bytes(object_bytes())
        c=self.make()
        original=probe.file_identity
        calls=[0]
        def changed(s):
            calls[0]+=1
            return original(s)+(calls[0] > 3,)
        with patch.object(probe,'file_identity',side_effect=changed):c.snapshot(p)
        self.assertEqual(c.records,[])

    def test_fresh_output_required(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):self.make()

    def test_bounded_thread_start_stop(self):
        (self.watch/'test.o').write_bytes(object_bytes())
        c=self.make();c.start()
        until=time.monotonic()+2
        while not c.records and time.monotonic()<until:time.sleep(.01)
        summary=c.stop()
        self.assertTrue(summary['thread_joined'])
        self.assertEqual(summary['unique_files'],1)
        self.assertFalse(summary['compiler_files_modified'])
        self.assertFalse(summary['final_compiler_object_identity_proven'])


class SelectedFilterTests(unittest.TestCase):
    def setUp(self):
        matrix={f'm{i}':(1,'f4') for i in range(9)}
        self.helper=types.SimpleNamespace(MATRIX=matrix,canonical_matrix_symbol=lambda n:n if n in matrix else None)
        self.payloads={}
        for owner in (0,41,519,999,17):
            raw=self.data(owner)
            self.payloads[probe.digest(raw)]=dict(owner=owner,arrays={
                n:dict(sha256=probe.digest(raw[4*i:4*i+4])) for i,n in enumerate(matrix)})

    def data(self,owner):return b''.join(struct.pack('<I',owner*10+i) for i in range(9))

    def raw(self,owner):
        return object_bytes(self.data(owner),[(f'm{i}',4*i,4) for i in range(9)])

    def select(self,raw,parsed):return probe.classify_object(raw,parsed,self.payloads,self.helper)

    def test_exact_selected_owners(self):
        for owner in probe.SELECTED:
            raw=self.raw(owner);result=self.select(raw,probe.parse_elf(raw,1))
            self.assertTrue(result['selected']);self.assertEqual(result['owner'],owner)

    def test_unselected_and_unknown_payloads(self):
        raw=self.raw(17)
        self.assertEqual(self.select(raw,probe.parse_elf(raw,1))['status'],'SKIP_UNSELECTED_MATRIX_OWNER')
        raw=self.raw(18)
        self.assertEqual(self.select(raw,probe.parse_elf(raw,1))['status'],'SKIP_UNKNOWN_MATRIX_PAYLOAD')

    def test_malformed_duplicate_and_wrong_extents(self):
        for specs in ([(f'm{i}',4*i,4) for i in range(9)]+[('m0',0,4)],
                      [(f'm{i}',4*i,2 if i==0 else 4) for i in range(9)]):
            raw=object_bytes(self.data(0),specs)
            self.assertEqual(self.select(raw,probe.parse_elf(raw,1))['status'],'SKIP_MALFORMED_MATRIX_SYMBOLS')

    def test_stub_ignored_and_later_owner_survives_over64_stubs(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);watch=root/'tmp';watch.mkdir()
            c=probe.ObjectCollector(watch,root/'out',selector=self.select)
            for i in range(70):
                p=watch/(str(i)+'.o')
                p.write_bytes(object_bytes(struct.pack('<I',i),[('stub_value_0',0,4)]))
                c.snapshot(p)
            self.assertEqual(c.write_attempts,0)
            self.assertEqual(c.records,[])
            self.assertFalse(c.capacity_exhausted)
            p=watch/'selected.o';p.write_bytes(self.raw(999));c.snapshot(p)
            self.assertEqual(c.records[0]['selection']['owner'],999)
            self.assertEqual(c.selection_counts['SKIP_EXPLICIT_STUB'],70)
            self.assertEqual(c.write_attempts,1)

    def test_unrelated_object_does_not_consume_capacity(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);watch=root/'tmp';watch.mkdir()
            p=watch/'other.o';p.write_bytes(object_bytes())
            c=probe.ObjectCollector(watch,root/'out',selector=self.select);c.snapshot(p)
            self.assertEqual(c.write_attempts,0)
            self.assertEqual(c.selection_counts['SKIP_NO_COMPLETE_MATRIX'],1)


if __name__=='__main__':unittest.main()
