# First source commit checklist

This repository is the GPL-separated LAMMPS exporter overlay. Its first source
commit is limited to reviewable source, tests, synthetic fixtures, build/run
recipes, and documentation:

- root metadata: `.gitattributes`, `.gitignore`, `FORMAT.md`, `LICENSE`,
  `NOTICE`, `README.md`, and this checklist;
- `src/REAXFF/`: the exporter overlay;
- `tools/`: installation, validation, and regression scripts;
- `tests/`: unit tests and the synthetic two-atom
  `tests/fixtures/two_atom.wqeq` parser fixture;
- `experiments/`: input recipes and narrative result records, but no generated
  outputs or chemistry payloads.

The commit must exclude:

- `exports/` and `evidence/`, including generated `.wqeq` frames and logs;
- upstream LAMMPS source trees and compiled binaries or object files;
- `data.CHO`, force-field files, `lmp_control`, and other chemistry payloads;
- caches, local environments, temporary files, and build directories.

Before committing, inspect the exact candidate set:

```sh
git add --dry-run --all
git status --short --untracked-files=all
git check-ignore -v --no-index tests/fixtures/two_atom.wqeq exports/example.wqeq
```

The synthetic fixture must be addable, while generated `.wqeq` files and the
excluded directories must remain ignored. Selecting a remote, choosing the
committer identity, and approving the repository's licensing and notice text
remain owner actions; this checklist does not make those decisions.
