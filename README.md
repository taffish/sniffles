# taf-sniffles

> Validated release candidate, awaiting maintainer publication. A documented
> VCF-output compatibility patch is applied; this is not wholly unmodified upstream.

`taf-sniffles` packages [Sniffles2](https://github.com/fritzsedlazeck/Sniffles)
for TAFFISH: a command-line structural variant caller for long-read alignments.

Package identity:

- name / command / kind: `sniffles` / `taf-sniffles` / `tool`
- version: `2.8.1-r1`; image: `ghcr.io/taffish/sniffles:2.8.1-r1`
- upstream: `v2.8.1`, commit `684c7cb2f2f1d0a6dfe794617c661b1b7018c8c3`
- runtime: `Sniffles2, Version 2.8.1`
- native platforms: `linux/amd64`, `linux/arm64`
- packaging license: Apache-2.0; upstream software: MIT

## What This App Packages

The official PyPI wheel is installed with `--no-deps` into the
existing Conda/Python 3.10.15 substrate. Bioconda still has Sniffles 2.8.0 at
the time of this update, so only the application package source changes.
All 19 Python module files and the entry script body are first checked against
the fixed upstream tag; pip's interpreter shebang is normalized for this check.
Then a narrowly scoped, hash-locked VCF serialization patch is applied to
`vcf.py` and the entry script's genotype-mode output sample initialization.
The other 18 modules remain byte-identical. Original files, the patch and its
before/after identities are preserved; see VCF compatibility below.

Dependency packaging fixes: pin pysam 0.23.3 on both platforms because the newer
amd64 package lacked its notices. Rebuild pyspoa 0.3.2 from its fixed official
source with `spoa_optimize_for_native=OFF`, local checksum-verified SIMDe 0.7.6,
and upstream portable configuration options. The original arm64 Conda pyspoa
could import but crashed with SIGILL on a tiny consensus operation. No source
algorithm was changed. Original pyspoa/SPOA/SIMDe notices and source archives
are retained; this is not merely a Conda binary copy.

- Official wheel SHA256: `6aff8156f6d8be8ab4ff262d36f7cef953fa58a1881138a0da80d18192cc7cb0`.
- Official tag archive SHA256: `7e910caf8ce9226e5c2929a437e2a31ae16823cf0ec01bc2f79c4cd2b15c5dee`.
- Container base images are digest-pinned. Exact resolved Conda packages,
  source identities and notice inventories are retained under
  `/opt/sniffles/share/`; `conda-meta` remains available for audit.
- The old standard Action is replaced byte-for-byte with fresh `taf new` output.
  There are no application-specific workflow edits.

## Scope

Upstream interfaces include single-sample calling, VCF/VCF.gz,
SNF candidate output, multi-sample SNF merging, mosaic mode, CRAM/reference
input, known-variant genotyping, region selection and optional tandem-repeat BEDs.
The wrapper remains a two-line transparent command wrapper, not a new workflow.

This app does not provide read alignment, production datasets, reference
selection, clinical interpretation or a cohort workflow manager. Included
Samtools helpers can sort/index user files when explicitly requested.

Official optional integration review: Sniffles has one CLI entry script and no
GUI extra. The README links to the independent
[Sniffles2_plot](https://github.com/farhangus/Sniffles2_plot) companion, a CLI
that generates static plots, not an interactive GUI/service. It is not bundled:
its current separate project requires NumPy <2, while Sniffles requires >=2.2,
and no independent distribution license was found at reviewed commit
`b3841e21731ef6dd5f5f47181d37095b73eb5e4e`. Use a separately provisioned
plotting environment after checking that project's terms. This boundary is not
a claim that every upstream companion is included. No noVNC/GPU helper applies.

## Container Contents

- `sniffles` 2.8.1, Python 3.10.15, pysam, python-edlib, psutil, NumPy and pyspoa.
- `samtools` 1.22.1 and HTSlib `bgzip` / `tabix`.
- Two fixed optional tandem-repeat BED annotations, upstream README/setup
  metadata and original licenses in `/opt/sniffles/share/`.
- Offline engineering smoke helper; no reference/model downloader or runtime
  environment installer. Build caches, standalone SDK headers, static archives and
  Python standard-library tests are excluded from the final image.

## Installation

After this exact release is published and indexed:

```sh
taf update
taf install taf-sniffles-v2.8.1-r1
taf-sniffles-v2.8.1-r1 --help
```

The unversioned `taf-sniffles` alias follows the latest locally installed version;
use the exact command above when pinning an analysis.

## Usage

Run in a writable analysis directory with the inputs and their indexes:

```sh
taf-sniffles sniffles --input sample.bam --vcf sample.vcf --threads 8
taf-sniffles sniffles --input sample.bam --vcf sample.vcf.gz --snf sample.snf
taf-sniffles sniffles --input one.snf two.snf --vcf cohort.vcf
taf-sniffles sniffles --input sample.cram --reference reference.fa --vcf sample.vcf
taf-sniffles sniffles --input sample.bam --genotype-vcf known.vcf --vcf genotyped.vcf --sample-id CURRENT
taf-sniffles sniffles --input sample.bam --vcf mosaic.vcf --mosaic
taf-sniffles sniffles --input sample.bam --vcf regions.vcf --regions targets.bed
```

For an SNF TSV list, follow upstream's path/sample-ID format and keep the
referenced SNF files visible in the container. Do not assume SNF compatibility
across Sniffles versions. Known-site genotyping writes one newly genotyped
sample, named by `--sample-id` (default `SAMPLE`); it does not retain the old
input sample columns. Variant site fields and INFO are retained.

## Command Mode

`taf-sniffles --help` and `--version` are wrapper metadata. Use
`taf-sniffles -- --help`, `taf-sniffles -- --version`, or the explicit
`taf-sniffles sniffles ...` form for upstream options.

```sh
taf-sniffles samtools quickcheck sample.bam
taf-sniffles samtools faidx reference.fa
taf-sniffles bgzip -c sample.vcf > sample.vcf.gz
taf-sniffles tabix -p vcf sample.vcf.gz
```

## Inputs and Output Notes

BAM/CRAM must be coordinate-sorted with matching BAI/CSI/CRAI indexes.
CRAM needs its exact reference FASTA; supply `--reference` and prepare `.fai`
before a read-only mount to avoid index writes or remote reference resolution.
Contig identifiers must agree across alignments, reference and optional BEDs.

VCF contains called variants; SNF holds reusable intermediate candidates, not
a VCF. `.vcf.gz` output uses bgzip/indexing. Use a fresh filename unless
`--allow-overwrite` is deliberately intended.

Version 2.8.1 changes numeric `--minsvlen 50` into a strict minimum.
`--minsvlen '~50'` retains upstream refinement leeway and is the new default.
This is upstream behavior, not a packaging patch. Other fixes include forced
calling, DUP/VAF, ambiguous reference bases and temporary candidate placement;
see the [official release notes](https://github.com/fritzsedlazeck/Sniffles/releases/tag/v2.8.1).

## Resources, Databases, and Platform

The smallest bundled resource units are the two fixed optional BED files:

- `/opt/sniffles/share/annotations/human_GRCh38_no_alt_analysis_set.trf.bed`
- `/opt/sniffles/share/annotations/human_hs37d5.trf.bed`

Together these are about 14 MiB, included read-only with each image and reusable
by every ordinary user. Select a compatible one with `--tandem-repeats`;
omit that flag to disable, or supply an explicit custom BED path as override.
There is no automatic discovery, installation, background update or whole-family
download. A separate personal/system installer is N/A for these small bundled
units: they are already installed once per local image and need no root setup.
An inventory and Git blob identities bind them to the upstream source.

Reference FASTA and BAM/CRAM/VCF/SNF are user-selected project inputs, not a fixed
runtime database or model. A site administrator may prepare versioned inputs
and indexes once under e.g. `/srv/sniffles-inputs/<assembly-version>/`, retaining
source/license/checksum metadata. Ordinary users need directory traversal and
file read access, not write access. Private copies may live anywhere under the
user's home. This app neither acquires nor changes permissions on those inputs.
Download/helper/discovery controls are N/A for project-specific inputs; explicit
paths and read-only mounts are the manual reuse path. External resources retain
their own licenses, and choosing the scientifically correct reference is the
user's responsibility.

## Backend Usage and Capability Matrix

All three backends use the same CLI, need no GPU, and call offline.
The current working directory is writable output; optional external inputs are
bound read-only. For `/srv/sniffles-inputs` containing indexed `sample.bam`:

```sh
TAFFISH_CONTAINER_BACKEND=docker TAFFISH_DOCKER_RUN_ARGS="-v /srv/sniffles-inputs:/inputs:ro" taf-sniffles sniffles --input /inputs/sample.bam --vcf calls.vcf
TAFFISH_CONTAINER_BACKEND=podman TAFFISH_PODMAN_RUN_ARGS="-v /srv/sniffles-inputs:/inputs:ro" taf-sniffles sniffles --input /inputs/sample.bam --vcf calls.vcf
TAFFISH_CONTAINER_BACKEND=apptainer TAFFISH_APPTAINER_RUN_ARGS="--bind /srv/sniffles-inputs:/inputs:ro" taf-sniffles sniffles --input /inputs/sample.bam --vcf calls.vcf
```

These environment variables are optional site/run mount policy, not required
application runtime arguments. Linux amd64 and arm64 are native; macOS users
run Linux containers through Docker/Podman. Apptainer requires a Linux host.

| Capability | Docker | Podman | Apptainer |
| --- | --- | --- | --- |
| Current exact smoke | amd64: normal + read-only PASS | amd64/arm64: normal + read-only PASS | amd64: actual read-only SIF PASS |
| Read-only shared inputs, writable outputs | Actual ordinary-user wrapper PASS | Actual ordinary-user wrapper PASS on both native architectures | Actual ordinary-user wrapper PASS |
| GPU/GUI/service | N/A: CLI only | N/A: CLI only | N/A: CLI only |

## Runtime Write Map and Troubleshooting

- Temporary files use `/tmp` or an existing writable `--tmp-dir`. Missing
  `--tmp-dir` silently falls back to upstream's default; create it first.
- VCF/SNF/index outputs and temporary parts must be on writable work/scratch.
- Python bytecode is disabled; installed code, notices and annotations are
  read-only. No runtime chmod/chown, Docker VOLUME or fake bind marker is used.
- Missing indexes: prepare them on a writable copy before sharing.
- Reference mismatch: verify assembly identity, contigs and CRAM reference hash.
- Existing output: choose a new name; do not indiscriminately enable overwrite.
- Memory/runtime scale with data and cohort size; tiny smoke is not a resource
  estimate or accuracy benchmark.

## Testing

Full runtime smoke uses deterministic, wholly artificial alignments (no
downloaded reads): two deletion sizes distinguish soft/hard thresholds, with
SNF cohort, CRAM and known-variant genotyping paths. It also checks runtime
identity, dependencies, fixed source assets and preserved notices.
Each manifest item must run in an independent offline container. Build-time
checks are lightweight version/help, tiny dependency operations and asset
integrity; they do not launch the full calling/cohort suite during image builds.
The canonical GitHub Action builds natively on `ubuntu-24.04` for amd64 and
`ubuntu-24.04-arm` for arm64; it does not use QEMU.

The 2026-09-11 repaired candidate passes 126 exact fresh/offline checks (10
exist checks and 8 manifest tests per environment), 116 real-wrapper checks and
52 notice-integrity/failure-diagnostic probes. Both native architectures were
built with the canonical app-root context. Docker/Podman normal and read-only
proxies plus actual Apptainer SIF pass on native amd64; Podman normal/read-only
and wrapper pass on native arm64. The ordinary-user wrapper checks cover actual
read-only external BAM/CRAM/reference/BED inputs, writable outputs, space paths,
stdin, VCF/SNF/cohort/genotyping, compression/indexing, expected error exits,
unchanged inputs, output ownership and empty scratch after successful runs.

Image sizes: amd64 406,659,301 bytes; arm64 380,306,899 bytes. Runtime Conda
prefixes are about 315/269 MiB respectively, plus about 23 MiB of shared assets.
Download caches, standalone SDK/sysroot, compiler and build trees do not enter
the final image. Public package data/header interfaces in NumPy, pysam and
pybind11 (the latter about 1 MiB) are deliberately retained; this is not a full
development SDK. Original notices and fixed pyspoa/SPOA/SIMDe source archives
are also intentionally retained, not treated as disposable download cache.

The amd64 SIF SHA256 is
`0bc20ad46ff4bdeb7a10b3ae8106bc71363415cb7046cdddbe7b7906742d0892`.
Docker arm64 and Apptainer arm64 are not separately cross-validated: native
platform and Linux backend axes are independently covered, with no app-specific
backend/architecture coupling. Post-publication GitHub native builds, GHCR
publication and Index validation are separate gates, not claimed here.
Approved backend exception: none.
An arm64 Podman client interruption is retained as interrupted evidence; the
complete fresh rerun passed. Older unpatched VCF failures are retained separately.

### VCF Output Compatibility Patch

On deterministic artificial input, the normal VCF declares `GT:GQ:DR:DV:PS` and
writes five matching values. The subsequent `--genotype-vcf` output instead
declares `GT:GQ:DR:DV` but still writes e.g. `0/1:60:12:12:.`. HTSlib/pysam reject
it with `Incorrect number of FORMAT fields`. Upstream `rewrite_genotype()` uses
the base configuration format rather than its phase-aware output format; the
default `phase=True` and public store-true option do not provide a CLI disable
path. The same code pattern exists in 2.8.0, so this is a newly exposed existing
upstream defect, not evidence that 2.8.1 introduced this regression.

With maintainer approval, `taffish-sniffles-2.8.1-vcf-format-1` corrects the
phase-aware FORMAT, inserts a missing PS header and synchronizes the single
output sample column. It handles sites-only, single-sample and multi-sample
input headers, with and without a trailing newline. Calling, clustering,
genotype calculation, thresholds and the genotype value formatter are unchanged.

The auditable [patch](docker/vcf-compat.patch) is applied once with zero fuzz;
[the compatibility helper](docker/vcf-compat.py) rejects unexpected preimages,
patch bytes or postimages. Patch SHA256:
`0ff0d7a585843432819dc6b82eb63616700bc338a4c92ce72daf8d1c94e119e3`.
The original `vcf.py` and entry script are in
`/opt/sniffles/share/doc/sniffles/unpatched/`; the patch and exact before/after
module hashes are in `/opt/sniffles/share/source-provenance.json` and the
adjacent `vcf-compat.patch`. Runtime notice verification checks both patched
identities and unchanged modules. Do not describe this image as wholly
unmodified upstream. The upstream version string remains `2.8.1`.

Regression tests include 108 phased/unphased header/record combinations,
missing/null genotype boundaries, matched/fallback records, strict pysam
round-trips and actual CLI genotyping of synthetic sites-only/single/multi
inputs. Original site fields and computed genotype values are preserved.
No issue/PR has been sent upstream. Reassess/remove this version-bound patch
when a future upstream release fixes these output contracts.

## License and Citation

Packaging files: Apache-2.0. Sniffles software: MIT. The two annotation files are
byte-identical to pbsv commit `e13435fbf61424fa0947c1ac2aa90e9a54eac760` (2018),
whose original BSD-style three-clause license and patent disclaimer are retained
at `/opt/sniffles/share/licenses/pbsv-annotations/LICENSE`. This provenance
does not apply pbsv's later, changed software license to the historical files
and does not distribute the pbsv executable.

Conda component licenses, original notices and file hashes are preserved before
pruning caches in `/opt/sniffles/share/licenses/conda/`; this includes applicable
GCC runtime exceptions and the SQLite dedication. Wheel LICENSE/metadata,
Sniffles MIT text, annotation source, and CA package copyright are retained
separately. Use each component under its own terms.

pyspoa's top-level license includes an advertising acknowledgement clause and
is distinct from the embedded SPOA MIT license. This product includes software
developed by Oxford Nanopore Technologies Plc. Both original texts, SIMDe's
notice and complete fixed source archives are retained under `share/licenses`.

Cite Smolka et al., 2024, *Detection of mosaic and population-level structural
variants with Sniffles2*, DOI `10.1038/s41587-023-02024-y`; and Sedlazeck et al.,
2018, *Accurate detection of complex structural variations using single-molecule
sequencing*, DOI `10.1038/s41592-018-0001-7`.
