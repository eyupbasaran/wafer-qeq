# WaferQEq chemistry license and provenance request

Date: 2026-07-27

Status: **owner/outreach packet; no payload acquisition authorized**

## Decision boundary

None of the six candidate systems currently passes WaferQEq's item-level
redistribution gate. This is an evidence gap, not a conclusion that the files
are unlicensed. Until a scoped written response is retained, the project may
publish immutable URLs, Git object identities, checksums, citations, and fetch
scripts, but must not bundle the upstream files or publicly distribute derived
trajectories/operators that embed their contents.

The frozen candidate systems are CHO, bulk water, Zn/O/H, RDX, Fe/O/H, and
HNS. Their exact 25 required paths, byte counts, and Git blob SHA-1 identities
are recorded in
[`data/chemistry-acquisition-qualification-v1.json`](../../data/chemistry-acquisition-qualification-v1.json).

## Immutable scope already verified

- Repository: [LAMMPS](https://github.com/lammps/lammps)
- Signed release:
  [`stable_22Jul2025_update4`](https://github.com/lammps/lammps/releases/tag/stable_22Jul2025_update4)
- Commit:
  [`611ca3b7f8525ba802373b04f9e3d632d515f7e3`](https://github.com/lammps/lammps/commit/611ca3b7f8525ba802373b04f9e3d632d515f7e3)
- Root Git tree: `9d61032af4d39563e643ffc4c35c0684273653fd`
- Official recursive-tree response: 14,789 entries, `truncated=false`
- Frozen asset verification: 25/25 paths matched their retained Git blob
  SHA-1 and byte count; zero mismatches
- Repository license:
  [GPL-2.0-only](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/LICENSE)

The root license and README provide strong repository-level prima facie GPL
evidence. The complete frozen tree contains no LICENSE, COPYING, NOTICE,
COPYRIGHT, or SPDX-named file below `examples/reaxff/`. Under the deliberately
strict WaferQEq gate, repository-level evidence alone does not prove that each
parameter/data rightsholder authorized redistribution of every exact asset.

## OpenKIM evidence and unresolved fields

The four relevant OpenKIM items establish model identity, citations, species,
developers, checksums, and curated operability:

- [CHO `SM_584143153761_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_ChenowethVanDuinGoddard_2008_CHO__SM_584143153761_001)
- [ZnOH `SM_449472104549_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_RaymandVanDuinBaudin_2008_ZnOH__SM_449472104549_001)
- [RDX/CHNO `SM_107643900657_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_StrachanVanDuinChakraborty_2003_CHNO__SM_107643900657_001)
- [FeHO `SM_222964216001_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_AryanpourVanDuinKubicki_2010_FeHO__SM_222964216001_001)

For all four items:

- the official file list contains no `LICENSE`;
- the OpenKIM object metadata exposes no license field;
- the corresponding DataCite `rightsList` is empty;
- OpenKIM does not package every structure, input, QEq, and control file needed
  for the complete WaferQEq system.

There is also a custody-date inconsistency: `kimspec.edn` reports
`content-origin: LAMMPS package 29-Feb-2019`, which is not a valid date, while
`smspec.edn` reports simulator version `28 Feb 2019`. This requires an
authoritative correction or explanation.

## HNS provenance discrepancy

The frozen LAMMPS
[HNS README](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/HNS/README.txt)
assigns HNS pages 962--969 and identifier `SAND2014-15518J`. Authoritative
[Sandia publication records](https://www.sandia.gov/-athomps/publications/)
and [OSTI record 1496685](https://www.osti.gov/api/v1/records/1496685)
instead identify the HNS paper at page 878 with identifier
`SAND2014-15638PE`; page 962 corresponds to the PETN paper. HNS is therefore
both license-ineligible and provenance/applicability-ineligible until the
upstream citation is clarified.

## Written request

Proposed recipients:

- `developers@lammps.org`
- `support@openkim.org`

Subject:

`License and provenance confirmation for exact LAMMPS/OpenKIM ReaxFF assets`

Draft:

> We are preparing a reproducible research artifact that uses a frozen set of
> 25 files from LAMMPS release `stable_22Jul2025_update4`, commit
> `611ca3b7f8525ba802373b04f9e3d632d515f7e3`. We will attach the exact
> path, Git blob SHA-1, byte-count ledger. Before acquiring or redistributing
> the files or derived chemistry artifacts, could you please confirm:
>
> 1. Does LAMMPS's root GPL-2.0-only grant expressly cover every attached
>    parameter, QEq, structure, input, and control file?
> 2. Did the project receive authority from each contributor/rightsholder to
>    grant downstream redistribution for those exact files?
> 3. What is the precise distribution license for each of the four named
>    OpenKIM items? Can a LICENSE file and DataCite `rightsList` be added?
> 4. What are the correct HNS publication page and Sandia identifier?
> 5. Should the OpenKIM `29-Feb-2019` content-origin value be `28-Feb-2019`,
>    or does it have another intended meaning?
>
> Please scope the response to the attached immutable path/blob list. We will
> retain and hash the complete response as part of the artifact's provenance
> record.

## Acceptance receipt required by WaferQEq

An owner/legal reviewer must retain:

- the complete request and response bytes;
- SHA-256 of each message and attachment;
- exact 25-path/blob scope;
- respondent identity and authority;
- per-asset decision: `allowed`, `denied`, or `unresolved`;
- permitted actions: private acquisition, transformation, public source
  redistribution, and public derived-artifact redistribution;
- attribution/notice obligations;
- reviewer identity, date, and signed decision.

Any missing path, ambiguous scope, or unanswered rightsholder question remains
`unresolved` and keeps acquisition fail-closed.
