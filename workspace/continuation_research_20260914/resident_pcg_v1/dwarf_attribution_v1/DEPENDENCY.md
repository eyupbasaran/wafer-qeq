# Local ELF/DWARF reader

Project-private pyelftools 0.33 wheel, with its SHA-256 pinned from the official
PyPI release page. It does not change either existing Python installation and
will not be uploaded to the VM. No experiment data is sent to the package index.

Source: https://pypi.org/project/pyelftools/0.33/

Upstream line-program example:
https://github.com/eliben/pyelftools/blob/main/examples/dwarf_lineprogram_filenames.py

Raw ELF ET_REL line attribution must account for relocations. Parsing a line
table without proving its address interpretation is insufficient for a code-size
claim. Unsupported machine relocations must be reported, not silently skipped.
