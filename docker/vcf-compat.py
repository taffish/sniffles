#!/usr/bin/env python3
"""Version-bound VCF serialization fix; never alter calling/genotyping logic."""
import hashlib
from pathlib import Path
import subprocess
import tempfile

PATCH_ID = 'taffish-sniffles-2.8.1-vcf-format-1'
PATCH_SHA256 = '0ff0d7a585843432819dc6b82eb63616700bc338a4c92ce72daf8d1c94e119e3'
HASHES = {
    'sniffles/vcf.py': (
        '4be08dec0b6d02b7db1024ccfa51e0760345c7b7cefd04451a8b7825c9b0e587',
        '3aae841c2d5629f13653dc21c99aa6cd3bd1c69a6ebaba2b744df82bd574653f'),
    'entrypoint_body': (
        '1ad7d78845fbb408d7b73c36d7ccbb5556d7d6487e5060ea0195597ba55a2496',
        'a422ee2d1e1f4a7f2ca77f424537f4a2c723a0fda579bcfb3f3bee354ce96a52'),
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def normalized(name, data):
    return b'\n'.join(data.splitlines()[1:]) if name == 'entrypoint_body' else data

def apply(root, prefix, site):
    patch = root/'vcf-compat.patch'
    require(sha(patch.read_bytes()) == PATCH_SHA256, 'VCF patch identity mismatch')
    paths = {'sniffles/vcf.py': site/'sniffles/vcf.py', 'entrypoint_body': prefix/'bin/sniffles'}
    originals = {name: path.read_bytes() for name, path in paths.items()}
    for name, data in originals.items():
        require(sha(normalized(name, data)) == HASHES[name][0], 'VCF preimage mismatch: '+name)
    # Prepare both files first; wrong source/patch/postimage never alters installed code.
    with tempfile.TemporaryDirectory(prefix='sniffles-vcf-patch-') as temporary:
        work = Path(temporary)
        names = {'sniffles/vcf.py': 'vcf.py', 'entrypoint_body': 'sniffles'}
        for name, data in originals.items():
            (work/names[name]).write_bytes(data)
        result = subprocess.run(['patch', '--batch', '--forward', '--fuzz=0', '-p1',
                                 '-d', str(work), '-i', str(patch.resolve())],
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        require(result.returncode == 0, 'VCF patch failed: '+result.stdout[-4000:])
        patched = {name: (work/names[name]).read_bytes() for name in paths}
        for name, data in patched.items():
            require(sha(normalized(name, data)) == HASHES[name][1], 'VCF postimage mismatch: '+name)
        for name, path in paths.items():
            path.write_bytes(patched[name])
    return dict(id=PATCH_ID, patch='vcf-compat.patch', sha256=PATCH_SHA256,
                changes={name: dict(before=pair[0], after=pair[1]) for name, pair in HASHES.items()})

def verify_record(root, record, originals):
    expected = dict(id=PATCH_ID, patch='vcf-compat.patch', sha256=PATCH_SHA256,
                    changes={name: dict(before=p[0], after=p[1]) for name, p in HASHES.items()})
    require(record == expected, 'VCF patch provenance mismatch')
    require(sha((root/'vcf-compat.patch').read_bytes()) == PATCH_SHA256, 'VCF patch identity mismatch')
    for name, (before, _) in HASHES.items():
        require(originals.get(name) == before, 'VCF original source identity mismatch: '+name)
