sniffles 2.8.1-r1

Purpose:
  Call structural variants from sorted, indexed long-read BAM/CRAM alignments.

Usage:
  taf-sniffles sniffles --input sample.bam --vcf sample.vcf --threads 8
  taf-sniffles -- --help
  taf-sniffles sniffles --expert-help

Common tasks:
  Make reusable candidates:
    taf-sniffles sniffles --input sample.bam --snf sample.snf --threads 8
  Combine samples (SNF files must come from compatible Sniffles versions):
    taf-sniffles sniffles --input one.snf two.snf --vcf cohort.vcf
  Use CRAM and the exact matching reference:
    taf-sniffles sniffles --input sample.cram --reference reference.fa --vcf sample.vcf
  Include rare/mosaic calls only when appropriate for your analysis:
    taf-sniffles sniffles --input sample.bam --vcf mosaic.vcf --mosaic
  Check an alignment; compress and index a VCF:
    taf-sniffles samtools quickcheck sample.bam
    taf-sniffles bgzip -c sample.vcf > sample.vcf.gz
    taf-sniffles tabix -p vcf sample.vcf.gz

Required inputs:
  BAM/CRAM must be coordinate-sorted with a matching BAI/CSI/CRAI.
  Reference FASTA must match the alignments and have an existing .fai index.
  For shared read-only input, prepare all indexes before mounting the directory.
  The current directory is mounted; use relative paths there, or bind other paths.

Common options:
  --threads N: CPU workers; choose for your allocation.
  --minsvlen 50: strict minimum length in 2.8.1.
  --minsvlen '~50': allow upstream's length-refinement leeway (the new default).
  --minsupport N or auto: minimum support; select for your experiment.
  --tmp-dir DIR: existing writable scratch; a missing directory falls back to /tmp.
  --regions regions.bed: restrict the calling region.
  --reference reference.fa: CRAM decoding and explicit allele sequence output.
  --tandem-repeats FILE: optional BED matching your reference build.
  --allow-overwrite: replace existing output deliberately; otherwise use a new name.

Key outputs:
  --vcf: variant calls, optionally .vcf.gz with its index.
  --snf: candidate records for subsequent multi-sample calling, not a VCF.

Bundled optional annotations:
  Select only the matching assembly; these are already available to every user:
  /opt/sniffles/share/annotations/human_GRCh38_no_alt_analysis_set.trf.bed
  /opt/sniffles/share/annotations/human_hs37d5.trf.bed
  Pass one with --tandem-repeats; omit the option to disable. No download is needed.

Backend-specific use:
  Work in a writable output directory containing sample.bam and its index:
  Docker:    TAFFISH_CONTAINER_BACKEND=docker taf-sniffles sniffles --input sample.bam --vcf calls.vcf
  Podman:    TAFFISH_CONTAINER_BACKEND=podman taf-sniffles sniffles --input sample.bam --vcf calls.vcf
  Apptainer: TAFFISH_CONTAINER_BACKEND=apptainer taf-sniffles sniffles --input sample.bam --vcf calls.vcf
  Share administrator-prepared inputs from /srv/sniffles-inputs read-only:
  Docker:
    TAFFISH_CONTAINER_BACKEND=docker TAFFISH_DOCKER_RUN_ARGS="-v /srv/sniffles-inputs:/inputs:ro" taf-sniffles sniffles --input /inputs/sample.bam --vcf calls.vcf
  Podman:
    TAFFISH_CONTAINER_BACKEND=podman TAFFISH_PODMAN_RUN_ARGS="-v /srv/sniffles-inputs:/inputs:ro" taf-sniffles sniffles --input /inputs/sample.bam --vcf calls.vcf
  Apptainer:
    TAFFISH_CONTAINER_BACKEND=apptainer TAFFISH_APPTAINER_RUN_ARGS="--bind /srv/sniffles-inputs:/inputs:ro" taf-sniffles sniffles --input /inputs/sample.bam --vcf calls.vcf
  Linux amd64/arm64 images are native. Apptainer requires Linux, not macOS;
  on macOS use Docker or Podman. Keep shared inputs read-only, outputs writable.

Immediate notes:
  Genotype known sites: taf-sniffles sniffles --input sample.bam --genotype-vcf known.vcf --vcf genotyped.vcf --sample-id CURRENT
  This writes one newly genotyped sample (default SAMPLE), not the old input samples.
  Calling is offline. Provide CRAM references explicitly to avoid remote resolution.
  No GPU or graphical interface is needed. Start with a new output filename.
  A missing index, mismatched contig names or an unwritable output/scratch can fail.

More help:
  taf-sniffles sniffles --help
  https://github.com/taffish/sniffles

Wrapper options:
  taf-sniffles --help       Show this TAFFISH help.
  taf-sniffles --version    Show TAFFISH wrapper version.
  taf-sniffles --compile    Print the generated wrapper shell.
  taf-sniffles -- --version Show the upstream version.
