#!/bin/bash
# Build the unmodified upstream sources with portable compiler configuration.
set -euo pipefail
mkdir -p /tmp/pyspoa-build-source /tmp/simde-source /tmp/pyspoa-wheels
curl --retry 5 --retry-all-errors -fsSL https://files.pythonhosted.org/packages/1d/d5/6dcb9ae756ef7ad1debff56fd30af8c4806cd68dd747f7fd51d5bad85fc5/pyspoa-0.3.2.tar.gz -o /tmp/pyspoa-0.3.2.tar.gz
curl --retry 5 --retry-all-errors -fsSL https://github.com/simd-everywhere/simde/archive/refs/tags/v0.7.6.tar.gz -o /tmp/simde-v0.7.6.tar.gz
echo '91523a01e2c579acc9fa0423ff4a96912c57c456c876ac08168bab92befbc781  /tmp/pyspoa-0.3.2.tar.gz' | sha256sum -c -
echo 'c63e6c61392e324728da1c7e5de308cb31410908993a769594f5e21ff8de962b  /tmp/simde-v0.7.6.tar.gz' | sha256sum -c -
tar -xzf /tmp/pyspoa-0.3.2.tar.gz -C /tmp/pyspoa-build-source --strip-components=1
tar -xzf /tmp/simde-v0.7.6.tar.gz -C /tmp/simde-source --strip-components=1
cmake -S /tmp/pyspoa-build-source/src -B /tmp/pyspoa-build \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
  -DCMAKE_CXX_COMPILER=/usr/bin/g++ -DCMAKE_CXX_FLAGS= \
  -Dspoa_optimize_for_native=OFF -Dspoa_optimize_for_portability=OFF \
  -Dspoa_use_simde=ON -Dspoa_use_simde_nonvec=ON -Dspoa_use_simde_openmp=ON \
  -Dspoa_build_tests=OFF -Dspoa_build_exe=OFF -Dspoa_install=OFF \
  -DFETCHCONTENT_SOURCE_DIR_SIMDE=/tmp/simde-source -DFETCHCONTENT_FULLY_DISCONNECTED=ON
cmake --build /tmp/pyspoa-build --parallel 2
cd /tmp/pyspoa-build-source
CC=/usr/bin/gcc CXX=/usr/bin/g++ libspoa=/tmp/pyspoa-build/lib/libspoa.a \
  python -m pip wheel --no-deps --no-build-isolation --no-cache-dir . -w /tmp/pyspoa-wheels
python -m pip install --no-deps --no-cache-dir /tmp/pyspoa-wheels/pyspoa-0.3.2-*.whl
mkdir -p /opt/sniffles/share/licenses/pyspoa /opt/sniffles/share/licenses/simde
cp LICENSE /opt/sniffles/share/licenses/pyspoa/LICENSE
cp src/LICENSE /opt/sniffles/share/licenses/pyspoa/spoa-LICENSE
cp /tmp/simde-source/COPYING /opt/sniffles/share/licenses/simde/COPYING
# Retain complete fixed source archives, including original file-level notices.
cp /tmp/pyspoa-0.3.2.tar.gz /opt/sniffles/share/licenses/pyspoa/
cp /tmp/simde-v0.7.6.tar.gz /opt/sniffles/share/licenses/simde/
cp /tmp/pyspoa-build/CMakeCache.txt /opt/sniffles/share/licenses/pyspoa/
sha256sum /opt/sniffles/share/licenses/pyspoa/* /opt/sniffles/share/licenses/simde/* \
  > /opt/sniffles/share/pyspoa-assets.sha256
python -u -c 'import spoa; assert spoa.poa(["ACGT", "ACGT"])[0] == "ACGT"; print("PASS portable pyspoa consensus")'
