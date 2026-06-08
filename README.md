# taf-sniffles

`taf-sniffles` packages Sniffles2 `2.8.0-r1`, a structural variant caller for long-read PacBio and Oxford Nanopore alignments.

Package identity:

- name: `sniffles`
- command: `taf-sniffles`
- kind: `tool`
- TAFFISH version: `2.8.0-r1`
- container image: `ghcr.io/taffish/sniffles:2.8.0-r1`
- upstream release/tag: `v2.8.0`
- runtime version string: `Sniffles2, Version 2.8.0`
- native container platforms: `linux/amd64`, `linux/arm64`
- upstream license: MIT
- source archive SHA256: `b828d230124233cefe3f1fcdb725afdc14062908140d61d80b40a5039ace9a38`

## What Is Included

This app installs Sniffles2 from Bioconda with the upstream-recommended Python `3.10.15` runtime. The image includes:

- `sniffles` `2.8.0`
- `python` `3.10.15`
- Python runtime libraries required by Sniffles, including `pysam`, `edlib`, `psutil`, `numpy`, and `pyspoa` (imported as `spoa`)
- `samtools` `1.22.1`
- HTSlib companion tools such as `bgzip` and `tabix`
- upstream README, license, setup metadata, and optional tandem-repeat BED annotations under `/opt/sniffles/share/annotations`

The tandem-repeat BED files are small upstream resources, not a required database. Real analyses still need user-supplied reference genomes and sorted/indexed long-read alignments.

## Command Mode

`taf-sniffles --help` prints the TAFFISH app help. Use `taf-sniffles -- --help` or `taf-sniffles sniffles --help` for upstream Sniffles help.

Most Sniffles options begin with `-`, so the clearest default-command form is:

```sh
taf-sniffles -- --input sample.bam --vcf sample.vcf --threads 8
```

Command mode is also available for explicit container commands:

```sh
taf-sniffles sniffles --version
taf-sniffles samtools quickcheck sample.bam
taf-sniffles bgzip -c sample.vcf > sample.vcf.gz
taf-sniffles tabix -p vcf sample.vcf.gz
```

## Common Workflows

Single-sample germline SV calling:

```sh
taf-sniffles -- --input sample.bam --vcf sample.vcf --threads 8
```

Compressed VCF output:

```sh
taf-sniffles -- --input sample.bam --vcf sample.vcf.gz --threads 8
```

Create an SNF candidate file for later population calling:

```sh
taf-sniffles -- --input sample.bam --snf sample.snf --threads 8
```

Create both VCF and SNF:

```sh
taf-sniffles -- --input sample.bam --vcf sample.vcf --snf sample.snf --threads 8
```

Multi-sample calling from SNF files:

```sh
taf-sniffles -- --input sample1.snf sample2.snf sample3.snf --vcf cohort.vcf
```

Multi-sample calling from a TSV sample list:

```sh
taf-sniffles -- --input snf_files.tsv --vcf cohort.vcf
```

Mosaic or somatic-like SV calling:

```sh
taf-sniffles -- --input sample.bam --vcf mosaic.vcf --mosaic --threads 8
```

Force-calling or genotyping known SVs:

```sh
taf-sniffles -- --input sample.bam --genotype-vcf known_svs.vcf --vcf genotyped.vcf
```

Use a reference FASTA to emit deletion sequences:

```sh
taf-sniffles -- --input sample.bam --vcf sample.vcf --reference reference.fa
```

Restrict calls to BED regions:

```sh
taf-sniffles -- --input sample.bam --vcf sample.vcf --regions targets.bed
```

Use an optional tandem-repeat annotation BED:

```sh
taf-sniffles -- --input sample.bam --vcf sample.vcf \
  --tandem-repeats /opt/sniffles/share/annotations/human_GRCh38_no_alt_analysis_set.trf.bed
```

## Inputs and Outputs

Sniffles expects coordinate-sorted and indexed long-read BAM or CRAM files for single-sample calling. The alignments usually come from tools such as minimap2 or ngmlr. CRAM input may require the matching reference FASTA to be visible inside the container.

Main outputs are:

- VCF or VCF.gz structural variant calls
- optional SNF files for later multi-sample calling
- tabix indexes for compressed VCF outputs

## Boundaries

This app packages the Sniffles2 runtime. It does not align reads, sort or index production BAMs, create reference indexes, provide reference genomes, perform read QC, phase samples, annotate variants, or manage large cohorts for the user.

The image includes `samtools`, `bgzip`, and `tabix` as small companion helpers because Sniffles workflows naturally touch indexed BAM/CRAM and VCF.gz files. These helpers do not turn the app into a full alignment or variant-processing toolkit.

Smoke tests cover version/help, expert-help, Python dependency imports, Samtools/HTSlib helper availability, a synthetic indexed-BAM to VCF path, a synthetic indexed-BAM to SNF path, and bundled documentation/annotation presence. They are container/runtime checks, not a scientific benchmark for SV sensitivity or precision.

## License Boundary

The TAFFISH app packaging files are licensed under Apache-2.0. The packaged upstream Sniffles2 software is covered by: MIT. Bundled third-party components, datasets, models, and external resources keep their own license terms.

## Upstream

- Upstream repository: <https://github.com/fritzsedlazeck/Sniffles>
- Upstream release: <https://github.com/fritzsedlazeck/Sniffles/releases/tag/v2.8.0>
- Upstream documentation: <https://github.com/fritzsedlazeck/Sniffles#readme>
- Upstream license: MIT

Citation:

- Smolka M, Paulin LF, Grochowski CM, Horner DW, Mahmoud M, Behera S, Gandhi M, Hong K, Pehlivan D, Hsieh P, Beck CR, Carvalho CMB, Rogers J, Lupski JR, Korbel JO, Sedlazeck FJ. Detection of mosaic and population-level structural variants with Sniffles2. DOI: `10.1038/s41587-023-02024-y`.
- Sedlazeck FJ et al. Accurate detection of complex structural variations using single-molecule sequencing. DOI: `10.1038/s41592-018-0001-7`.
