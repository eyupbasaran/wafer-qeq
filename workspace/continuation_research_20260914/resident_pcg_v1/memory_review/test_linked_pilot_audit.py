"""Synthetic ELF64 and read-only parser tests; no compiler/runtime invocation."""
import copy
import struct
import unittest
from linked_pilot_audit import BACKINGS, OPTIONAL_STATE, helpers, named_backings, canonical, require_preruntime_inventory


def mock_elf(changes=None, extra=None, alias=None):
    """Small ELF with explicit zero backings, ordinary tables and one PT_LOAD."""
    changes = changes or {}
    items=[]; address=4
    for name,size in {**BACKINGS,**OPTIONAL_STATE}.items():
        actual_size=changes.get(name,size)
        items.append([name,address,actual_size])
        address+=actual_size
    if extra:
        name,size=extra
        items.append([name,address,size]);address+=size
    if alias:
        target,newname=alias
        original=next(row for row in items if row[0]==target)
        items.append([newname,original[1],original[2]])
    stringtab=b'\0'; name_offsets={}
    for name,_,_ in items:
        name_offsets[name]=len(stringtab);stringtab+=name.encode()+b'\0'
    symtab=bytes(24)+b''.join(struct.pack('<IBBHQQ',name_offsets[name],1,0,2,addr,size)
                            for name,addr,size in items)
    section_names=b'\0.text\0.data\0.symtab\0.strtab\0.shstrtab\0'
    shnames={name:section_names.index(name.encode()+b'\0') for name in
             ('.text','.data','.symtab','.strtab','.shstrtab')}
    payload=bytes(address)
    payload_offset=120
    symbol_offset=payload_offset+len(payload)
    strings_offset=symbol_offset+len(symtab)
    shstrings_offset=strings_offset+len(stringtab)
    section_offset=shstrings_offset+len(section_names)
    header=b'\x7fELF\x02\x01\x01'+bytes(9)
    header+=struct.pack('<HHIQQQIHHHHHH',2,0,1,0,64,section_offset,0,64,56,1,64,6,5)
    program=struct.pack('<IIQQQQQQ',1,7,payload_offset,0,0,len(payload),len(payload),4)
    sections=[(0,0,0,0,0,0,0,0,0,0),
              (shnames['.text'],1,6,0,payload_offset,4,0,0,4,0),
              (shnames['.data'],1,3,4,payload_offset+4,len(payload)-4,0,0,4,0),
              (shnames['.symtab'],2,0,0,symbol_offset,len(symtab),4,1,8,24),
              (shnames['.strtab'],3,0,0,strings_offset,len(stringtab),0,0,1,0),
              (shnames['.shstrtab'],3,0,0,shstrings_offset,len(section_names),0,0,1,0)]
    return header+program+payload+symtab+stringtab+section_names+b''.join(struct.pack('<IIQQQQIIQQ',*r) for r in sections)


class LinkedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init,cls.scanner,cls.gate=helpers()

    def parse(self,data):
        self.gate.inspect_elf(data,'synthetic.elf',True)
        return self.scanner.parse_symbols(data)

    def test_mock_elf_exact_backing_and_state(self):
        sections,symbols=self.parse(mock_elf())
        result=named_backings(sections,symbols,True)
        self.assertEqual(result['named_backing_bytes'],1740)
        self.assertEqual(result['optional_state_bytes'],8)
        self.assertFalse(result['unknown'])

    def test_declared_clock_size_change_rejected(self):
        sections,symbols=self.parse(mock_elf({'pilot_time':344}))
        with self.assertRaisesRegex(ValueError,'exact pilot backing size'):
            named_backings(sections,symbols,True)

    def test_duplicate_distinct_backing_rejected(self):
        sections,symbols=self.parse(mock_elf(extra=('$$csl_base_address$$10$$pilot_q',12)))
        with self.assertRaisesRegex(ValueError,'multiple distinct'):
            named_backings(sections,symbols,True)

    def test_same_location_alias_reported_without_double_count(self):
        sections,symbols=self.parse(mock_elf(alias=('pilot_q','$$csl_base_address$$10$$pilot_q')))
        result=named_backings(sections,symbols,True)
        self.assertEqual(result['named_backing_bytes'],1740)
        self.assertEqual(len(result['backings']['pilot_q']['symbol_aliases']),2)

    def test_unknown_pilot_array_is_visible_for_closed_gate(self):
        sections,symbols=self.parse(mock_elf(extra=('pilot_unreviewed',8)))
        result=named_backings(sections,symbols,True)
        self.assertEqual(result['unknown_pilot_bytes'],8)
        self.assertIn('pilot_unreviewed',result['unknown'])

    def test_pointer_accounted_if_emitted(self):
        sections,symbols=self.parse(mock_elf(extra=('pilot_status_ptr',2)))
        result=named_backings(sections,symbols,True)
        self.assertEqual(result['pointer_bytes'],2)

    def test_missing_named_array_rejected(self):
        sections,symbols=self.parse(mock_elf())
        symbols=[row for row in symbols if row['name']!='pilot_live']
        with self.assertRaisesRegex(ValueError,'all 17'):
            named_backings(sections,symbols,True)

    def test_readonly_object_rejected(self):
        sections,symbols=self.parse(mock_elf())
        symbols[0]['section_flags']=2
        with self.assertRaisesRegex(ValueError,'writable allocated'):
            named_backings(sections,symbols,True)

    def test_pilot_overlaps_unrelated_object_rejected(self):
        sections,symbols=self.parse(mock_elf())
        other=copy.deepcopy(symbols[0]);other['name']='unexpected_foreign_alias'
        with self.assertRaisesRegex(ValueError,'overlaps another object'):
            named_backings(sections,symbols+[other],True)

    def test_source_prefix_is_not_substring_matching(self):
        self.assertEqual(canonical('$$csl_base_address$$18$$pilot_q'),'pilot_q')
        self.assertEqual(canonical('evil.pilot_q'),'evil.pilot_q')

    def test_truncated_mock_elf_rejected(self):
        with self.assertRaises(ValueError): self.parse(mock_elf()[:-1])

    def test_preruntime_inventory_rejects_runtime_auxiliaries(self):
        require_preruntime_inventory(['bin/out_0_0.elf','out.json'])
        for name in ('generated/coord.elf','generated/default.elf','generated/MEMCPY_XY_ROUTES.elf'):
            with self.assertRaisesRegex(ValueError,'runtime auxiliary'):
                require_preruntime_inventory(['bin/out_0_0.elf',name])


if __name__=='__main__':
    unittest.main()
