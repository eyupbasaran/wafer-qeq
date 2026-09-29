import unittest
from types import SimpleNamespace
from inspect_dwarf import capability


class FakeELF:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    def get_dwarf_info(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(debug_info_sec=object(), debug_line_sec=object())


class CapabilityTests(unittest.TestCase):
    def test_relocation_error_has_no_fallback(self):
        elf = FakeELF(ValueError('Unsupported relocation type: 9999'))
        result = capability(elf)
        self.assertEqual(elf.calls, [dict(relocate_dwarf_sections=True, follow_links=False)])
        self.assertEqual(result['exception_message'], 'Unsupported relocation type: 9999')
        self.assertFalse(result['unrelocated_fallback_attempted'])
        self.assertFalse(result['source_bytes_attributed'])
        self.assertEqual(result['status'], 'UNSUPPORTED_DWARF_CAPABILITY_NO_ATTRIBUTION')

    def test_supported_container_is_not_attribution(self):
        elf = FakeELF()
        result = capability(elf)
        self.assertEqual(len(elf.calls), 1)
        self.assertTrue(result['debug_line_present'])
        self.assertFalse(result['source_bytes_attributed'])
        self.assertEqual(result['status'], 'DWARF_CONTAINER_SUPPORTED_LINE_ATTRIBUTION_PENDING')


if __name__ == '__main__':
    unittest.main()
