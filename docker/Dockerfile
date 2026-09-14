FROM mambaorg/micromamba:1.5.10-bookworm-slim@sha256:e3797091302382ea841498bc93a7b0a50f7c1448333d5e946d2d1608d0c5f43d AS build

USER root
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV DEBIAN_FRONTEND=noninteractive
ARG SNIFFLES_VERSION=2.8.1
ARG PYTHON_VERSION=3.10.15
ARG SAMTOOLS_VERSION=1.22.1
ARG SNIFFLES_SOURCE_SHA256=7e910caf8ce9226e5c2929a437e2a31ae16823cf0ec01bc2f79c4cd2b15c5dee
ARG SNIFFLES_WHEEL_SHA256=6aff8156f6d8be8ab4ff262d36f7cef953fa58a1881138a0da80d18192cc7cb0
RUN apt-get -o Acquire::Retries=3 update \
 && apt-get -o Acquire::Retries=3 install -y --no-install-recommends ca-certificates curl build-essential cmake \
 && rm -rf /var/lib/apt/lists/*

# Keep the existing Conda/Python substrate. Only Sniffles uses the official
# fixed wheel while Bioconda's recipe is still at 2.8.0; never overlay two copies.
RUN micromamba create -y -p /opt/sniffles/conda -c conda-forge -c bioconda \
      --strict-channel-priority "python=${PYTHON_VERSION}" "samtools=${SAMTOOLS_VERSION}" \
      "pysam=0.23.3" "python-edlib=1.3.9.post1" "psutil=7.2.2" "numpy=2.2.6" "pybind11=2.13.6" pip
ENV PATH=/opt/sniffles/conda/bin:${PATH}
ENV PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
COPY docker/build-pyspoa.sh /tmp/build-pyspoa.sh
RUN bash /tmp/build-pyspoa.sh
RUN apt-get -o Acquire::Retries=3 update \
 && apt-get -o Acquire::Retries=3 install -y --no-install-recommends patch \
 && rm -rf /var/lib/apt/lists/*
COPY docker/conda-licenses.py docker/source-assets.py docker/sniffles-smoke.py /opt/sniffles/share/
COPY docker/vcf-compat.py docker/vcf-compat.patch docker/test-vcf-compat.py /opt/sniffles/share/
COPY docker/pbsv-annotations-LICENSE /tmp/pbsv-annotations-LICENSE
WORKDIR /tmp/build
RUN set -eux; \
    curl --retry 5 --retry-all-errors -fsSL \
      "https://github.com/fritzsedlazeck/Sniffles/archive/refs/tags/v${SNIFFLES_VERSION}.tar.gz" -o source.tar.gz; \
    curl --retry 5 --retry-all-errors -fsSL \
      "https://files.pythonhosted.org/packages/ff/a2/6662f4332d83c2a0e676defc98f5df9e0e71997960ed647b622107c19ccc/sniffles-${SNIFFLES_VERSION}-py3-none-any.whl" \
      -o "sniffles-${SNIFFLES_VERSION}-py3-none-any.whl"; \
    echo "${SNIFFLES_SOURCE_SHA256}  source.tar.gz" | sha256sum -c -; \
    echo "${SNIFFLES_WHEEL_SHA256}  sniffles-${SNIFFLES_VERSION}-py3-none-any.whl" | sha256sum -c -; \
    mkdir source; tar -xzf source.tar.gz -C source --strip-components=1; \
    python /opt/sniffles/share/source-assets.py prepare; \
    python -m pip install --no-cache-dir --no-deps "sniffles-${SNIFFLES_VERSION}-py3-none-any.whl"; \
    python /opt/sniffles/share/source-assets.py apply-compat; \
    python /opt/sniffles/share/test-vcf-compat.py --patch-build; \
    python -m pip check; \
    micromamba env export -p /opt/sniffles/conda --explicit > /opt/sniffles/share/conda-explicit.txt; \
    python /opt/sniffles/share/conda-licenses.py collect; \
    sha256sum /opt/sniffles/share/licenses/conda/inventory.json > /opt/sniffles/share/conda-inventory.sha256; \
    cp -a /usr/share/doc/ca-certificates /opt/sniffles/share/licenses/ca-certificates; \
    python /opt/sniffles/share/sniffles-smoke.py buildtime

# Collect original notices BEFORE pruning build-only files. Keep runtime data,
# Python modules and conda-meta; do not remove upstream analysis functionality.
RUN set -eux; \
    rm -rf /opt/sniffles/conda/include /opt/sniffles/conda/share/man \
      /opt/sniffles/conda/share/info /opt/sniffles/conda/compiler_compat; \
    find /opt/sniffles/conda -maxdepth 1 -type d -name '*-conda-linux-gnu' -exec rm -rf '{}' +; \
    find /opt/sniffles/conda -type f -name '*.a' -delete; \
    find /opt/sniffles/conda -type d -name __pycache__ -prune -exec rm -rf '{}' +; \
    rm -rf /opt/sniffles/conda/lib/python3.10/test; \
    python /opt/sniffles/share/sniffles-smoke.py buildtime

FROM debian:bookworm-slim@sha256:88200866dfff7ea7f5cbcb6ec7c8a701889efe6fe859fe64d6990e4b07ea4171
COPY --from=build /opt/sniffles /opt/sniffles
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
ENV PATH=/opt/sniffles/conda/bin:${PATH}
ENV PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
ENV TAFFISH_ENV=TAFFISH TAFFISH_NAME=sniffles
WORKDIR /tmp
# QEMU-friendly checks only; full calling/cohort/CRAM tests are runtime smoke.
RUN python /opt/sniffles/share/sniffles-smoke.py buildtime
