FROM mambaorg/micromamba:1.5.10-bookworm-slim

ARG SNIFFLES_VERSION=2.8.0
ARG PYTHON_VERSION=3.10.15
ARG SAMTOOLS_VERSION=1.22.1
ARG SNIFFLES_SOURCE_SHA256=b828d230124233cefe3f1fcdb725afdc14062908140d61d80b40a5039ace9a38

USER root

ENV DEBIAN_FRONTEND=noninteractive

RUN set -eux; \
    for attempt in 1 2 3 4 5; do \
      if apt-get -o Acquire::Retries=3 update \
       && apt-get -o Acquire::Retries=3 install -y --no-install-recommends \
            bash \
            ca-certificates \
            curl \
            gzip \
            grep \
            sed \
            tar; then \
        break; \
      fi; \
      if [ "${attempt}" = "5" ]; then exit 1; fi; \
      apt-get clean; \
      rm -rf /var/lib/apt/lists/*; \
      sleep 5; \
    done; \
    rm -rf /var/lib/apt/lists/*

USER mambauser

RUN micromamba install -y -n base \
      -c conda-forge \
      -c bioconda \
      "python=${PYTHON_VERSION}" \
      "sniffles=${SNIFFLES_VERSION}" \
      "samtools=${SAMTOOLS_VERSION}" \
 && micromamba clean -a -y

ENV PATH=/opt/conda/bin:${PATH}
ENV PYTHONNOUSERSITE=1

USER root

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

WORKDIR /tmp/build

RUN set -eux; \
    curl --retry 5 --retry-delay 2 --retry-all-errors -fsSL \
      "https://github.com/fritzsedlazeck/Sniffles/archive/refs/tags/v${SNIFFLES_VERSION}.tar.gz" \
      -o sniffles.tar.gz; \
    echo "${SNIFFLES_SOURCE_SHA256}  sniffles.tar.gz" | sha256sum -c -; \
    mkdir -p source; \
    tar -xzf sniffles.tar.gz -C source --strip-components=1; \
    mkdir -p /opt/sniffles/share/doc/sniffles /opt/sniffles/share/licenses/sniffles /opt/sniffles/share/annotations /opt/sniffles/share/testdata; \
    cp -a source/README.md source/setup.cfg source/pyproject.toml /opt/sniffles/share/doc/sniffles/; \
    cp -a source/LICENSE /opt/sniffles/share/licenses/sniffles/LICENSE; \
    cp -a source/annotations/*.bed source/annotations/source.txt /opt/sniffles/share/annotations/; \
    { \
      printf "upstream_repo=https://github.com/fritzsedlazeck/Sniffles\n"; \
      printf "upstream_tag=v%s\n" "${SNIFFLES_VERSION}"; \
      printf "source_url=https://github.com/fritzsedlazeck/Sniffles/archive/refs/tags/v%s.tar.gz\n" "${SNIFFLES_VERSION}"; \
      printf "source_sha256=%s\n" "${SNIFFLES_SOURCE_SHA256}"; \
      printf "runtime_package=bioconda::sniffles=%s\n" "${SNIFFLES_VERSION}"; \
      printf "python=%s\n" "${PYTHON_VERSION}"; \
      printf "samtools=%s\n" "${SAMTOOLS_VERSION}"; \
      printf "optional_annotations=source/annotations/*.bed from upstream source archive\n"; \
    } > /opt/sniffles/share/doc/sniffles/source.txt; \
    rm -rf /tmp/build

RUN set -eux; \
    cat > /opt/sniffles/share/testdata/make_minimal_bam.py <<'PY'
import sys
import pysam

out_path = sys.argv[1]
header = {
    "HD": {"VN": "1.6", "SO": "coordinate"},
    "SQ": [{"SN": "chr1", "LN": 200000}],
}

with pysam.AlignmentFile(out_path, "wb", header=header) as out:
    for index, start in enumerate([1000, 5000, 9000, 13000]):
        read = pysam.AlignedSegment()
        read.query_name = f"taf_smoke_read_{index}"
        read.query_sequence = "A" * 2000
        read.flag = 0
        read.reference_id = 0
        read.reference_start = start
        read.mapping_quality = 60
        read.cigar = [(0, 2000)]
        read.query_qualities = pysam.qualitystring_to_array("I" * 2000)
        out.write(read)

pysam.index(out_path)
PY

RUN set -eux; \
    sniffles --version 2>&1 | grep -Fx "Sniffles2, Version ${SNIFFLES_VERSION}" >/dev/null; \
    sniffles --help 2>&1 | grep -F "Sniffles2: A fast structural variant (SV) caller" >/dev/null; \
    sniffles --help 2>&1 | grep -F -- "--input SORTED_INPUT.bam" >/dev/null; \
    sniffles --help 2>&1 | grep -F -- "--vcf OUTPUT.vcf" >/dev/null; \
    sniffles --help 2>&1 | grep -F -- "--mosaic" >/dev/null; \
    sniffles --expert-help 2>&1 | grep -F -- "--tandem-repeats" >/dev/null; \
    python -c 'import importlib.metadata as md; assert md.version("sniffles") == "2.8.0"; import sniffles, pysam, edlib, psutil, numpy, spoa; print(md.version("pysam"), md.version("edlib"), md.version("psutil"), md.version("numpy"), md.version("pyspoa"))'; \
    python --version 2>&1 | grep -F "Python ${PYTHON_VERSION}" >/dev/null; \
    samtools --version 2>&1 | grep -F "samtools ${SAMTOOLS_VERSION}" >/dev/null; \
    bgzip --help 2>&1 | grep -F "Version: 1." >/dev/null; \
    tabix --help 2>&1 | grep -F "Version: 1." >/dev/null

RUN set -eux; \
    tmp=/tmp/taf-sniffles-call; \
    rm -rf "${tmp}"; \
    mkdir -p "${tmp}"; \
    python /opt/sniffles/share/testdata/make_minimal_bam.py "${tmp}/reads.bam"; \
    cd "${tmp}"; \
    samtools quickcheck reads.bam; \
    sniffles --input reads.bam --vcf calls.vcf --threads 1 --minsupport 1 --all-contigs > run.log 2>&1; \
    test -s calls.vcf; \
    grep -F "##fileformat=VCFv4.2" calls.vcf >/dev/null; \
    grep -F "##source=Sniffles2_${SNIFFLES_VERSION}" calls.vcf >/dev/null; \
    grep -F "#CHROM" calls.vcf >/dev/null; \
    grep -F "Wrote 0 called SVs to calls.vcf" run.log >/dev/null; \
    rm -rf "${tmp}"

RUN set -eux; \
    tmp=/tmp/taf-sniffles-snf; \
    rm -rf "${tmp}"; \
    mkdir -p "${tmp}"; \
    python /opt/sniffles/share/testdata/make_minimal_bam.py "${tmp}/reads.bam"; \
    cd "${tmp}"; \
    sniffles --input reads.bam --snf sample.snf --threads 1 --minsupport 1 --all-contigs > run.log 2>&1; \
    test -s sample.snf; \
    grep -F "Running Sniffles2, build ${SNIFFLES_VERSION}" run.log >/dev/null; \
    rm -rf "${tmp}"

WORKDIR /root

ENV TAFFISH_ENV=TAFFISH
ENV TAFFISH_NAME=sniffles
