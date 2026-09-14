#!/usr/bin/env python3
"""Preserve fixed upstream assets and check their identity without runtime writes."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import importlib.util

ROOT = Path('/opt/sniffles/share')
PREFIX = Path('/opt/sniffles/conda')
VERSION = '2.8.1'
ANNOTATIONS = {
    'human_GRCh38_no_alt_analysis_set.trf.bed': 'b163994691d98791c12819aca661a3eba1d285b4',
    'human_hs37d5.trf.bed': '6339ff6086b4ed2ddfa4f41d9f982042db473407',
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def compat():
    spec = importlib.util.spec_from_file_location('vcf_compat', ROOT/'vcf-compat.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def prepare():
    source = Path('source')
    wheel = Path(f'sniffles-{VERSION}-py3-none-any.whl')
    files = []
    def keep(data, relative):
        target = ROOT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        files.append(dict(path=relative, bytes=len(data), sha256=sha(data)))
    modules = {}
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.startswith('sniffles/') and name.endswith('.py'):
                data = archive.read(name)
                require(data == (source/'src'/name).read_bytes(), f'wheel/tag mismatch: {name}')
                modules[name] = sha(data)
            elif name.endswith('.data/scripts/sniffles'):
                body = b'\n'.join(archive.read(name).splitlines()[1:])
                require(body == b'\n'.join((source/'src/sniffles/sniffles').read_bytes().splitlines()[1:]),
                        'wheel/tag entry point differs beyond shebang')
                modules['entrypoint_body'] = sha(body)
            elif name.endswith(('/LICENSE', '/METADATA', '/WHEEL', '/RECORD')):
                keep(archive.read(name), 'licenses/sniffles/wheel/' + name.rsplit('/', 1)[1])
    require(len(modules) == 20, 'unexpected upstream wheel module inventory')
    for name in ['vcf.py', 'sniffles']:
        keep((source/'src/sniffles'/name).read_bytes(), 'doc/sniffles/unpatched/'+name)
    keep((source/'LICENSE').read_bytes(), 'licenses/sniffles/LICENSE')
    for name in ['README.md', 'setup.cfg', 'pyproject.toml']:
        keep((source/name).read_bytes(), 'doc/sniffles/'+name)
    for name, blob in ANNOTATIONS.items():
        data = (source/'annotations'/name).read_bytes()
        require(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest() == blob,
                'annotation does not match original 2018 pbsv asset: '+name)
        keep(data, 'annotations/'+name)
    keep((source/'annotations/source.txt').read_bytes(), 'annotations/source.txt')
    license_data = Path('/tmp/pbsv-annotations-LICENSE').read_bytes()
    require(sha(license_data) == 'e831914d661f725d082132c2a5edb8c647ea5ca351a3d66becb5ae824ea246f0',
            'original pbsv annotation license mismatch')
    keep(license_data, 'licenses/pbsv-annotations/LICENSE')
    provenance = dict(upstream_tag='v2.8.1', upstream_commit='684c7cb2f2f1d0a6dfe794617c661b1b7018c8c3',
        wheel_sha256=sha(wheel.read_bytes()), source_sha256=sha(Path('source.tar.gz').read_bytes()),
        annotation_source_commit='e13435fbf61424fa0947c1ac2aa90e9a54eac760',
        annotation_source_repo='https://github.com/PacificBiosciences/pbsv',
        annotation_git_blobs=ANNOTATIONS, installed_modules=modules, files=files)
    (ROOT/'source-provenance.json').write_text(json.dumps(provenance, indent=2, sort_keys=True)+'\n')

def apply_compat():
    import sniffles
    provenance = json.loads((ROOT/'source-provenance.json').read_text())
    require('compatibility_patch' not in provenance, 'VCF patch already recorded')
    site = Path(sniffles.__file__).parent.parent
    check_modules(provenance['installed_modules'], site)
    provenance['compatibility_patch'] = compat().apply(ROOT, PREFIX, site)
    (ROOT/'source-provenance.json').write_text(json.dumps(provenance, indent=2, sort_keys=True)+'\n')

def check_modules(modules, site):
    for name, expected in modules.items():
        if name == 'entrypoint_body':
            data = b'\n'.join((PREFIX/'bin/sniffles').read_bytes().splitlines()[1:])
        else:
            path = site/name
            require(path.resolve().is_relative_to(site.resolve()), 'escaping module path')
            data = path.read_bytes()
        require(sha(data) == expected, 'installed upstream code mismatch: '+name)

def verify():
    import sniffles
    provenance = json.loads((ROOT/'source-provenance.json').read_text())
    require(provenance['upstream_tag'] == 'v2.8.1' and len(provenance['installed_modules']) == 20,
            'upstream provenance identity mismatch')
    for entry in provenance['files']:
        path = ROOT/entry['path']
        require(path.resolve().is_relative_to(ROOT.resolve()), 'escaping asset path')
        data = path.read_bytes()
        require(len(data) == entry['bytes'] and sha(data) == entry['sha256'], 'asset mismatch: '+entry['path'])
    module = compat()
    module.verify_record(ROOT, provenance['compatibility_patch'], provenance['installed_modules'])
    expected = dict(provenance['installed_modules'])
    expected.update({name: pair[1] for name, pair in module.HASHES.items()})
    check_modules(expected, Path(sniffles.__file__).parent.parent)
    print('PASS fixed upstream modules, explicit VCF compatibility patch, notices and annotations', flush=True)

if __name__ == '__main__':
    try:
        {'prepare': prepare, 'apply-compat': apply_compat, 'verify': verify}[sys.argv[1]]()
    except (RuntimeError, OSError, ValueError, KeyError, IndexError) as error:
        print(f'source-assets: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1)
