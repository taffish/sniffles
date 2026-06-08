taf-sniffles 2.8.0-r1

TAFFISH wrapper for Sniffles2, a long-read structural variant caller for
PacBio and Oxford Nanopore alignments.

Usage:
  taf-sniffles [TAF-APP-OPTION]
  taf-sniffles -- [SNIFFLES-OPTION...]
  taf-sniffles sniffles [SNIFFLES-OPTION...]
  taf-sniffles samtools [SAMTOOLS-ARGS...]

TAF app options:
  -h, --help       Show this help text
  -v, --version    Show the TAFFISH package version
  --compile        Print the generated runner
  --               Stop parsing TAFFISH wrapper options

Upstream help:
  taf-sniffles -- --help
  taf-sniffles -- --expert-help
  taf-sniffles -- --version
  taf-sniffles sniffles --help

Recommended Sniffles calls:
  taf-sniffles -- --input sample.bam --vcf sample.vcf --threads 8
  taf-sniffles -- --input sample.bam --vcf sample.vcf.gz --threads 8
  taf-sniffles -- --input sample.bam --snf sample.snf --threads 8
  taf-sniffles -- --input sample.bam --vcf sample.vcf --snf sample.snf --threads 8
  taf-sniffles -- --input sample.bam --vcf mosaic.vcf --mosaic --threads 8
  taf-sniffles -- --input sample.bam --genotype-vcf known.vcf --vcf genotyped.vcf

Population calling:
  taf-sniffles -- --input sample1.bam --snf sample1.snf
  taf-sniffles -- --input sample2.bam --snf sample2.snf
  taf-sniffles -- --input sample1.snf sample2.snf --vcf cohort.vcf

  Or use a TSV sample list accepted by upstream Sniffles:
    taf-sniffles -- --input snf_files.tsv --vcf cohort.vcf

Optional companion commands:
  taf-sniffles samtools quickcheck sample.bam
  taf-sniffles bgzip -c sample.vcf > sample.vcf.gz
  taf-sniffles tabix -p vcf sample.vcf.gz

Common upstream options:
  -i, --input IN...        Sorted and indexed BAM/CRAM, or SNF files/list
  -v, --vcf OUT.vcf        VCF output; .vcf.gz triggers bgzip and tabix index
  --snf OUT.snf            Candidate file for later multi-sample calling
  --reference ref.fa       Reference FASTA, needed to emit deletion sequences
  --regions regions.bed    Restrict calling to BED intervals
  --mosaic                 Mosaic/somatic-like SV mode
  --genotype-vcf known.vcf Force-call/genotype known SVs
  --tandem-repeats bed     Optional tandem-repeat annotation BED
  --threads N              Parallel threads; default upstream value is 4
  --all-contigs            Include short contigs that are otherwise skipped

Packaged commands and resources:
  sniffles   Sniffles2 2.8.0
  samtools   Samtools 1.22.1 helper for BAM/CRAM checks
  bgzip      HTSlib compression helper
  tabix      HTSlib indexing helper
  python     Python 3.10.15 runtime with pysam, edlib, psutil, numpy, pyspoa/spoa

  Optional upstream tandem-repeat BED files are available under:
    /opt/sniffles/share/annotations/

Notes:
  - This app calls sniffles by default.
  - Because most upstream Sniffles options start with '-', ordinary Sniffles
    runs should use the -- form shown above.
  - Inputs should be coordinate-sorted and indexed BAM/CRAM files from long-read
    aligners such as minimap2 or ngmlr.
  - CRAM input normally needs the matching reference FASTA to be available.
  - This app does not align reads, sort/index BAMs for production data, provide
    reference genomes, or bundle cohort-specific reference resources.
  - Smoke tests create a tiny indexed BAM and verify VCF/SNF write paths. They
    do not benchmark structural variant sensitivity on production datasets.

Container:
  image: ghcr.io/taffish/sniffles:2.8.0-r1
  supported native platforms: linux/amd64, linux/arm64
  supported backends: apptainer, podman, docker

License:
  TAFFISH app packaging: Apache-2.0.
  Upstream software: MIT.
  Bundled components, data, models, and external resources keep their own
  license terms.

Upstream:
  project: Sniffles2
  source:  https://github.com/fritzsedlazeck/Sniffles
  release: https://github.com/fritzsedlazeck/Sniffles/releases/tag/v2.8.0
  docs:    https://github.com/fritzsedlazeck/Sniffles#readme
