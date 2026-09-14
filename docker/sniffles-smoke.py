#!/usr/bin/env python3
"""Small offline packaging checks, using wholly synthetic alignments only."""
import argparse
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

SHARE = Path('/opt/sniffles/share')
STAGE = 'initialization'

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def run(argv, cwd=None, expected=0):
    global STAGE
    STAGE = ' '.join(map(str, argv))
    print('stage: '+STAGE, flush=True)
    result = subprocess.run(list(map(str, argv)), cwd=cwd, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    if result.returncode != expected:
        print(result.stdout[-16000:], file=sys.stderr, flush=True)
        print(f'failed stage={STAGE} exit={result.returncode}', file=sys.stderr, flush=True)
        raise SystemExit(result.returncode if 0 < result.returncode < 126 else 1)
    return result.stdout

def identity():
    require(run(['sniffles', '--version']).strip() == 'Sniffles2, Version 2.8.1', 'runtime version')
    require(md.version('sniffles') == '2.8.1', 'wheel version')
    require(sys.version_info[:3] == (3, 10, 15), 'Python version')
    help_text = run(['sniffles', '--help'])
    require(all(x in help_text for x in ['--input', '--vcf', '--snf', '--mosaic']), 'help options')
    require('samtools 1.22.1' in run(['samtools', '--version']), 'samtools version')
    run(['python', '-m', 'pip', 'check'])

def dependencies():
    global STAGE
    STAGE = 'dependency imports and tiny operations'
    print('stage: '+STAGE, flush=True)
    import edlib
    import numpy as np
    import psutil
    import pysam
    import spoa
    require(edlib.align('ACGT', 'ACGT')['editDistance'] == 0, 'edlib alignment')
    require(np.dot([1, 2], [3, 4]) == 11, 'numpy arithmetic')
    require(psutil.cpu_count() > 0, 'psutil CPU discovery')
    require(spoa.poa(['ACGT', 'ACGT'])[0] == 'ACGT', 'spoa consensus')
    for command in ['sniffles', 'samtools', 'bgzip', 'tabix']:
        require(shutil.which(command), 'missing executable '+command)
    print(json.dumps({n: md.version(n) for n in ['sniffles','pysam','edlib','psutil','numpy','pyspoa']}), flush=True)

def notices():
    run(['python', SHARE/'source-assets.py', 'verify'])
    run(['sha256sum', '-c', SHARE/'pyspoa-assets.sha256'])
    run(['sha256sum', '-c', SHARE/'conda-inventory.sha256'])
    run(['python', SHARE/'conda-licenses.py', 'verify'])
    inv = json.loads((SHARE/'licenses/conda/inventory.json').read_text())
    installed = [json.loads(p.read_text()) for p in Path('/opt/sniffles/conda/conda-meta').glob('*.json')]
    identity_set = lambda rows: {(x['name'], x['version'], x['build']) for x in rows}
    require(identity_set(inv['packages']) == identity_set(installed), 'notice/installed Conda identity mismatch')

def fixture(directory):
    import pysam
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2801)
    reference = ''.join(rng.choice('ACGT') for _ in range(30000))
    fasta = directory/'reference.fa'
    fasta.write_text('>synthetic\n'+reference+'\n')
    pysam.faidx(str(fasta))
    header = {'HD': {'VN': '1.6', 'SO': 'coordinate'}, 'SQ': [{'SN':'synthetic','LN':len(reference)}],
              'RG': [{'ID':'synthetic','SM':'synthetic'}]}
    records = []
    for event, deletion in [(5000, 80), (15000, 45)]:
        for i in range(24):
            start = event - 1500 - i
            left, right = event - start, 1500
            alt = i < 12
            read = pysam.AlignedSegment()
            read.query_name = f'artificial_{event}_{i}'
            read.flag = 16 if i % 2 else 0
            read.reference_id = 0
            read.reference_start = start
            read.mapping_quality = 60
            read.cigartuples = [(0, left), (2, deletion), (0, right)] if alt else [(0, left+right)]
            read.query_sequence = reference[start:event] + reference[event+deletion:event+deletion+right] if alt else reference[start:start+left+right]
            read.query_qualities = pysam.qualitystring_to_array('I'*len(read.query_sequence))
            read.set_tag('RG', 'synthetic')
            read.set_tag('NM', deletion if alt else 0)
            records.append(read)
    bam = directory/'reads.bam'
    with pysam.AlignmentFile(str(bam), 'wb', header=header) as out:
        for read in sorted(records, key=lambda x: x.reference_start):
            out.write(read)
    pysam.index(str(bam))
    with pysam.AlignmentFile(str(directory/'reads.cram'), 'wc', header=header, reference_filename=str(fasta)) as out:
        for read in sorted(records, key=lambda x: x.reference_start):
            out.write(read)
    pysam.index(str(directory/'reads.cram'))
    (directory/'tandem.bed').write_text('synthetic\t25000\t26000\n')
    print('PASS synthetic fixture', flush=True)

def calls(path, expected_lengths, samples=None):
    import pysam
    with pysam.VariantFile(str(path)) as vcf:
        require('Sniffles2_2.8.1' in str(vcf.header), 'VCF runtime provenance missing')
        lengths = {abs(record.info['SVLEN']) for record in vcf if record.info.get('SVTYPE') == 'DEL'}
        require(lengths == set(expected_lengths), f'VCF deletion lengths: {lengths}, expected {expected_lengths}')
        if samples:
            require(len(vcf.header.samples) == samples, 'VCF sample count')

def functional(mode):
    with tempfile.TemporaryDirectory(prefix='taf-sniffles-', dir='/tmp') as temp:
        root = Path(temp)
        fixture(root)
        scratch = root/'scratch with spaces'
        scratch.mkdir()
        common = ['sniffles', '--threads', '1', '--minsupport', '3', '--all-contigs', '--tmp-dir', scratch]
        if mode == 'call':
            run(['samtools', 'quickcheck', root/'reads.bam'])
            run(common+['--input', root/'reads.bam', '--vcf', root/'soft.vcf', '--minsvlen', '~50',
                        '--tandem-repeats', root/'tandem.bed'], root)
            calls(root/'soft.vcf', [45,80])
            run(common+['--input', root/'reads.bam', '--vcf', root/'hard.vcf', '--minsvlen', '50'], root)
            calls(root/'hard.vcf', [80])
        elif mode == 'cohort':
            for label in ['one', 'two']:
                run(common+['--input', root/'reads.bam', '--snf', root/(label+'.snf'), '--sample-id', label], root)
                require((root/(label+'.snf')).stat().st_size > 0, 'empty SNF')
            run(common+['--input', root/'one.snf', root/'two.snf', '--vcf', root/'cohort.vcf'], root)
            calls(root/'cohort.vcf', [45,80], samples=2)
        elif mode == 'cram':
            run(common+['--input', root/'reads.cram', '--reference', root/'reference.fa', '--vcf', root/'cram.vcf'], root)
            calls(root/'cram.vcf', [45,80])
        elif mode == 'genotype':
            import pysam
            run(common+['--input', root/'reads.bam', '--vcf', root/'input.vcf'], root)
            run(common+['--input', root/'reads.bam', '--genotype-vcf', root/'input.vcf', '--vcf', root/'genotyped.vcf'], root)
            calls(root/'genotyped.vcf', [45,80])
            lines = (root/'input.vcf').read_text().splitlines()
            original_records = [line.split('\t')[:8] for line in lines if not line.startswith('#')]
            for label, old_samples in [('sites', []), ('one', ['OLD']), ('many', ['OLD', 'OTHER'])]:
                altered = []
                for line in lines:
                    if line.startswith('##FORMAT='):
                        continue
                    if line.startswith('##'):
                        altered.append(line)
                    elif line.startswith('#CHROM'):
                        altered.append('\t'.join(line.split('\t')[:8]) +
                                       ('\tFORMAT\t'+'\t'.join(old_samples) if old_samples else ''))
                    else:
                        altered.append('\t'.join(line.split('\t')[:8]) +
                                       ('\tGT\t'+'\t'.join(['0/0']*len(old_samples)) if old_samples else ''))
                if old_samples:
                    altered.insert(1, '##FORMAT=<ID=GT,Number=1,Type=String,Description="Old genotype">')
                input_path, output_path = root/(label+'.vcf'), root/(label+'-genotyped.vcf')
                input_path.write_text('\n'.join(altered)+'\n')
                run(common+['--input', root/'reads.bam', '--genotype-vcf', input_path,
                            '--vcf', output_path, '--sample-id', 'CURRENT'], root)
                calls(output_path, [45,80], samples=1)
                with pysam.VariantFile(str(output_path)) as vcf:
                    require(list(vcf.header.samples) == ['CURRENT'], 'genotype output sample identity')
                    require(all(list(record.format) == ['GT','GQ','DR','DV','PS'] for record in vcf), 'genotype format')
                output_records = [line.split('\t')[:8] for line in output_path.read_text().splitlines() if not line.startswith('#')]
                require(output_records == original_records, 'genotype changed original variant fields')
            with pysam.VariantFile(str(root/'genotyped.vcf')) as vcf:
                require(list(vcf.header.samples) == ['SAMPLE'], 'default genotype sample identity')
        require(not list(scratch.iterdir()), 'temporary candidate files left after successful run')
        print('PASS '+mode, flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['buildtime','identity','dependencies','notices','call','cohort','cram','genotype','fixture'])
    parser.add_argument('directory', nargs='?')
    args = parser.parse_args()
    if args.mode == 'fixture':
        require(args.directory, 'fixture requires an explicit new output directory')
        require(not Path(args.directory).exists(), 'fixture refuses an existing directory')
        fixture(args.directory)
    elif args.mode == 'buildtime':
        identity(); dependencies(); notices()
        run(['python', SHARE/'test-vcf-compat.py'])
    elif args.mode in ['identity','dependencies','notices']:
        globals()[args.mode]()
    else:
        functional(args.mode)
    print('PASS smoke '+args.mode, flush=True)

if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(f'FAIL stage={STAGE}: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1)
